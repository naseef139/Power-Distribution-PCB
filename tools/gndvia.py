"""Link pad A to point/pad T through an inner layer: F.Cu stub -> via -> In2/In3 path -> via -> F.Cu stub.
usage: innerlink.py REF PAD  tx ty  [REF2 PAD2]"""
import pcbnew, sys, math, heapq
import numpy as np, shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
CL=mm(0.155); VD=mm(0.5); VR=VD/2; TW=mm(0.15)
fps={f.GetReference():f for f in b.GetFootprints()}
def pad(ref,num): return [p for p in fps[ref].Pads() if p.GetNumber()==num][0]
A=pad(sys.argv[1],sys.argv[2]); NN=A.GetNetname(); net=A.GetNet()

FL,IN=[pcbnew.F_Cu],[pcbnew.In2_Cu,pcbnew.In3_Cu]
obs={l:[] for l in [pcbnew.F_Cu,pcbnew.B_Cu]+IN}; holes=[]
for f in fps.values():
    for p in f.Pads():
        o=p.GetEffectivePolygon().Outline(0); g=Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
        th=p.GetDrillSize().x>0
        if th: holes.append(Point(p.GetPosition().x,p.GetPosition().y).buffer(p.GetDrillSize().x/2))
        if p.GetNetname()==NN: continue
        for l in obs:
            if p.IsOnLayer(l) or th: obs[l].append(g)
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T:
        holes.append(Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetDrillValue()/2))
        if t.GetNetname()==NN: continue
        g=Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2)
        for l in obs: obs[l].append(g)
    elif t.GetNetname()!=NN and t.GetLayer() in obs:
        obs[t.GetLayer()].append(LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2))
tree={l:shapely.STRtree(v) for l,v in obs.items()}; htree=shapely.STRtree(holes)
def clear(l,g,c=CL):
    gc=g.buffer(c); return not any(obs[l][j].intersects(gc) for j in tree[l].query(gc))
def via_ok(v):
    g=Point(v).buffer(VR)
    if any(holes[j].distance(Point(v))<mm(0.25)+VR*0+mm(0.125) for j in htree.query(Point(v).buffer(mm(0.6)))): return False
    return all(clear(l,g) for l in obs)
def escape(p0):
    """best via spot near p0 reachable with a straight F.Cu stub"""
    best=None
    for i in range(-20,21):
        for j in range(-20,21):
            v=(p0[0]+mm(i*0.1),p0[1]+mm(j*0.1)); d=math.dist(v,p0)
            if d>mm(2.0) or (best and d>=best[0]): continue
            if not via_ok(v): continue
            if d>1 and not clear(pcbnew.F_Cu, LineString([p0,v]).buffer(TW/2)): continue
            best=(d,v)
    return best and best[1]
a0=(A.GetPosition().x,A.GetPosition().y)
V=escape(a0)
if not V: print(sys.argv[1],sys.argv[2],'no spot'); sys.exit(1)
via=pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*map(int,V))); via.SetWidth(int(VD)); via.SetDrill(mm(0.25)); via.SetNet(net); b.Add(via)
if math.dist(V,a0)>1:
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*map(int,a0))); t.SetEnd(pcbnew.VECTOR2I(*map(int,V))); t.SetWidth(int(TW)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print(sys.argv[1],sys.argv[2],'via at',[round(c/1e6,2) for c in V])
