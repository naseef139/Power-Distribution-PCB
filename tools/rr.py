"""Rip-up-and-reroute pass for the connections left open (works on the bare board: tracks + inner planes only).
One pass per process (the pcbnew bindings misbehave after Remove). usage: rr.py board.kicad_pcb drc.rpt"""
import pcbnew, re, math, heapq, sys, json
import numpy as np, shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
mm = pcbnew.FromMM
P, REP = sys.argv[1], sys.argv[2]
import os; RIP = os.environ.get("RIP", "1") == "1"
CL = json.load(open("/tmp/classes.json")); POWER = set(CL["POWER"]); DRIVE = set(CL["DRIVE"])
L = [pcbnew.F_Cu, pcbnew.B_Cu]; PLANE = {"GND", "VBUS"}
G = mm(0.1); import os
CLR = float(os.environ.get('CLR', 0.2)); VIA_D, VIA_DR = float(os.environ.get('VIA_D', 0.6)), float(os.environ.get('VIA_DR', 0.3))
b = pcbnew.LoadBoard(P)
fps = {f.GetReference(): f for f in b.GetFootprints()}
edge = b.GetBoardEdgesBoundingBox()

def pad_geom(pad):
    try:
        ol = pad.GetEffectivePolygon().Outline(0)
        pts = [(ol.CPoint(i).x, ol.CPoint(i).y) for i in range(ol.PointCount())]
        if len(pts) > 2: return shapely.Polygon(pts)
    except Exception: pass
    bb = pad.GetBoundingBox(); return box(bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())

items = {l: [] for l in L}          # [geom, net, kind, obj, alive]
for f in fps.values():
    for pad in f.Pads():
        g = pad_geom(pad); n = pad.GetNetname() or "nc:%s:%s" % (f.GetReference(), pad.GetNumber())
        for l in L:
            if pad.IsOnLayer(l) or pad.HasHole(): items[l].append([g, n, "pad", None, True])
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_VIA_T:
        g = Point(t.GetPosition().x, t.GetPosition().y).buffer(t.GetWidth() / 2)
        for l in L: items[l].append([g, t.GetNetname(), "via", t, True])
    elif t.GetLayer() in items:
        s, e = t.GetStart(), t.GetEnd()
        items[t.GetLayer()].append([LineString([(s.x, s.y), (e.x, e.y)]).buffer(t.GetWidth() / 2), t.GetNetname(), "trk", t, True])
def rebuild():
    return {l: shapely.STRtree([it[0] for it in v]) for l, v in items.items()}
trees = rebuild()

def conflicts(layer, g, net, clr, kinds=("pad", "via", "trk")):
    gc = g.buffer(clr); out = []
    for j in trees[layer].query(gc):
        it = items[layer][j]
        if it[4] and it[1] != net and it[2] in kinds and it[0].intersects(gc): out.append(it)
    return out

