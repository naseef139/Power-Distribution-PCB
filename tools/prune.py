"""Remove dangling track stubs (repeat until none), one fresh process per round (pcbnew bindings dislike reuse after Remove)."""
import subprocess, sys
CODE = r'''
import pcbnew
P = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
b = pcbnew.LoadBoard(P); b.BuildConnectivity(); c = b.GetConnectivity()
dang = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and c.TestTrackEndpointDangling(t, False)]
for t in dang: b.Remove(t)
if dang: b.Save(P)
print("N", len(dang))
'''
total = 0
for rnd in range(10):
    out = subprocess.run([sys.executable, "-c", CODE], capture_output=True, text=True).stdout
    n = int([l for l in out.splitlines() if l.startswith("N ")][-1].split()[1])
    total += n
    if n == 0: break
print("pruned dangling segments", total)
