"""Delete zero-length tracks; merge collinear same-width segment pairs at degree-2 nodes not touching pads/vias/other tracks."""
import pcbnew, sys, math, collections
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P)
z=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetLength()==0]
vias={(t.GetPosition().x//1000,t.GetPosition().y//1000,t.GetNetCode()) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T}
pads=[]
for f in b.GetFootprints():
    for q in f.Pads(): pads.append(q)
merged=0
for rnd in range(1):
    segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetLength()>0]
    kill=list(z)
    node=collections.defaultdict(list)
    for t in segs:
        for p in (t.GetStart(),t.GetEnd()): node[(t.GetNetCode(),t.GetLayer(),p.x//1000,p.y//1000)].append(t)
    # endpoints of all tracks (any layer) to detect landings near a node
    allend=collections.Counter((t.GetNetCode(),t.GetLayer(),round(p.x/20000),round(p.y/20000)) for t in segs for p in (t.GetStart(),t.GetEnd()))
    done=set(); n=0
    for k,v in node.items():
        if len(v)!=2: continue
        a,c=v
        if id(a) in done or id(c) in done or a.GetWidth()!=c.GetWidth(): continue
        net,l,x,y=k
        if (x,y,net) in vias: continue
        if allend[(net,l,round(x*1000/20000),round(y*1000/20000))]>2: continue
        P0=pcbnew.VECTOR2I(x*1000,y*1000)
        if any(q.GetNetCode()==net and q.IsOnLayer(l) and q.HitTest(P0) for q in pads): continue
        far=lambda t:(t.GetEnd() if (t.GetStart().x//1000,t.GetStart().y//1000)==(x,y) else t.GetStart())
        A=far(a); C=far(c)
        u=(A.x-x*1000,A.y-y*1000); w=(C.x-x*1000,C.y-y*1000)
        cr=u[0]*w[1]-u[1]*w[0]; nu=math.hypot(*u); nw=math.hypot(*w)
        if nu==0 or nw==0 or abs(cr)/(nu*nw)>0.002 or (u[0]*w[0]+u[1]*w[1])>0: continue
        Ax,Ay,Cx,Cy=A.x,A.y,C.x,C.y
        a.SetStart(pcbnew.VECTOR2I(Ax,Ay)); a.SetEnd(pcbnew.VECTOR2I(Cx,Cy)); kill.append(c); done.add(id(a)); done.add(id(c)); n+=1
    merged+=n
    for t in kill: b.Remove(t)
b.Save(P); print('zero-length removed',len(z),'collinear merged',merged)
