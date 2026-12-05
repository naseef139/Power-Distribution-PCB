"""Tie a pad to its inner plane (GND -> In1, VBUS -> In4) with a short F.Cu stub and a via.
usage: padvia.py REF PAD [REF PAD ...]   exact clearance check on every layer; tries via-in-pad first."""
import pcbnew, sys, math
from shapely.geometry import Point, LineString, Polygon
from shapely.strtree import STRtree
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P); mm = pcbnew.FromMM
CL = mm(0.15); VD = mm(float(__import__("os").environ.get("VD", 0.5))); VDR = mm(float(__import__("os").environ.get("VDR", 0.25))); TW = mm(float(__import__("os").environ.get("TW", 0.3)))
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
fps = {f.GetReference(): f for f in b.GetFootprints()}


def build():
    obs = {l: [] for l in CU}
    for f in b.GetFootprints():
        for p in f.Pads():
            o = p.GetEffectivePolygon().Outline(0)
            g = Polygon([(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())])
            for l in CU:
                if p.IsOnLayer(l) and (p.GetDrillSize().x > 0 or l in (pcbnew.F_Cu, pcbnew.B_Cu)): obs[l].append((g, p.GetNetCode()))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition(); g = Point(q.x, q.y).buffer(t.GetWidth() / 2)
            for l in CU: obs[l].append((g, t.GetNetCode()))
        else:
            a, c = t.GetStart(), t.GetEnd(); obs[t.GetLayer()].append((LineString([(a.x, a.y), (c.x, c.y)]).buffer(t.GetWidth() / 2), t.GetNetCode()))
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.GetZoneName().startswith('PWR '): continue
        for l in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
                fp = z.GetFilledPolysList(l)
                for i in range(fp.OutlineCount()):
                    o = fp.Outline(i); obs[l].append((Polygon([(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0), z.GetNetCode()))
    return obs, {l: STRtree([g for g, _ in obs[l]]) for l in CU}


def free(obs, trees, g, l, nc):
    for i in trees[l].query(g.buffer(CL)):
        h, n = obs[l][i]
        if n != nc and h.distance(g) < CL: return False
    return True


args = sys.argv[1:]
for k in range(0, len(args), 2):
    ref, num = args[k], args[k + 1]
    p = [q for q in fps[ref].Pads() if q.GetNumber() == num][0]; nc = p.GetNetCode(); c = p.GetPosition()
    obs, trees = build(); done = False
    fc = fps[ref].GetPosition(); ox, oy = c.x - fc.x, c.y - fc.y
    if abs(ox) > abs(oy): ox, oy = math.copysign(1, ox), 0
    else: ox, oy = 0, math.copysign(1, oy)
    cands = [(0, 0)] + [(ox * r + oy * s_, oy * r + ox * s_) for r in (0.9, 1.1, 1.3, 1.6, 2.0, 2.5, 3.0) for s_ in (0, -0.5, 0.5, -1.0, 1.0)] + \
            [(r * math.cos(a), r * math.sin(a)) for r in (0.7, 0.9, 1.1, 1.4, 1.8, 2.2, 2.7, 3.2) for a in [i * math.pi / 8 for i in range(16)]]
    for dx, dy in cands:
        v = (c.x + mm(dx), c.y + mm(dy)); vg = Point(v).buffer(VD / 2)
        if not all(free(obs, trees, vg, l, nc) for l in CU): continue
        seg = LineString([(c.x, c.y), v]).buffer(TW / 2) if (dx or dy) else None
        if seg is not None and not free(obs, trees, seg, pcbnew.F_Cu, nc): continue
        if seg is not None:
            t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(pcbnew.VECTOR2I(int(v[0]), int(v[1]))); t.SetWidth(TW); t.SetLayer(pcbnew.F_Cu); t.SetNet(p.GetNet()); b.Add(t)
        w = pcbnew.PCB_VIA(b); w.SetPosition(pcbnew.VECTOR2I(int(v[0]), int(v[1]))); w.SetWidth(VD); w.SetDrill(VDR); w.SetNet(p.GetNet()); b.Add(w)
        print(ref, num, "via at offset", round(dx, 2), round(dy, 2)); done = True; break
    if not done: print(ref, num, "no room")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
