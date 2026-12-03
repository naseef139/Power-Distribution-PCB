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
T=(mm(float(sys.argv[3])),mm(float(sys.argv[4])))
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
V1=escape(a0)
AT=len(sys.argv)>5 and sys.argv[5]=='atT'
NETMODE=len(sys.argv)>5 and sys.argv[5]=='net'
if AT:
    V2=None
    for i in range(-3,4):
        for j in range(-3,4):
            v=(T[0]+mm(i*0.05),T[1]+mm(j*0.05))
            if V2 is None and via_ok(v): V2=v
elif NETMODE:
    V2=None; bestd=None
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_VIA_T or t.GetNetname()!=NN or t.GetLayer() not in (pcbnew.F_Cu,pcbnew.B_Cu): continue
        s_,e_=t.GetStart(),t.GetEnd(); L_=math.dist((s_.x,s_.y),(e_.x,e_.y)); n=max(1,int(L_/mm(0.2)))
        for k in range(n+1):
            v=(s_.x+(e_.x-s_.x)*k/n, s_.y+(e_.y-s_.y)*k/n); d=math.dist(v,V1 or a0)
            if d<mm(3): continue
            if (bestd is None or d<bestd) and via_ok(v): V2=v; bestd=d
    T=V2; AT=True
else: V2=escape(T)
print('vias',V1 and [round(c/1e6,2) for c in V1],V2 and [round(c/1e6,2) for c in V2])
if not (V1 and V2): sys.exit(1)
def route(layer):
    G=mm(0.1); x0=min(V1[0],V2[0])-mm(6); y0=min(V1[1],V2[1])-mm(6); x1=max(V1[0],V2[0])+mm(6); y1=max(V1[1],V2[1])+mm(6)
    x0=V1[0]-round((V1[0]-x0)/G)*G; y0=V1[1]-round((V1[1]-y0)/G)*G
    nx=int((x1-x0)/G)+1; ny=int((y1-y0)/G)+1
    XX,YY=np.meshgrid(x0+np.arange(nx)*G, y0+np.arange(ny)*G)
    og=[obs[layer][j] for j in tree[layer].query(box(x0,y0,x1,y1))]
    hard=shapely.contains_xy(unary_union(og).buffer(CL+TW/2+mm(0.01)),XX,YY) if og else np.zeros(XX.shape,bool)
    cell=lambda p:(int(round((p[1]-y0)/G)),int(round((p[0]-x0)/G)))
    s,g=cell(V1),cell(V2); hard[s]=False; hard[g]=False
    H=lambda c: math.hypot(c[0]-g[0],c[1]-g[1]); dist={s:0}; prev={}; pq=[(H(s),s)]
    while pq:
        d,c=heapq.heappop(pq)
        if c==g: break
        for dr,dq,k in ((0,1,1),(1,0,1),(0,-1,1),(-1,0,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)):
            n=(c[0]+dr,c[1]+dq)
            if 0<=n[0]<ny and 0<=n[1]<nx and not hard[n] and dist[c]+k<dist.get(n,1e18):
                dist[n]=dist[c]+k; prev[n]=c; heapq.heappush(pq,(dist[n]+H(n),n))
    if g not in prev: return None
    path=[g]
    while path[-1]!=s: path.append(prev[path[-1]])
    pts=[(int(x0+c[1]*G),int(y0+c[0]*G)) for c in reversed(path)]; pts[0]=V1; pts[-1]=V2
    sp=[pts[0]]
    for i in range(1,len(pts)-1):
        (ax,ay),(bx,by),(cx,cy)=sp[-1],pts[i],pts[i+1]
        if (bx-ax)*(cy-by)-(by-ay)*(cx-bx)!=0: sp.append(pts[i])
    sp.append(pts[-1])
    if not all(clear(layer,LineString([u,v]).buffer(TW/2)) for u,v in zip(sp,sp[1:])): return None
    return sp
for layer in IN:
    sp=route(layer)
    if sp: break
if not sp: print('no inner path'); sys.exit(1)
def trk(u,v,l):
    if u==v: return
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*map(int,u))); t.SetEnd(pcbnew.VECTOR2I(*map(int,v))); t.SetWidth(int(TW)); t.SetLayer(l); t.SetNet(net); b.Add(t)
for v in (V1,V2):
    via=pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*map(int,v))); via.SetWidth(int(VD)); via.SetDrill(mm(0.25)); via.SetNet(net); b.Add(via)
trk(a0,V1,pcbnew.F_Cu)
if not AT: trk(V2,T,pcbnew.F_Cu)
elif T!=V2: trk(V2,T,pcbnew.B_Cu)
for u,v in zip(sp,sp[1:]): trk(u,v,layer)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print('linked on', b.GetLayerName(layer), len(sp)-1, 'segments')
