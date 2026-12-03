"""Delete every F/B track and via that touches a window (x0 y0 x1 y1, mm); report which nets lost copper."""
import pcbnew, sys
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
x0,y0,x1,y1=[mm(float(v)) for v in sys.argv[1:5]]
box=pcbnew.BOX2I(pcbnew.VECTOR2I(x0,y0),pcbnew.VECTOR2I(x1-x0,y1-y0))
import re
flt=sys.argv[5] if len(sys.argv)>5 and sys.argv[5] else None
dead=[t for t in b.GetTracks() if t.HitTest(box,False) and (flt is None or re.search(flt,t.GetNetname()))]
nets=sorted(set(t.GetNetname() for t in dead))
for t in dead: b.Remove(t)
b.Save(P); print("removed",len(dead),"items of",len(nets),"nets:",[n.split('/')[-1] for n in nets])
