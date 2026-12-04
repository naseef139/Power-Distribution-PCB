"""Give every isolated outer-layer copper island of a plane net (GND -> In1, VBUS -> In4) a via down to its plane.
Exact clearance check against pads / tracks / vias of other nets on all layers (zones re-fill around the new via)."""
import pcbnew, sys
from shapely.geometry import Point, LineString, Polygon
from shapely.strtree import STRtree
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P); mm = pcbnew.FromMM
CL = mm(0.16); VD = mm(0.5); VDR = mm(0.25)
NETS = sys.argv[1:] or ['GND', 'VBUS']
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
obs = {l: [] for l in CU}
for f in b.GetFootprints():
    for p in f.Pads():
        o = p.GetEffectivePolygon().Outline(0)
        g = Polygon([(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())])
        for l in CU:
            if p.IsOnLayer(l) and (p.GetDrillSize().x > 0 or l in (pcbnew.F_Cu, pcbnew.B_Cu)):
                obs[l].append((g, p.GetNetCode()))
        if p.GetDrillSize().x > 0:
            for l in CU: obs[l].append((Point(p.GetPosition().x, p.GetPosition().y).buffer(p.GetDrillSize().x / 2 + mm(0.1)), -1))
vias = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        q = t.GetPosition(); g = Point(q.x, q.y).buffer(t.GetWidth() / 2); vias.append((q.x, q.y, t.GetNetCode()))
        for l in CU: obs[l].append((g, t.GetNetCode()))
    else:
        a, c = t.GetStart(), t.GetEnd()
        obs[t.GetLayer()].append((LineString([(a.x, a.y), (c.x, c.y)]).buffer(t.GetWidth() / 2), t.GetNetCode()))
# fixed power copper on the outer layers (the PWR zones) must not be cut by a foreign via
for z in b.Zones():
    if z.GetIsRuleArea() or not z.GetZoneName().startswith('PWR '): continue
    for l in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
            fp = z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                o = fp.Outline(i)
                obs[l].append((Polygon([(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0), z.GetNetCode()))
trees = {l: STRtree([g for g, _ in obs[l]]) for l in CU}
edge = b.GetBoardEdgesBoundingBox()


def ok(pt, nc):
    v = Point(pt).buffer(VD / 2)
    for l in CU:
        for i in trees[l].query(v.buffer(CL)):
            g, n = obs[l][i]
            if n != nc and g.distance(v) < CL: return False
    return True


added = 0
for z in list(b.Zones()):
    if z.GetIsRuleArea() or z.GetNetname() not in NETS: continue
    nc = z.GetNetCode()
    for l in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not (z.IsOnLayer(l) and z.HasFilledPolysForLayer(l)): continue
        fp = z.GetFilledPolysList(l)
        for i in range(fp.OutlineCount()):
            o = fp.Outline(i)
            poly = Polygon([(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0)
            if poly.area < mm(0.05) ** 2: continue
            if any(poly.contains(Point(x, y)) for x, y, n in vias if n == nc): continue
            inner = poly.buffer(-(VD / 2 + mm(0.1)))
            if inner.is_empty: inner = poly
            x0, y0, x1, y1 = inner.bounds; step = mm(0.4); done = False
            cand = []
            y = y0
            while y <= y1 and not done:
                x = x0
                while x <= x1:
                    if inner.contains(Point(x, y)): cand.append((x, y))
                    x += step
                y += step
            c = inner.representative_point(); cand.sort(key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            # via-in-pad (filled & capped, free on 6 layers) on an SMD pad of this net inside the island, if the island is too thin
            for f in b.GetFootprints():
                for p in f.Pads():
                    if p.GetNetCode() == nc and p.GetDrillSize().x == 0 and p.IsOnLayer(l):
                        q = p.GetPosition()
                        if poly.buffer(mm(0.05)).contains(Point(q.x, q.y)) and min(p.GetSize().x, p.GetSize().y) >= mm(0.5):
                            cand.insert(0, (q.x, q.y))
            for pt in cand[:400]:
                if ok(pt, nc):
                    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(int(pt[0]), int(pt[1]))); v.SetWidth(VD); v.SetDrill(VDR)
                    v.SetNet(z.GetNet()); b.Add(v); vias.append((pt[0], pt[1], nc))
                    for ll in CU: obs[ll].append((Point(pt).buffer(VD / 2), nc))
                    trees = {ll: STRtree([g for g, _ in obs[ll]]) for ll in CU}
                    added += 1; done = True; break
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
print("island vias", added)
