import pcbnew, collections, math, sys
from shapely.geometry import Point, Polygon
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
pads=[]
for f in b.GetFootprints():
    for q in f.Pads():
        o=q.GetEffectivePolygon().Outline(0); pads.append((Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())]).buffer(20000),q.GetNetCode()))
vias=[(t.GetPosition().x,t.GetPosition().y,t.GetWidth(),t.GetNetCode()) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
def term(x,y,n):
    pt=Point(x,y); return any(nn==n and g.contains(pt) for g,nn in pads) or any(vn==n and math.dist((vx,vy),(x,y))<w/2+20000 for vx,vy,w,vn in vias)
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
oc=collections.Counter(); ofree=[]
for t in segs:
    dx=t.GetEnd().x-t.GetStart().x; dy=t.GetEnd().y-t.GetStart().y; a=math.degrees(math.atan2(dy,dx))%45
    if min(a,45-a)>1:
        k='pad/via entry' if term(t.GetStart().x,t.GetStart().y,t.GetNetCode()) or term(t.GetEnd().x,t.GetEnd().y,t.GetNetCode()) else 'mid-route'
        oc[k]+=1
        if k=='mid-route': ofree.append((t.GetNetname().split('/')[-1],b.GetLayerName(t.GetLayer()),round(T(t.GetStart().x),1),round(T(t.GetStart().y),1),round(T(t.GetLength()),2)))
node=collections.defaultdict(list)
for t in segs:
    for p in (t.GetStart(),t.GetEnd()): node[(t.GetNetCode(),t.GetLayer(),p.x//1000,p.y//1000)].append(t)
bc=collections.Counter(); bfree=[]
for k,v in node.items():
    if len(v)!=2: continue
    net,l,x,y=k
    def vec(t):
        s,e=t.GetStart(),t.GetEnd()
        return (e.x-s.x,e.y-s.y) if (s.x//1000,s.y//1000)==(x,y) else (s.x-e.x,s.y-e.y)
    u,w=vec(v[0]),vec(v[1]); nu,nw=math.hypot(*u),math.hypot(*w)
    if not nu or not nw: continue
    th=math.degrees(math.acos(max(-1,min(1,(u[0]*w[0]+u[1]*w[1])/nu/nw))))
    if th<134:
        k2='at pad/via' if term(x*1000,y*1000,net) else 'mid-route'
        bc[k2]+=1
        if k2=='mid-route': bfree.append((v[0].GetNetname().split('/')[-1],b.GetLayerName(l),round(T(x*1000),1),round(T(y*1000),1),round(th)))
print('off-angle:',dict(oc)); print('sharp bends:',dict(bc))
print('mid-route off-angle sample',ofree[:15]); print('mid-route sharp bends sample',bfree[:15])
