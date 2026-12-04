"""Split host segments where another same-net track ends on their interior (T-landing) -> proper junction node."""
import pcbnew, sys, math
from shapely.geometry import Point, LineString
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P)
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
from shapely.geometry import Polygon
term=[]
for f in b.GetFootprints():
    for q in f.Pads():
        o=q.GetEffectivePolygon().Outline(0); term.append((Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())]).buffer(30000),q.GetNetCode()))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: term.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2+30000),t.GetNetCode()))
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in (pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.B_Cu):
        if z.IsOnLayer(l):
            fp=z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                o=fp.Outline(i); term.append((Polygon([(o.CPoint(j).x,o.CPoint(j).y) for j in range(o.PointCount())]).buffer(0),z.GetNetCode()))
ends={}
for t in segs:
    for p in (t.GetStart(),t.GetEnd()): ends.setdefault((t.GetNetCode(),t.GetLayer(),p.x//1000,p.y//1000),[]).append(t)
todo=[]
for k,v in ends.items():
    if len(v)!=1: continue
    net,l,x,y=k; p=Point(x*1000,y*1000)
    for t in segs:
        if t is v[0] or t.GetNetCode()!=net or t.GetLayer()!=l: continue
        s,e=(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y); ln=LineString([s,e])
        if ln.distance(p)<t.GetWidth()/2 and math.dist(s,(p.x,p.y))>2000 and math.dist(e,(p.x,p.y))>2000:
            q=ln.interpolate(ln.project(p)); todo.append((t,(int(q.x),int(q.y)),v[0],(x*1000,y*1000))); break
done=0; seen=set()
for host,q,lander,lp in todo:
    if id(host) in seen: continue
    seen.add(id(host))
    e=pcbnew.VECTOR2I(host.GetEnd().x,host.GetEnd().y); w=host.GetWidth()
    host.SetEnd(pcbnew.VECTOR2I(*q))
    n=pcbnew.PCB_TRACK(b); n.SetStart(pcbnew.VECTOR2I(*q)); n.SetEnd(e); n.SetWidth(w); n.SetLayer(host.GetLayer()); n.SetNetCode(host.GetNetCode()); b.Add(n)
    done+=1
b.Save(P); print('T-junctions split',done,'of',len(todo))
