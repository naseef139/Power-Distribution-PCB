"""Delete all copper of the eFuse-local nets, and every F.Cu track / via inside each cluster's local box."""
import pcbnew,re
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
loc=re.compile(r'/(24V1|24V2|AUX1|AUX2|FAN)_(UV|OV|DVDT|ILIM)$')
boxes=[pcbnew.BOX2I(pcbnew.VECTOR2I(mm(cx-7.0),mm(156-2.6)),pcbnew.VECTOR2I(mm(12.4),mm(9.8))) for cx in (84,104,124,144,164)]
dead=[t for t in b.GetTracks() if loc.search(t.GetNetname()) or ((t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()==pcbnew.F_Cu) and any(t.HitTest(x,False) for x in boxes))]
import collections; print(len(dead), collections.Counter(t.GetNetname().split('/')[-1] for t in dead).most_common(40))
for t in dead: b.Remove(t)
b.Save(P)
