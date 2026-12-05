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
# ---- graph
Q=lambda p:(round(p[0]/1000),round(p[1]/1000))   # 1 um key
node=collections.defaultdict(list)
for t in segs:
    if t.GetLayer() not in obs: continue
    for p in (t.GetStart(),t.GetEnd()): node[(t.GetNetCode(),t.GetLayer())+Q((p.x,p.y))].append(t)
def is_anchor(k):
    net,l,x,y=k; v=node[k]
    if any(n==net and ll==l and math.dist((px,py),(x*1000,y*1000))<w for n,ll,px,py,w in landpts): return True
    if len(v)!=2: return True
    if v[0].GetWidth()!=v[1].GetWidth(): return True
    pt=Point(x*1000,y*1000)
    for g,ls,i in conn[net]:
        if i[0] in 'pv' and l in ls and g.buffer(1000).contains(pt): return True
    for vx,vy,vn,vw in vias:
        if vn==net and abs(vx-x*1000)<vw/2 and abs(vy-y*1000)<vw/2: return True
    return False
# T-landings: degree-1 endpoints lying on the interior of another same-net segment -> lock host chains
lockseg=set(); landpts=[]
for k,v in node.items():
    if len(v)==1:
        net,l,x,y=k; p=Point(x*1000,y*1000)
        for t in segs:
            if t is v[0] or t.GetNetCode()!=net or t.GetLayer()!=l: continue
            if LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).distance(p)<t.GetWidth()/2:
                if min(math.dist((t.GetStart().x,t.GetStart().y),(p.x,p.y)),math.dist((t.GetEnd().x,t.GetEnd().y),(p.x,p.y)))<t.GetWidth()/2:
                    landpts.append((net,l,p.x,p.y,t.GetWidth()))
                else: lockseg.add(t.m_Uuid.AsString())
seen=set(); chains=[]
for t in segs:
    if t.GetLayer() not in obs or t.m_Uuid.AsString() in seen: continue
    # walk both directions to anchors
    def walk(t0,startk):
        pts=[startk]; cur=t0; k=startk; used=[t0]
        while True:
            s=(cur.GetNetCode(),cur.GetLayer())+Q((cur.GetStart().x,cur.GetStart().y)); e=(cur.GetNetCode(),cur.GetLayer())+Q((cur.GetEnd().x,cur.GetEnd().y))
            nk=e if s==k else s; pts.append(nk)
            if is_anchor(nk): return pts,used
            nxt=[x for x in node[nk] if x is not cur][0]
            if nxt in used: return pts,used
            used.append(nxt); cur=nxt; k=nk
    s=(t.GetNetCode(),t.GetLayer())+Q((t.GetStart().x,t.GetStart().y)); e=(t.GetNetCode(),t.GetLayer())+Q((t.GetEnd().x,t.GetEnd().y))
    a,ua=walk(t,s); c,uc=walk(t,e)
    used=list({id(x):x for x in ua+uc}.values())
    for x in used: seen.add(x.m_Uuid.AsString())
    pts=list(reversed(a))[:-1]+[s]+c[1:] if False else None
    # order: from anchor end of 'a' walk back through s then e then to end of c
    path=list(reversed(a[1:]))+[a[0]]  # a[0]==s ... reversed so path goes anchorA ... s
    path=path+c[1:]
    chains.append((t.GetNetCode(),t.GetLayer(),t.GetWidth(),[(x*1000,y*1000) for _,_,x,y in path],used))
def octi(p,q):
    dx=q[0]-p[0]; dy=q[1]-p[1]; ax,ay=abs(dx),abs(dy); E=1500
    if ax<E or ay<E or abs(ax-ay)<E: return [[p,q]]
    sx=1 if dx>0 else -1; sy=1 if dy>0 else -1; d=min(ax,ay)
    m1=(p[0]+sx*d,p[1]+sy*d); m2=(q[0]-sx*d,q[1]-sy*d)
    if ax>ay: r=(ax-ay); h1=(p[0]+sx*r/2,p[1]); h2=(q[0]-sx*r/2,q[1])
    else: r=(ay-ax); h1=(p[0],p[1]+sy*r/2); h2=(q[0],q[1]-sy*r/2)
    return [[p,m1,q],[p,m2,q],[p,h1,(h1[0]+sx*d,h1[1]+sy*d) if True else None,q] if False else [p,h1,(h1[0]+ (q[0]-h2[0]) if False else h2[0], h2[1]) ,q] if False else [p,m2,q]] if False else [[p,m1,q],[p,m2,q],[p,h1,(h1[0]+sx*d,h1[1]+sy*d),q]]
def interior(u,v,w):
    a=(u[0]-v[0],u[1]-v[1]); c=(w[0]-v[0],w[1]-v[1]); na=math.hypot(*a); nc=math.hypot(*c)
    if na==0 or nc==0: return 180
    return math.degrees(math.acos(max(-1,min(1,(a[0]*c[0]+a[1]*c[1])/na/nc))))
def ok_poly(pl,layer,w,net):
    for u,v in zip(pl,pl[1:]):
        if math.dist(u,v)<1: continue
        if not clear(layer,LineString([u,v]).buffer(w/2),net): return False
    return True
