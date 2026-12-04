"""Small grid A* router for the connections Freerouting left open (from the DRC report).
Two layers (F.Cu, B.Cu) + vias; GND / VBUS pads may finish with a via into their plane."""
import pcbnew, re, math, heapq, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
import neck
PCB = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
mm = pcbnew.FromMM
G = mm(0.1)                      # grid step
W_TR = 0.15; CLR = 0.16; VIA_D = 0.5; VIA_DR = 0.25
PLANE = {"GND", "VBUS"}
L = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu]
LCOST = [0, 0.3, 0.3, 0.6]

def route_one(b, idx, net, a, c, a_layers, c_layers, to_plane=False, win=8.0, G=mm(0.1)):
    """a, c in nm. Returns list of (layer, [points]) and vias, or None."""
    x0 = min(a[0], c[0]) - mm(win); y0 = min(a[1], c[1]) - mm(win)
    x1 = max(a[0], c[0]) + mm(win); y1 = max(a[1], c[1]) + mm(win)
    nx = int((x1 - x0) / G) + 1; ny = int((y1 - y0) / G) + 1
    if nx * ny > 900000: return None
    xs = x0 + np.arange(nx) * G; ys = y0 + np.arange(ny) * G
    XX, YY = np.meshgrid(xs, ys)
    win_box = box(x0, y0, x1, y1)
    blocked = []; viablk = None
    edge = b.GetBoardEdgesBoundingBox()
    inside = (XX > edge.GetLeft() + mm(0.8)) & (XX < edge.GetRight() - mm(0.8)) & (YY > edge.GetTop() + mm(0.8)) & (YY < edge.GetBottom() - mm(0.8))
    via_obs = []
    for layer in L:
        geoms = []; vgeoms = []
        for j in idx.trees[layer].query(win_box):
            g, n, k = idx.items[layer][j]
            if n != net:
                geoms.append(g); vgeoms.append(g)
            elif k == "via" or (k == "pad" and g.area > 0 and False):
                vgeoms.append(g)                      # never drop a new via onto an existing one
        obs_t = unary_union(geoms).buffer(mm(CLR + W_TR / 2)) if geoms else None
        obs_v = unary_union(vgeoms).buffer(mm(CLR + 0.06 + VIA_D / 2)) if vgeoms else None
        bl = ~inside.copy()
        if obs_t is not None: bl |= shapely.contains_xy(obs_t, XX, YY)
        blocked.append(bl)
        via_obs.append(shapely.contains_xy(obs_v, XX, YY) if obs_v is not None else np.zeros_like(bl))
    via_ok = inside.copy()
    for vo in via_obs: via_ok &= ~vo
    # existing vias / holes of any net block new vias (spacing)
    def cell(p): return int(round((p[1] - y0) / G)), int(round((p[0] - x0) / G))
    sa, sc = cell(a), cell(c)
    # free the endpoints (pad interiors are own-net, but the clearance halo of neighbours may cover the centre)
    for (r, q), lays in ((sa, a_layers), (sc, c_layers)):
        for li in range(len(L)):
            if L[li] in lays:
                blocked[li][max(0, r - 1):r + 2, max(0, q - 1):q + 2] = False
    start = [(0, (li, sa[0], sa[1])) for li in range(len(L)) if L[li] in a_layers]
    goal = set((li, sc[0], sc[1]) for li in range(len(L)) if L[li] in c_layers)
    dist = {}; prev = {}
    pq = []
    for _, s in start:
        dist[s] = 0; heapq.heappush(pq, (0, s))
    tr, tq = sc
    H = lambda s: 0 if to_plane else math.hypot(s[1] - tr, s[2] - tq)
    VIA_COST = 25
    found = None
    steps = 0
    while pq:
        d, s = heapq.heappop(pq)
        if d - H(s) > dist.get(s, 1e18) + 1e-9: continue
        g = dist[s]; li, r, q = s
        if (to_plane and via_ok[r, q] and g > 6) or (not to_plane and s in goal):
            found = s; break
        steps += 1
        if steps > 2500000: break
        for dr, dq, cst in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            nr, nq = r + dr, q + dq
            if 0 <= nr < ny and 0 <= nq < nx and not blocked[li][nr, nq]:
                ns = (li, nr, nq); ng = g + cst * (1 + LCOST[li])
                if ng < dist.get(ns, 1e18):
                    dist[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + H(ns), ns))
        if via_ok[r, q]:
          for lj in range(len(L)):
            if lj == li: continue
            ns = (lj, r, q)
            if not blocked[lj][r, q]:
                ng = g + VIA_COST
                if ng < dist.get(ns, 1e18):
                    dist[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + H(ns), ns))
    if not found: return None
    path = [found]
    while path[-1] in prev: path.append(prev[path[-1]])
    path.reverse()
    pt = lambda s: (int(x0 + s[2] * G), int(y0 + s[1] * G))
    segs = []; vias = []
    cur = [path[0]]
    for s in path[1:]:
        if s[0] != cur[-1][0]:
            segs.append((L[cur[0][0]], [pt(x) for x in cur])); vias.append(pt(s)); cur = [s]
        else: cur.append(s)
    segs.append((L[cur[0][0]], [pt(x) for x in cur]))
    if to_plane: vias.append(pt(found))
    # snap ends to exact endpoints
    segs[0][1][0] = a
    if not to_plane: segs[-1][1][-1] = c
    return segs, vias