def route(net, a, c, al, cl, width, to_plane=False, win=6.0, soft=None):
    x0 = min(a[0], c[0]) - mm(win); y0 = min(a[1], c[1]) - mm(win)
    x0 = a[0] - round((a[0] - x0) / G) * G; y0 = a[1] - round((a[1] - y0) / G) * G   # start pad centre on a grid node
    x1 = max(a[0], c[0]) + mm(win); y1 = max(a[1], c[1]) + mm(win)
    nx = int((x1 - x0) / G) + 1; ny = int((y1 - y0) / G) + 1
    if nx * ny > 2000000: return None
    XX, YY = np.meshgrid(x0 + np.arange(nx) * G, y0 + np.arange(ny) * G)
    inside = (XX > edge.GetLeft() + mm(0.8)) & (XX < edge.GetRight() - mm(0.8)) & (YY > edge.GetTop() + mm(0.8)) & (YY < edge.GetBottom() - mm(0.8))
    wb = box(x0, y0, x1, y1)
    hard, cost, vhard = [], [], None
    vobs = []
    for l in L:
        hg, sg = [], []
        for j in trees[l].query(wb):
            it = items[l][j]
            if not it[4]: continue
            if it[1] != net:
                (sg if (soft and it[2] == "trk") else hg).append(it[0]); vobs.append(it[0])
            elif it[2] == "via": vobs.append(it[0])
        h = ~inside.copy()
        if hg: h |= shapely.contains_xy(unary_union(hg).buffer(mm(CLR + 0.005) + width / 2), XX, YY)
        cst = np.zeros(h.shape, np.float32)
        if sg: cst[shapely.contains_xy(unary_union(sg).buffer(mm(CLR + 0.04) + width / 2), XX, YY)] = soft
        hard.append(h); cost.append(cst)
    vok = inside.copy()
    if vobs: vok &= ~shapely.contains_xy(unary_union(vobs).buffer(mm(CLR + 0.1 + VIA_D / 2)), XX, YY)
    cell = lambda p: (int(round((p[1] - y0) / G)), int(round((p[0] - x0) / G)))
    sa, sc = cell(a), cell(c)
    for (r, q), lays in ((sa, al), (sc, cl)):
        for li in range(2):
            if L[li] in lays: hard[li][max(0, r - 1):r + 2, max(0, q - 1):q + 2] = False
    goal = set((li, sc[0], sc[1]) for li in range(2) if L[li] in cl)
    H = (lambda s: 0) if to_plane else (lambda s: math.hypot(s[1] - sc[0], s[2] - sc[1]))
    dist, prev, pq = {}, {}, []
    for li in range(2):
        if L[li] in al:
            s = (li, sa[0], sa[1]); dist[s] = 0; heapq.heappush(pq, (H(s), s))
    found = None; steps = 0
    while pq:
        d, s = heapq.heappop(pq); g0 = dist[s]
        if d - H(s) > g0 + 1e-9: continue
        li, r, q = s
        if (to_plane and vok[r, q] and g0 > 6) or (not to_plane and s in goal): found = s; break
        steps += 1
        if steps > 3000000: break
        for dr, dq, k in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            nr, nq = r + dr, q + dq
            if 0 <= nr < ny and 0 <= nq < nx and not hard[li][nr, nq]:
                ns = (li, nr, nq); ng = g0 + k + (0.5 if li == 1 else 0) + cost[li][nr, nq] * k
                if ng < dist.get(ns, 1e18): dist[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + H(ns), ns))
        if vok[r, q] and not hard[1 - li][r, q]:
            ns = (1 - li, r, q); ng = g0 + 25
            if ng < dist.get(ns, 1e18): dist[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + H(ns), ns))
    if not found: return None
    path = [found]
    while path[-1] in prev: path.append(prev[path[-1]])
    path.reverse()
    pt = lambda s: (int(x0 + s[2] * G), int(y0 + s[1] * G))
    segs, vias, cur = [], [], [path[0]]
    for s in path[1:]:
        if s[0] != cur[-1][0]: segs.append((L[cur[0][0]], [pt(x) for x in cur])); vias.append(pt(s)); cur = [s]
        else: cur.append(s)
    segs.append((L[cur[0][0]], [pt(x) for x in cur]))
    if to_plane: vias.append(pt(found))
    segs[0][1][0] = a
    if not to_plane: segs[-1][1][-1] = c
    out = []
    for layer, pts in segs:
        sp = [pts[0]]
        for i in range(1, len(pts) - 1):
            ax, ay = sp[-1]; bx, by = pts[i]; cx, cy = pts[i + 1]
            if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) != 0: sp.append(pts[i])
        sp.append(pts[-1]); out.append((layer, sp))
    return out, vias

PLAN = []      # (kind, layer, data, net, width) of planned items in the open transaction
def geoms_of(res, width):
    segs, vias = res
    g = [(layer, LineString([u, v]).buffer(width / 2), ("t", layer, u, v)) for layer, pts in segs for u, v in zip(pts, pts[1:]) if u != v]
    g += [(l, Point(*v).buffer(mm(VIA_D) / 2), ("v", None, v, None)) for v in vias for l in L]
    return g

def plan(net, res, width, allow_rip, txn):
    """Add a route to the transaction. Returns ripped track items (alive=False now) or None if blocked."""
    rip = []
    for layer, g, _ in geoms_of(res, width):
        if conflicts(layer, g, net, mm(CLR), ("pad", "via")): return None
        tc = conflicts(layer, g, net, mm(CLR), ("trk",))
        if tc and not allow_rip: return None
        rip += tc
    out = []
    for it in rip:
        if it[4]:
            it[4] = False; txn["dead"].append(it); out.append(it)
    segs, vias = res
    for layer, pts in segs:
        for u, v in zip(pts, pts[1:]):
            if u == v: continue
            it = [LineString([u, v]).buffer(width / 2), net, "trk", None, True]
            items[layer].append(it); txn["new"].append((layer, it, ("t", u, v, width, net)))
    for v in vias:
        for l in L:
            it = [Point(*v).buffer(mm(VIA_D) / 2), net, "via", None, True]
            items[l].append(it); txn["new"].append((l, it, ("v", v, None, None, net) if l == L[0] else None))
    return out

