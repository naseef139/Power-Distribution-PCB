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
L = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu]; LC = [0, 0.3, 0.3, 0.5]; PLANE = {"GND", "VBUS"}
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
import pwrobst
for _g, _n, _l in pwrobst.rects(b):
    if _l in items: items[_l].append([_g, _n, "pad", None, True])
INNER = []
for t in list(b.GetTracks()):
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() in (pcbnew.In2_Cu, pcbnew.In3_Cu):
        s_, e_ = t.GetStart(), t.GetEnd(); INNER.append((LineString([(s_.x, s_.y), (e_.x, e_.y)]).buffer(t.GetWidth() / 2), t.GetNetname()))
INNER_T = shapely.STRtree([g for g, n in INNER]) if INNER else None
def inner_hit(g, net, clr):
    if INNER_T is None: return False
    gc = g.buffer(clr)
    return any(INNER[j][1] != net and INNER[j][0].intersects(gc) for j in INNER_T.query(gc))
def rebuild():
    return {l: shapely.STRtree([it[0] for it in v]) for l, v in items.items()}
trees = rebuild()

def conflicts(layer, g, net, clr, kinds=("pad", "via", "trk")):
    gc = g.buffer(clr); out = []
    for j in trees[layer].query(gc):
        it = items[layer][j]
        if it[4] and it[1] != net and it[2] in kinds and it[0].intersects(gc): out.append(it)
    return out

def route(net, a, c, al, cl, width, to_plane=False, win=6.0, soft=None, ripable=None):
    x0 = min(a[0], c[0]) - mm(win); y0 = min(a[1], c[1]) - mm(win)
    x0 = a[0] - round((a[0] - x0) / G) * G; y0 = a[1] - round((a[1] - y0) / G) * G   # start pad centre on a grid node
    x1 = max(a[0], c[0]) + mm(win); y1 = max(a[1], c[1]) + mm(win)
    nx = int((x1 - x0) / G) + 1; ny = int((y1 - y0) / G) + 1
    if nx * ny > 1000000: return None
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
                (sg if (soft and it[2] in ("trk", "via") and (ripable is None or ripable(it[1]))) else hg).append(it[0])
                if not (soft and it[2] == "via" and (ripable is None or ripable(it[1]))): vobs.append(it[0])
            elif it[2] == "via": vobs.append(it[0])
        if INNER_T is not None and l == L[0]:
            for j in INNER_T.query(wb):
                if INNER[j][1] != net: vobs.append(INNER[j][0])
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
        for li in range(len(L)):
            if L[li] in lays: hard[li][max(0, r - 1):r + 2, max(0, q - 1):q + 2] = False
    goal = set((li, sc[0], sc[1]) for li in range(len(L)) if L[li] in cl)
    H = (lambda s: 0) if to_plane else (lambda s: math.hypot(s[1] - sc[0], s[2] - sc[1]))
    dist, prev, pq = {}, {}, []
    for li in range(len(L)):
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
                ns = (li, nr, nq); ng = g0 + k * (1 + LC[li]) + cost[li][nr, nq] * k
                if ng < dist.get(ns, 1e18): dist[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + H(ns), ns))
        if vok[r, q]:
          for lj in range(len(L)):
            if lj == li or hard[lj][r, q]: continue
            ns = (lj, r, q); ng = g0 + 25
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


def geoms_of(res, width):
    segs, vias = res
    g = [(layer, LineString([u, v]).buffer(width / 2), None) for layer, pts in segs for u, v in zip(pts, pts[1:]) if u != v]
    g += [(l, Point(*v).buffer(mm(VIA_D) / 2), None) for v in vias for l in L]
    return g
ZNETS = set(z.GetNetname() for z in b.Zones())
padsof = {}
for f in fps.values():
    for pad in f.Pads():
        n = pad.GetNetname()
        if n: padsof.setdefault(n, []).append(((pad.GetPosition().x, pad.GetPosition().y), [l for l in L if pad.IsOnLayer(l)] or L[:]))
FAILNETS = set()
def ripable(n):
    return n and n not in POWER and n not in PLANE and n not in ZNETS and n not in FAILNETS and not n.startswith("nc:") and len(padsof.get(n, [])) <= int(os.environ.get('MAXP', 10))
def wof(n): return mm(0.3) if n in DRIVE else mm(0.25)
NEW = []
def add(net, res, width):
    segs, vias = res; mine = []
    for layer, pts in segs:
        for u, v in zip(pts, pts[1:]):
            if u == v: continue
            it = [LineString([u, v]).buffer(width / 2), net, "trk", ("t", layer, u, v, width), True]; items[layer].append(it); mine.append(it)
    for v in vias:
        for l in L:
            it = [Point(*v).buffer(mm(VIA_D) / 2), net, "via", ("v", v) if l == L[0] else ("vx",), True]; items[l].append(it); mine.append(it)
    return mine
def clean(net, res, width):
    for v in res[1]:
        if inner_hit(Point(*v).buffer(mm(VIA_D) / 2), net, mm(CLR)): return False
    for layer, g, _ in geoms_of(res, width):
        if conflicts(layer, g, net, mm(CLR), ("pad", "via", "trk")): return False
    return True
