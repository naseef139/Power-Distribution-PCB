"""Join split pieces of a pour (same net, same layer) with the shortest clear track between them."""
import pcbnew, sys, re
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import nearest_points
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
def poly(q):
    o=q.GetEffectivePolygon().Outline(0); return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
L=pcbnew.F_Cu
obs=[]
for f in b.GetFootprints():
    for q in f.Pads():
        if q.IsOnLayer(L): obs.append((poly(q),q.GetNetname()))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: obs.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2),t.GetNetname()))
    elif t.GetLayer()==L: obs.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetNetname()))
pieces={}
for z in b.Zones():
    if not z.IsOnLayer(L) or not z.HasFilledPolysForLayer(L): continue
    fp=z.GetFilledPolysList(L)
    for i in range(fp.OutlineCount()):
        o=fp.Outline(i); pieces.setdefault(z.GetNetname(),[]).append(Polygon([(o.CPoint(k).x,o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0))
for net,ps in pieces.items():
    if net.endswith(sys.argv[1]) is False: continue
    zob=[(p,n) for n,pp in pieces.items() if n!=net for p in pp]
    best=None
    for i in range(len(ps)):
        for j in range(i+1,len(ps)):
            a,c=nearest_points(ps[i],ps[j]); d=a.distance(c)
            if d>mm(3) or d<1: continue
            for w in (0.3,0.25,0.2):
                g=LineString([(a.x,a.y),(c.x,c.y)]).buffer(mm(w)/2)
                if all(gg.distance(g)>=mm(0.16) for gg,n in obs+zob if n!=net):
                    if best is None or d<best[0]: best=(d,a,c,w)
                    break
    if best:
        d,a,c,w=best; t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(int(a.x),int(a.y))); t.SetEnd(pcbnew.VECTOR2I(int(c.x),int(c.y))); t.SetWidth(mm(w)); t.SetLayer(L); t.SetNet(b.FindNet(net)); b.Add(t)
        print("joined",net.split('/')[-1],round(d/1e6,2),"mm")
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P)
