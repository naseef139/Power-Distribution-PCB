"""Remove vias the DRC reports as dangling (connected on one layer or none)."""
import pcbnew, re
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
rep = open('/tmp/drc.rpt').read()
pts = set()
for it in re.split(r"\n(?=\[)", rep):
    if it.startswith("[via_dangling]"):
        m = re.search(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", it); pts.add((pcbnew.FromMM(float(m.group(1))), pcbnew.FromMM(float(m.group(2)))))
b = pcbnew.LoadBoard(P)
dead = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and any(abs(t.GetPosition().x - x) < 2000 and abs(t.GetPosition().y - y) < 2000 for x, y in pts)]
n = len(dead)
for t in dead: b.Remove(t)
b.Save(P); print("removed dangling vias", n)
