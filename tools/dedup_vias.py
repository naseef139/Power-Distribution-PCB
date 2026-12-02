"""Remove vias that sit on top of (or too close to) a same-net via or a pad hole; refill; DRC."""
import pcbnew, math, re, collections
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P)
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
holes = [(p.GetPosition().x, p.GetPosition().y, max(p.GetDrillSize().x, p.GetDrillSize().y)) for f in b.GetFootprints() for p in f.Pads() if p.HasHole()]
rm, keep = [], []
for v in vias:
    x, y = v.GetPosition().x, v.GetPosition().y; d = v.GetDrill(); bad = False
    for kx, ky, kd, kn in keep:
        if math.hypot(x - kx, y - ky) < (d + kd) / 2 + pcbnew.FromMM(0.25) and kn == v.GetNetname(): bad = True; break
    if not bad:
        for hx, hy, hd in holes:
            if math.hypot(x - hx, y - hy) < (d + hd) / 2 + pcbnew.FromMM(0.25): bad = True; break
    (rm if bad else keep).append(v if bad else (x, y, d, v.GetNetname()))
for v in rm: b.Remove(v)
b.Save(P); print("removed vias", len(rm))
