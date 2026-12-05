"""viaspot.py NET px py [maxr] : find nearest spot for a 0.5/0.25 via reachable from pad (px,py) by a straight 0.2 mm F.Cu stub; add stub+via."""
import pcbnew, sys, math, neck
from shapely.geometry import Point, LineString
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
net=sys.argv[1]; full=[t.GetNetname() for t in b.GetTracks() if t.GetNetname().endswith(net)]
full=full[0] if full else [q.GetNetname() for f in b.GetFootprints() for q in f.Pads() if q.GetNetname().endswith(net)][0]
A=(mm(float(sys.argv[2])),mm(float(sys.argv[3]))); R=float(sys.argv[4]) if len(sys.argv)>4 else 2.0
VD=mm(float(__import__('os').environ.get('VD',0.5))); VDR=mm(float(__import__('os').environ.get('VDR',0.25)))
idx=neck.Index(b)
for r in [i*0.05 for i in range(0,int(R/0.05)+1)]:
    n=max(1,int(2*math.pi*r/0.05))
    for k in range(n):
        v=(A[0]+mm(r*math.cos(2*math.pi*k/n)),A[1]+mm(r*math.sin(2*math.pi*k/n)))
        if not all(idx.clear(l,Point(*v).buffer(VD/2),full,mm(0.16)) for l in idx.items): continue
        if r>0 and not idx.clear(pcbnew.F_Cu,LineString([A,v]).buffer(mm(0.1)),full,mm(0.16)): continue
        ni=[q for f in b.GetFootprints() for q in f.Pads() if q.GetNetname()==full][0].GetNetCode()
        if r>0:
            t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*A)); t.SetEnd(pcbnew.VECTOR2I(int(v[0]),int(v[1]))); t.SetWidth(mm(0.2)); t.SetLayer(pcbnew.F_Cu); t.SetNetCode(ni); b.Add(t)
        w=pcbnew.PCB_VIA(b); w.SetPosition(pcbnew.VECTOR2I(int(v[0]),int(v[1]))); w.SetWidth(VD); w.SetDrill(VDR); w.SetNetCode(ni); b.Add(w)
        b.Save(P); print('VIA %.3f %.3f'%(pcbnew.ToMM(v[0]),pcbnew.ToMM(v[1]))); sys.exit()
print('none')
