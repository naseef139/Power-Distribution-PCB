"""Kelvin sense escapes: from each sense tap (pads 2/3 of R_2512_Kelvin) a short 0.25 mm stub that leaves the tap on
its inner side, runs out past the resistor body and ends in a via, so the router only has to reach the via.
Exact clearance check against every copper item already on the board (works before or after routing)."""
import pcbnew, math, sys
from shapely.geometry import Point, LineString, Polygon
from shapely.strtree import STRtree
P = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P); mm = pcbnew.FromMM
CL = mm(0.18); VD = mm(0.6); VDR = mm(0.3); TW = mm(0.25)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
obs = {l: [] for l in CU}   # (geom, netcode)
for f in b.GetFootprints():
    for p in f.Pads():
        o = p.GetEffectivePolygon().Outline(0)
        g = Polygon([(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())])
        for l in CU:
            if p.IsOnLayer(l) and (p.GetDrillSize().x > 0 or l in (pcbnew.F_Cu, pcbnew.B_Cu)):
                obs[l].append((g, p.GetNetCode()))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        q = t.GetPosition(); g = Point(q.x, q.y).buffer(t.GetWidth() / 2)
        for l in CU: obs[l].append((g, t.GetNetCode()))
    else:
        a, c = t.GetStart(), t.GetEnd()
        obs[t.GetLayer()].append((LineString([(a.x, a.y), (c.x, c.y)]).buffer(t.GetWidth() / 2), t.GetNetCode()))
# plane zones on the outer layers (power copper drawn before routing) - use their filled area
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l) and z.GetNetname() != 'GND' and z.GetZoneName().startswith('PWR '):
            fp = z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                o = fp.Outline(i)
                obs[l].append((Polygon([(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0), z.GetNetCode()))
trees = {l: STRtree([g for g, _ in obs[l]]) for l in CU}


def free(geom, layer, nc):
    for i in trees[layer].query(geom.buffer(CL)):
        g, n = obs[layer][i]
        if n != nc and g.distance(geom) < CL: return False
    return True


def rot(f, x, y):
    a = math.radians(f.GetOrientationDegrees()); c = f.GetPosition()
    # KiCad: positive angle = counter-clockwise on screen (y down)
    return (c.x + x * math.cos(a) + y * math.sin(a), c.y - x * math.sin(a) + y * math.cos(a))


n_ok = 0
for f in b.GetFootprints():
    if 'R_2512_Kelvin' not in str(f.GetFPID().GetLibItemName()): continue
    for num, sx in (('2', -1), ('3', 1)):
        p = [q for q in f.Pads() if q.GetNumber() == num][0]
        if p.GetNetCode() == 0: continue
        nc = p.GetNetCode(); done = False
        for ext, dx in [(2.9, 0), (3.2, 0), (3.6, 0), (3.0, -0.7), (3.0, 0.7), (3.6, -0.9), (3.6, 0.9), (4.2, 0), (4.2, -1.2), (4.2, 1.2)]:
            A = rot(f, mm(sx * 1.90), mm(1.25)); B = rot(f, mm(sx * (1.90 + dx)), mm(ext))
            seg = LineString([A, B]).buffer(TW / 2); vg = Point(B).buffer(VD / 2)
            if free(seg, pcbnew.F_Cu, nc) and all(free(vg, l, nc) for l in CU):
                t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(int(A[0]), int(A[1]))); t.SetEnd(pcbnew.VECTOR2I(int(B[0]), int(B[1])))
                t.SetWidth(TW); t.SetLayer(pcbnew.F_Cu); t.SetNet(p.GetNet()); b.Add(t)
                q = pcbnew.PCB_TRACK(b)
                c = p.GetPosition(); t2 = pcbnew.PCB_TRACK(b); t2.SetStart(c); t2.SetEnd(pcbnew.VECTOR2I(int(A[0]), int(A[1])))
                t2.SetWidth(TW); t2.SetLayer(pcbnew.F_Cu); t2.SetNet(p.GetNet()); b.Add(t2)
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(int(B[0]), int(B[1]))); v.SetWidth(VD); v.SetDrill(VDR); v.SetNet(p.GetNet()); b.Add(v)
                obs[pcbnew.F_Cu].append((seg, nc)); n_ok += 1; done = True; break
        if not done: print("no Kelvin escape for", f.GetReference(), num)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
print("Kelvin escapes", n_ok)