def simplify(pts):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        ax, ay = out[-1]; bx, by = pts[i]; cx, cy = pts[i + 1]
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) != 0: out.append(pts[i])
    out.append(pts[-1]); return out

def run(b):
    rep = open("/tmp/drc.rpt").read()
    idx = neck.Index(b)
    import pwrobst
    for _g, _n, _l in pwrobst.rects(b):
        if _l in idx.items: idx.items[_l].append((_g, _n, "pad"))
    idx.trees = {l: shapely.STRtree([g for g, n, k in v]) for l, v in idx.items.items()}
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    ok = fail = 0
    for it in re.split(r"\n(?=\[)", rep):
        if not it.startswith("[unconnected_items]"): continue
        ent = re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:PTH |NPTH )?(\w+)(?: (\w+))? *\[([^\]]+)\](?: of (\S+))? on ([\w.]+(?: - [\w.]+)?)", it)
        if len(ent) != 2: continue
        net = ent[0][4]
        def info(e):
            x, y, kind, num, n, ref, lay = e
            p = (mm(float(x)), mm(float(y)))
            lays = list(L) if "-" in lay or kind == "PTH" else [{"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu}.get(lay)]
            if kind == "Pad" and ref in fps:
                for pad in fps[ref].Pads():
                    if pad.GetNumber() == num:
                        p = (pad.GetPosition().x, pad.GetPosition().y)
                        lays = [l for l in L if pad.IsOnLayer(l)] or lays
            return kind, p, [l for l in lays if l is not None]
        (k1, p1, l1), (k2, p2, l2) = info(ent[0]), info(ent[1])
        if not l1 or not l2: fail += 1; continue
        res = None
        if net in PLANE and "Zone" in (k1, k2):
            k, p, l = (k1, p1, l1) if k1 != "Zone" else (k2, p2, l2)
            if k == "Zone": fail += 1; continue
            res = route_one(b, idx, net, p, p, l, l, to_plane=True, win=7)
        elif "Zone" in (k1, k2) and math.dist(p1, p2) > mm(120):
            fail += 1; continue
        else:
            if math.dist(p1, p2) > mm(120): fail += 1; continue
            d = math.dist(p1, p2)
            res = route_one(b, idx, net, p1, p2, l1, l2, win=6 if d < mm(20) else 4, G=mm(0.1))
        if not res and "Zone" in (k1, k2) and net not in PLANE:
            d = math.dist(p1, p2)
            res = route_one(b, idx, net, p1, p2, l1, l2, win=4, G=mm(0.1))
        if not res: fail += 1; continue
        segs, vias = res; ni = b.FindNet(net)
        okgeo = True                                   # exact clearance check (the grid search is approximate)
        for layer, pts in segs:
            pts2 = simplify(pts)
            for u, v in zip(pts2, pts2[1:]):
                if u != v and not idx.clear(layer, LineString([u, v]).buffer(mm(W_TR) / 2), net, mm(0.155)): okgeo = False
        for v in vias:
            for layer in idx.items:
                if not idx.clear(layer, Point(*v).buffer(mm(VIA_D) / 2), net, mm(0.155)): okgeo = False
        if not okgeo: fail += 1; continue
        for layer, pts in segs:
            pts = simplify(pts)
            for u, v in zip(pts, pts[1:]):
                if u == v: continue
                t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*u)); t.SetEnd(pcbnew.VECTOR2I(*v))
                t.SetWidth(mm(W_TR)); t.SetLayer(layer); t.SetNet(ni); b.Add(t)
                g = LineString([u, v]).buffer(mm(W_TR) / 2); idx.items[layer].append((g, net, "trk"))
        for v in vias:
            via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*v)); via.SetWidth(mm(VIA_D)); via.SetDrill(mm(VIA_DR))
            via.SetNet(ni); b.Add(via)
            for layer in L: idx.items[layer].append((Point(*v).buffer(mm(VIA_D) / 2), net, "via"))
        idx.trees = {l: shapely.STRtree([g for g, n, k in v]) for l, v in idx.items.items()}
        ok += 1
    return ok, fail

if __name__ == "__main__":
    b = pcbnew.LoadBoard(PCB)
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 2):
        print("pass", i, "routed/failed", run(b))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.WriteDRCReport(b, "/tmp/drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
        r = open("/tmp/drc.rpt").read()
        print(re.findall(r"\*\* Found \d+ unconnected pads", r), len(re.findall(r"^\[clearance\]", r, re.M)), "clearance",
              len(re.findall(r"^\[(?:shorting_items|tracks_crossing)\]", r, re.M)), "shorts")
    b.Save(PCB)
