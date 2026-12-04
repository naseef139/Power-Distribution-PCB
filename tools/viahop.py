"""viahop.py NET ax ay bx by [LAYER] : connect point A (F.Cu pad) to point B (existing same-net via) via a new via near A and a track on LAYER (default In3.Cu). Searches via spots; exact clearance."""
import pcbnew, sys, math, neck
from shapely.geometry import Point, LineString
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
net=sys.argv[1]; NN=[str(n) for n in b.GetNetsByName().keys()]; full=net if net in NN else [n for n in NN if n.endswith(net)][0]
A=(mm(float(sys.argv[2])),mm(float(sys.argv[3]))); B=(mm(float(sys.argv[4])),mm(float(sys.argv[5])))
LAY=[b.GetLayerID(x) for x in (sys.argv[6].split(',') if len(sys.argv)>6 else ['In3.Cu','In2.Cu','B.Cu'])]
idx=neck.Index(b); CL=mm(0.155); W=mm(0.3); VD=mm(0.5)
best=None
for r in [i*0.1 for i in range(0,21)]:
    n=max(1,int(2*math.pi*r/0.1))
    for k in range(n):
        v=(A[0]+mm(r*math.cos(2*math.pi*k/n)),A[1]+mm(r*math.sin(2*math.pi*k/n)))
        vg=Point(*v).buffer(VD/2)
        if not all(idx.clear(l,vg,full,mm(0.2)) for l in idx.items): continue
        if r>0 and not idx.clear(pcbnew.F_Cu,LineString([A,v]).buffer(W/2),full,CL): continue
        for L in LAY:
            if idx.clear(L,LineString([v,B]).buffer(W/2),full,CL): best=(v,L); break
        if best: break
    if best: break
if not best: print('no route'); sys.exit(1)
v,L=best; ni=b.FindNet(full)
def trk(p,q,l):
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(int(p[0]),int(p[1]))); t.SetEnd(pcbnew.VECTOR2I(int(q[0]),int(q[1]))); t.SetWidth(W); t.SetLayer(l); t.SetNet(ni); b.Add(t)
if v!=A: trk(A,v,pcbnew.F_Cu)
via=pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(int(v[0]),int(v[1]))); via.SetWidth(VD); via.SetDrill(mm(0.25)); via.SetNet(ni); b.Add(via)
trk(v,B,L); b.Save(P); print('via at %.2f,%.2f track on %s'%(pcbnew.ToMM(v[0]),pcbnew.ToMM(v[1]),b.GetLayerName(L)))
