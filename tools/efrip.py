"""Rip copper that collides with the new PWP eFuse footprints: F.Cu tracks + vias in the courtyard window, any-layer tracks over the thermal-via block."""
import pcbnew
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
def bx(cx,cy,hw,hh): return pcbnew.BOX2I(pcbnew.VECTOR2I(mm(cx-hw),mm(cy-hh)),pcbnew.VECTOR2I(mm(2*hw),mm(2*hh)))
dead=[];nets=set()
for cx in (84,104,124,144,164):
    W=bx(cx,156,4.3,3.8); TV=bx(cx,156,1.9,3.2)
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()==pcbnew.F_Cu: hit=t.HitTest(W,False)
        else: hit=t.HitTest(TV,False)
        if hit: dead.append(t); nets.add(t.GetNetname().split('/')[-1])
for t in dead: b.Remove(t)
b.Save(P); print('ripped',len(dead),sorted(nets))
