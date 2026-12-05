"""straighten.py [board]: replace jagged track chains with octilinear (0/45/90) polylines, clearance-checked.
Anchors (kept fixed): pads, vias, junctions (degree != 2), width changes, T-landings. Chains with a T landing on them are skipped."""
import pcbnew, sys, math, collections, shapely, os
from shapely.geometry import Point, LineString, Polygon, box
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM; T=pcbnew.ToMM
CLR=mm(float(os.environ.get('CLR',0.165))); ONLY=os.environ.get('ONLY')
LAY=[pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.B_Cu]
eb=b.GetBoardEdgesBoundingBox(); BOARD=box(eb.GetLeft()+mm(0.5),eb.GetTop()+mm(0.5),eb.GetRight()-mm(0.5),eb.GetBottom()-mm(0.5))
def poly(o): return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
# ---- obstacles (other-net copper) per layer
obs={l:[] for l in LAY}; padgeo=[]
for f in b.GetFootprints():
    for q in f.Pads():
        g=poly(q.GetEffectivePolygon().Outline(0)); key=q.GetNetCode() if q.GetNetCode()>0 else -id(q)
        for l in LAY:
            if q.IsOnLayer(l) or q.HasHole(): obs[l].append((g,key))
        padgeo.append((g,q.GetNetCode(),[l for l in LAY if q.IsOnLayer(l) or q.HasHole()]))
vias=[]
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T:
        g=Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2); vias.append((t.GetPosition().x,t.GetPosition().y,t.GetNetCode(),t.GetWidth()))
        for l in LAY: obs[l].append((g,t.GetNetCode()))
for z in b.Zones():
    if z.GetIsRuleArea():
        for l in LAY:
            if z.IsOnLayer(l) and z.GetDoNotAllowTracks(): obs[l].append((poly(z.Outline().Outline(0)),-999))
        continue
    if z.GetZoneName().startswith('GND pour') or z.GetZoneName().startswith('GND plane'): continue
    for l in LAY:
        if z.IsOnLayer(l):
            fp=z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()): obs[l].append((poly(fp.Outline(i)).buffer(0),z.GetNetCode()))
conn=collections.defaultdict(list)   # net -> [(geom, layers, id)]
for k,(g,n,ls) in enumerate(padgeo):
    if n>0: conn[n].append((g,set(ls),'p%d'%k))
for k,(vx,vy,vn,vw) in enumerate(vias): conn[vn].append((Point(vx,vy).buffer(vw/2),set(LAY),'v%d'%k))
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode()<=0: continue
    for l in LAY:
        if z.IsOnLayer(l):
            fp=z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()): conn[z.GetNetCode()].append((poly(fp.Outline(i)).buffer(0),{l},'z%s%d%d'%(z.m_Uuid.AsString(),l,i)))
def touches(net,layer,geoms):
    out=set()
    for g,ls,i in conn[net]:
        if layer in ls and any(g.intersects(x) for x in geoms): out.add(i)
    return out
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
segid={}
trk_obs={l:[] for l in LAY}
for t in segs:
    if t.GetLayer() not in obs: continue
    g=LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2)
    trk_obs[t.GetLayer()].append([g,t.GetNetCode(),True,t])
def rebuild():
    global TR, TT
    TR={l:shapely.STRtree([g for g,n in obs[l]]) for l in LAY}
    TT={l:shapely.STRtree([it[0] for it in trk_obs[l]]) for l in LAY}
rebuild()
def clear(layer,g,net):
    gc=g.buffer(CLR)
    if not BOARD.contains(g): return False
    for j in TR[layer].query(gc):
        og,on=obs[layer][j]
        if on!=net and og.intersects(gc): return False
    for j in TT[layer].query(gc):
        it=trk_obs[layer][j]
        if it[2] and it[1]!=net and it[0].intersects(gc): return False
    return True

import numpy as np
def octi2(p,q):
    dx=q[0]-p[0]; dy=q[1]-p[1]; ax,ay=abs(dx),abs(dy); E=1500
    if ax<E or ay<E or abs(ax-ay)<E: return [[p,q]]
    sx=1 if dx>0 else -1; sy=1 if dy>0 else -1; d=min(ax,ay)
    return [[p,(p[0]+sx*d,p[1]+sy*d),q],[p,(q[0]-sx*d,q[1]-sy*d),q]]
