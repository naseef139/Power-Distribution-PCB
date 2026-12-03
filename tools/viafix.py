"""Add a via where tracks of the same net end at the same point on F.Cu and B.Cu with no via there."""
import pcbnew, sys, collections
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
D=float(sys.argv[1]) if len(sys.argv)>1 else 0.5
ends=collections.defaultdict(set); vias=[]
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: vias.append((t.GetPosition(),t.GetNetname())); continue
    for p in (t.GetStart(),t.GetEnd()): ends[(t.GetNetname(),round(p.x/10000),round(p.y/10000))].add(t.GetLayer())
n=0
for (net,x,y),ls in ends.items():
    if len(ls)<2: continue
    if any(v[1]==net and abs(v[0].x-x*10000)<20000 and abs(v[0].y-y*10000)<20000 for v in vias): continue
    v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(x*10000,y*10000)); v.SetWidth(pcbnew.FromMM(D)); v.SetDrill(pcbnew.FromMM(D/2)); v.SetNet(b.FindNet(net)); b.Add(v); n+=1
    print(net, x/100, y/100)
b.Save(P); print("added vias", n)