def route_clean(net, a, c, al, cl, width, plane=False):
    global trees
    for w in [x for x in (width, mm(0.25), mm(0.2), mm(0.15)) if x <= width]:
        for win in (4, 8):
            r = route(net, a, c, al, cl, w, to_plane=plane, win=win)
            if r and clean(net, r, w): return r, w
    return None
def victims_of(net, res, width):
    vs = set()
    for layer, g, _ in geoms_of(res, width):
        for it in conflicts(layer, g, net, mm(CLR), ("via", "trk")): vs.add(it[1])
        if conflicts(layer, g, net, mm(CLR), ("pad",)): return None
    return vs
def mst(pts):
    if len(pts) < 2: return []
    done = [0]; rest = list(range(1, len(pts))); out = []
    while rest:
        i, j = min(((i, j) for i in done for j in rest), key=lambda ij: math.dist(pts[ij[0]][0], pts[ij[1]][0]))
        out.append((pts[i], pts[j])); done.append(j); rest.remove(j)
    return out
def attempt(net, a, c, al, cl, width, plane):
    global trees
    rc = route_clean(net, a, c, al, cl, width, plane)
    if rc: add(net, rc[0], rc[1]); trees = rebuild(); return "direct"
    for w in [x for x in (width, mm(0.2), mm(0.15)) if x <= width]:
        res = route(net, a, c, al, cl, w, to_plane=plane, win=5, soft=float(os.environ.get('SOFT', 30)), ripable=ripable)
        if not res: continue
        vs = victims_of(net, res, w)
        if vs is None: print('   pad in the way', flush=True); continue
        if not vs: continue
        if not all(ripable(v) for v in vs) or len(vs) > int(os.environ.get('MAXV', 5)): print('   blockers', [v.split('/')[-1] for v in vs if not ripable(v)], len(vs), flush=True); continue
        dead = [it for l in L for it in items[l] if it[4] and it[1] in vs and it[2] in ("trk", "via")]
        for it in dead: it[4] = False
        trees = rebuild(); added = []
        ok = clean(net, res, w)
        if ok: added += add(net, res, w); trees = rebuild()
        if ok:
            for v in sorted(vs):
                for (pa, la), (pc, lc) in mst(padsof[v]):
                    r2 = route_clean(v, pa, pc, la, lc, wof(v))
                    if not r2: ok = False; break
                    added += add(v, r2[0], r2[1]); trees = rebuild()
                if not ok: break
        if ok: return "rip %s" % ",".join(sorted(vs))
        for it in added: it[4] = False
        for it in dead: it[4] = True
        trees = rebuild()
    return None

pat = re.compile(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:PTH |NPTH )?(\w+)(?: (\w+))? *\[([^\]]+)\](?: of (\S+))? on ([\w.]+(?: - [\w.]+)?)")
rep = open(REP).read(); conns = []
for it in re.split(r"\n(?=\[)", rep):
    if not it.startswith("[unconnected_items]"): continue
    ent = pat.findall(it)
    if len(ent) == 2: conns.append(ent)
FAILNETS = set(e[0][4] for e in conns)
def info(e):
    x, y, kind, num, n, ref, lay = e
    p = (mm(float(x)), mm(float(y)))
    lays = L[:] if ("-" in lay or kind == "Via") else [{"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu}.get(lay)]
    if kind == "Pad" and ref in fps:
        for pad in fps[ref].Pads():
            if pad.GetNumber() == num:
                p = (pad.GetPosition().x, pad.GetPosition().y); lays = [l for l in L if pad.IsOnLayer(l)] or lays
    return kind, p, [l for l in lays if l is not None]
okn = 0
for ent in conns:
    net = ent[0][4]
    (k1, p1, l1), (k2, p2, l2) = info(ent[0]), info(ent[1])
    if not l1 or not l2 or (k1 == "Zone" and k2 == "Zone"): continue
    width = mm(float(os.environ["WOVR"])) if os.environ.get("WOVR") else mm(0.5) if net in POWER else mm(0.3) if net in DRIVE else mm(0.25)
    plane = net in PLANE and "Zone" in (k1, k2)
    if plane:
        k, p, l = (k1, p1, l1) if k1 != "Zone" else (k2, p2, l2); a, c, al, cl = p, p, l, l
    elif "Zone" in (k1, k2): continue
    else: a, c, al, cl = p1, p2, l1, l2
    r = attempt(net, a, c, al, cl, width, plane)
    print(net.split("/")[-1], "->", r, flush=True)
    if r: okn += 1
# commit to board
for it in [it for l in L for it in items[l]]:
    o = it[3]
    if not it[4] and isinstance(o, pcbnew.PCB_TRACK) or (not it[4] and o is not None and not isinstance(o, tuple)):
        try: b.Remove(o)
        except Exception: pass
        it[3] = None
for l in L:
    for it in items[l]:
        o = it[3]
        if it[4] and isinstance(o, tuple):
            if o[0] == "t":
                _, layer, u, v, w = o
                t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*u)); t.SetEnd(pcbnew.VECTOR2I(*v)); t.SetWidth(int(w)); t.SetLayer(layer); t.SetNet(b.FindNet(it[1])); b.Add(t)
            elif o[0] == "v":
                via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*o[1])); via.SetWidth(mm(VIA_D)); via.SetDrill(mm(VIA_DR)); via.SetNet(b.FindNet(it[1])); b.Add(via)
b.Save(P); print("closed", okn)