def chains(dead):
    """Group ripped segments of each net into chains; return (net, layer, endA, endB) per chain with two free ends."""
    by = {}
    for it in dead:
        t = it[3]
        if t is None or t.Type() == pcbnew.PCB_VIA_T: continue
        s, e = t.GetStart(), t.GetEnd()
        by.setdefault(it[1], []).append(((s.x, s.y), (e.x, e.y), t.GetLayer()))
    res = []
    for net, segs in by.items():
        deg = {}
        for a_, c_, l_ in segs:
            deg[a_] = deg.get(a_, 0) + 1; deg[c_] = deg.get(c_, 0) + 1
        ends = [p for p, d in deg.items() if d == 1]
        lay = segs[0][2]
        # pair ends greedily by proximity of connected chains
        while len(ends) >= 2:
            p = ends.pop(0); q = min(ends, key=lambda e_: math.dist(p, e_)); ends.remove(q)
            res.append((net, lay, p, q))
    return res

def transaction(net, a, c, al, cl, width, plane, d):
    global trees
    for w in [x for x in (width, mm(0.25), mm(0.2), mm(0.15)) if x <= width]:
        for soft in ((None, 250.0) if RIP else (None,)):
            res = route(net, a, c, al, cl, w, to_plane=plane, win=7 if d < mm(25) else 4, soft=soft)
            if not res: continue
            txn = {"dead": [], "new": []}
            ripped = plan(net, res, w, soft is not None, txn)
            if ripped is None:
                undo(txn); continue
            trees = rebuild()
            okall = True
            for rnet, lay, p, q in chains(ripped):
                rw = mm(0.5) if rnet in POWER else mm(0.3) if rnet in DRIVE else mm(0.2)
                done = False
                for ww in [x for x in (rw, mm(0.2), mm(0.15)) if x <= rw]:
                    r2 = route(rnet, p, q, [lay], [lay], ww, win=5)
                    if r2 and plan(rnet, r2, ww, False, txn) is not None:
                        trees = rebuild(); done = True; break
                if not done: okall = False; break
            if okall:
                apply(txn); return True, len(ripped)
            undo(txn); trees = rebuild()
    return False, 0

def undo(txn):
    for it in txn["dead"]: it[4] = True
    for layer, it, spec in txn["new"]: it[4] = False

def apply(txn):
    for it in txn["dead"]:
        if it[3] is not None: b.Remove(it[3]); it[3] = None
    for layer, it, spec in txn["new"]:
        if spec is None: continue
        if spec[0] == "t":
            _, u, v, w, n = spec
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*u)); t.SetEnd(pcbnew.VECTOR2I(*v)); t.SetWidth(int(w))
            t.SetLayer(layer); t.SetNet(b.FindNet(n)); b.Add(t); it[3] = t
        else:
            _, v, _, _, n = spec
            via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*v)); via.SetWidth(mm(VIA_D)); via.SetDrill(mm(VIA_DR))
            via.SetNet(b.FindNet(n)); b.Add(via)

pat = re.compile(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:PTH |NPTH )?(\w+)(?: (\w+))? *\[([^\]]+)\](?: of (\S+))? on ([\w.]+(?: - [\w.]+)?)")
rep = open(REP).read()
conns = []
for it in re.split(r"\n(?=\[)", rep):
    if not it.startswith("[unconnected_items]"): continue
    ent = pat.findall(it)
    if len(ent) == 2: conns.append(ent)
conns.sort(key=lambda e: math.dist((float(e[0][0]), float(e[0][1])), (float(e[1][0]), float(e[1][1]))))
def info(e):
    x, y, kind, num, n, ref, lay = e
    p = (mm(float(x)), mm(float(y)))
    lays = L[:] if ("-" in lay or kind == "Via") else [{"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}.get(lay)]
    if kind == "Pad" and ref in fps:
        for pad in fps[ref].Pads():
            if pad.GetNumber() == num:
                p = (pad.GetPosition().x, pad.GetPosition().y); lays = [l for l in L if pad.IsOnLayer(l)] or lays
    return kind, p, [l for l in lays if l is not None]
ok = fail = ripped = 0
for ent in conns:
    net = ent[0][4]
    (k1, p1, l1), (k2, p2, l2) = info(ent[0]), info(ent[1])
    if not l1 or not l2: fail += 1; continue
    width = mm(0.5) if net in POWER else mm(0.3) if net in DRIVE else mm(0.25)
    plane = net in PLANE and "Zone" in (k1, k2)
    if plane:
        k, p, l = (k1, p1, l1) if k1 != "Zone" else (k2, p2, l2)
        a, c, al, cl = p, p, l, l
    else:
        a, c, al, cl = p1, p2, l1, l2
    g, nr = transaction(net, a, c, al, cl, width, plane, math.dist(a, c))
    if g: ok += 1; ripped += nr
    else: fail += 1
b.Save(P)
print("routed %d failed %d ripped %d" % (ok, fail, ripped))
