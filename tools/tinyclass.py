import pcbnew, collections, sys
from shapely.geometry import Point, Polygon
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
pads=[]
for f in b.GetFootprints():
    for q in f.Pads():
        o=q.GetEffectivePolygon().Outline(0); pads.append((Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())]).buffer(20000),q.GetNetCode()))
vias=[(t.GetPosition().x,t.GetPosition().y,t.GetWidth(),t.GetNetCode()) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
def at_term(p,n):
    pt=Point(p.x,p.y)
    if any(nn==n and g.contains(pt) for g,nn in pads): return True
    return any(vn==n and abs(vx-p.x)<w/2+20000 and abs(vy-p.y)<w/2+20000 for vx,vy,w,vn in vias)
c=collections.Counter(); where=collections.Counter()
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_TRACE_T and T(t.GetLength())<0.25:
        k='stub(pad/via)' if (at_term(t.GetStart(),t.GetNetCode()) or at_term(t.GetEnd(),t.GetNetCode())) else 'floating jog'
        c[k]+=1
        if k=='floating jog': where[(t.GetNetname().split('/')[-1],b.GetLayerName(t.GetLayer()),round(T(t.GetStart().x)),round(T(t.GetStart().y)))]+=1
print(c); print(where.most_common(30))
