"""Rip every track/via touching a window (KiCad abs mm) EXCEPT the pre-route items (gate escapes, Kelvin escapes,
via-in-pad, stitching) that also exist in /tmp/v4_prerouted.kicad_pcb."""
import pcbnew, sys
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
pre=pcbnew.LoadBoard('/tmp/v4_prerouted.kicad_pcb')
def key(t):
    if t.Type()==pcbnew.PCB_VIA_T: q=t.GetPosition(); return ('v',q.x//1000,q.y//1000,t.GetNetname())
    a,c=t.GetStart(),t.GetEnd(); return ('t',a.x//1000,a.y//1000,c.x//1000,c.y//1000,t.GetNetname())
keep={key(t) for t in pre.GetTracks()}
x0,y0,x1,y1=[mm(float(v)) for v in sys.argv[1:5]]
box=pcbnew.BOX2I(pcbnew.VECTOR2I(x0,y0),pcbnew.VECTOR2I(x1-x0,y1-y0))
dead=[t for t in b.GetTracks() if t.HitTest(box,False) and key(t) not in keep and t.GetNetname() not in ('GND',)]
for t in dead: b.Remove(t)
b.Save(P); print("removed",len(dead))