def bad(pts):
    if len(pts)<3: 
        u,v=pts[0],pts[-1]; a=math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))%45
        return min(a,45-a)>1
    for u,v in zip(pts,pts[1:]):
        L=math.dist(u,v); a=math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))%45
        if L<mm(0.25) or min(a,45-a)>1: return True
    for u,v,w in zip(pts,pts[1:],pts[2:]):
        if interior(u,v,w)<134: return True
    return len(pts)>3 and sum(math.dist(u,v) for u,v in zip(pts,pts[1:]))>0 and False
changed=0; segs_before=0; segs_after=0; skipped_lock=0
for net,layer,w,pts,used in chains:
    if ONLY and not b.FindNet(net) is None and ONLY not in used[0].GetNetname(): continue
    if any(x.m_Uuid.AsString() in lockseg for x in used): skipped_lock+=1; continue
    if not bad(pts): continue
    # greedy octilinear shortcut over original vertices
    out=[pts[0]]; i=0; n=len(pts)-1
    while i<n:
        done=False
        for j in range(n,i,-1):
            for cand in octi(out[-1],pts[j]):
                if len(out)>=2 and interior(out[-2],out[-1],cand[1])<134: continue
                if ok_poly(cand,layer,w,net):
                    out+=cand[1:]; i=j; done=True; break
            if done: break
        if not done: out.append(pts[i+1]); i+=1
    # merge collinear
    m=[out[0]]
    for k in range(1,len(out)-1):
        if math.dist(m[-1],out[k])<1: continue
        if interior(m[-1],out[k],out[k+1])>179.5: continue
        m.append(out[k])
    m.append(out[-1])
    def padof(pt):
        P0=Point(*pt)
        for g,ls,i in conn[net]:
            if i[0]=='p' and layer in ls and g.contains(P0): return g
        return None
    def entry_fix(m, rev):
        seq=list(reversed(m)) if rev else list(m)
        g=padof(seq[-1])
        if g is None or len(seq)<2: return m
        prev=seq[-2]; last=(seq[-2],seq[-1])
        a=math.degrees(math.atan2(seq[-1][1]-prev[1],seq[-1][0]-prev[0]))%45
        ok_ang=min(a,45-a)<=1 and (len(seq)<3 or interior(seq[-3],seq[-2],seq[-1])>=134)
        if ok_ang: return m
        inner=g.buffer(-w/2-2000)
        if inner.is_empty: inner=g.buffer(-1000)
        best=None
        for ang in range(0,360,45):
            dx,dy=math.cos(math.radians(ang)),math.sin(math.radians(ang))
            ray=LineString([prev,(prev[0]+dx*mm(10),prev[1]+dy*mm(10))])
            hit=ray.intersection(inner)
            if hit.is_empty: continue
            # nearest point of entry into the pad interior
            pts_=list(hit.coords) if hit.geom_type=='LineString' else [c for gg in getattr(hit,'geoms',[]) for c in gg.coords]
            if not pts_: continue
            q=min(pts_,key=lambda c:math.dist(c,prev))
            if len(seq)>=3 and interior(seq[-3],prev,q)<134: continue
            if not ok_poly([prev,q],layer,w,net): continue
            d=math.dist(prev,q)
            if best is None or d<best[0]: best=(d,q)
        if best is None: return m
        seq=seq[:-1]+[best[1]]
        return list(reversed(seq)) if rev else seq
    if not any(i[0]=='v' for g,ls,i in conn[net] if g.contains(Point(*m[-1]))): m=entry_fix(m,False)
    if not any(i[0]=='v' for g,ls,i in conn[net] if g.contains(Point(*m[0]))): m=entry_fix(m,True)
    if len(m)-1>=len(used) and not bad(pts)==True: continue
    oldlen=sum(math.dist(u,v) for u,v in zip(pts,pts[1:])); newlen=sum(math.dist(u,v) for u,v in zip(m,m[1:]))
    if newlen>oldlen*1.15+mm(0.5): continue
    if len(m)-1>len(used): continue
    before=touches(net,layer,[LineString([(x.GetStart().x,x.GetStart().y),(x.GetEnd().x,x.GetEnd().y)]).buffer(x.GetWidth()/2) for x in used])
    after=touches(net,layer,[LineString([u,v]).buffer(w/2) for u,v in zip(m,m[1:]) if math.dist(u,v)>=1])
    if before!=after: continue
    # apply
    for x in used:
        for it in trk_obs[layer]:
            if it[3] is x: it[2]=False
        b.Remove(x)
    for u,v in zip(m,m[1:]):
        if math.dist(u,v)<1: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(int(round(u[0])),int(round(u[1])))); t.SetEnd(pcbnew.VECTOR2I(int(round(v[0])),int(round(v[1])))); t.SetWidth(w); t.SetLayer(layer); t.SetNetCode(net); b.Add(t)
        trk_obs[layer].append([LineString([u,v]).buffer(w/2),net,True,t])
    TT[layer]=shapely.STRtree([it[0] for it in trk_obs[layer]])
    changed+=1; segs_before+=len(used); segs_after+=len(m)-1
b.Save(P); print('chains',len(chains),'rebuilt',changed,'segments',segs_before,'->',segs_after,'locked(T-landing) skipped',skipped_lock)