def interior(u,v,w):
    a=(u[0]-v[0],u[1]-v[1]); c=(w[0]-v[0],w[1]-v[1]); na=math.hypot(*a); nc=math.hypot(*c)
    if na==0 or nc==0: return 180
    return math.degrees(math.acos(max(-1,min(1,(a[0]*c[0]+a[1]*c[1])/na/nc))))
def offang(u,v):
    a=math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))%45; return min(a,45-a)>1
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetLayer() in LAY]
node=collections.defaultdict(list)
for t in segs:
    for p in (t.GetStart(),t.GetEnd()): node[(t.GetNetCode(),t.GetLayer(),p.x//1000,p.y//1000)].append(t)
viaxy={(vx,vy) for vx,vy,vn,vw in vias}
padpolys=[(g,n,ls) for g,n,ls in padgeo if n>0]
fixed=0; tried=0; kill=[]; adds=[]
for t in segs:
    s0=(t.GetStart().x,t.GetStart().y); e0=(t.GetEnd().x,t.GetEnd().y)
    if not offang(s0,e0): continue
    net=t.GetNetCode(); layer=t.GetLayer(); w=t.GetWidth()
    for E_,V in ((e0,s0),(s0,e0)):
        pad=[g for g,n,ls in padpolys if n==net and layer in ls and g.contains(Point(*E_))]
        if not pad or E_ in viaxy: continue
        # other segments at E_ (must be none: pad end must be a free end)
        if len(node[(net,layer,E_[0]//1000,E_[1]//1000)])!=1: continue
        g=pad[0]; tried+=1
        # neighbour at V for the bend check
        nb=[x for x in node[(net,layer,V[0]//1000,V[1]//1000)] if x is not t]
        prevpt=None
        if len(nb)==1:
            o=nb[0]; prevpt=(o.GetEnd().x,o.GetEnd().y) if (o.GetStart().x//1000,o.GetStart().y//1000)==(V[0]//1000,V[1]//1000) else (o.GetStart().x,o.GetStart().y)
        inner=g.buffer(-w/2-3000)
        if inner.is_empty or inner.area<1e6: inner=g.buffer(-3000)
        x0,y0,x1,y1=inner.bounds; st=mm(0.025)
        cands=[]
        for X in np.arange(x0,x1+1,st):
            for Y in np.arange(y0,y1+1,st):
                q=(float(X),float(Y))
                if inner.contains(Point(q)): cands.append(q)
        best=None
        for q in sorted(cands,key=lambda c:math.dist(c,V))[:4000]:
            for pl in octi2(V,q):
                if prevpt and interior(prevpt,V,pl[1])<134: continue
                if len(pl)==3 and interior(pl[0],pl[1],pl[2])<134: continue
                L=sum(math.dist(a,c) for a,c in zip(pl,pl[1:]))
                if best and L>=best[0]: continue
                if all(clear(layer,LineString([a,c]).buffer(w/2),net) for a,c in zip(pl,pl[1:]) if math.dist(a,c)>=1): best=(L,pl)
            if best and math.dist(q,V)>best[0]+mm(0.5): break
        if best:
            kill.append(t); adds.append((net,layer,w,best[1])); fixed+=1
            for it in trk_obs[layer]:
                if it[3] is t: it[2]=False
            for a,c in zip(best[1],best[1][1:]):
                if math.dist(a,c)>=1: trk_obs[layer].append([LineString([a,c]).buffer(w/2),net,True,None])
            TT[layer]=shapely.STRtree([it[0] for it in trk_obs[layer]])
        break
for net,layer,w,pl in adds:
    for a,c in zip(pl,pl[1:]):
        if math.dist(a,c)<1: continue
        n=pcbnew.PCB_TRACK(b); n.SetStart(pcbnew.VECTOR2I(int(round(a[0])),int(round(a[1])))); n.SetEnd(pcbnew.VECTOR2I(int(round(c[0])),int(round(c[1])))); n.SetWidth(w); n.SetLayer(layer); n.SetNetCode(net); b.Add(n)
for t in kill: b.Remove(t)
b.Save(P); print('pad-entry segments tried',tried,'fixed',fixed)
