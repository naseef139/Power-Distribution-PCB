"""Close short open connections with straight / one-bend tracks, and GND/plane pads with a via; exact clearance check."""
import pcbnew, re, math, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
CLR=mm(0.16); HCLR=mm(0.26)
L={pcbnew.F_Cu:'F.Cu',pcbnew.B_Cu:'B.Cu'}
def padpoly(q):
    o=q.GetEffectivePolygon().Outline(0); return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
items={l:[] for l in L}; holes=[]
for f in b.GetFootprints():
    for q in f.Pads():
        g=padpoly(q)
        for l in L:
            if q.IsOnLayer(l): items[l].append((g,q.GetNetname()))
        if q.GetDrillSize().x>0: holes.append((Point(q.GetPosition().x,q.GetPosition().y).buffer(q.GetDrillSize().x/2),q.GetNetname()))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T:
        g=Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2)
        for l in L: items[l].append((g,t.GetNetname()))
        holes.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetDrillValue()/2),t.GetNetname()))
    elif t.GetLayer() in L:
        items[t.GetLayer()].append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetNetname()))
import pwrobst
for _g,_n,_l in pwrobst.rects(b):
    if _l in items: items[_l].append((_g,_n))
def ok(l,g,net):
    for gg,n in items[l]:
        if n!=net and gg.distance(g)<CLR: return False
    return True
INN=[]
for t in b.GetTracks():
    if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer() in (pcbnew.In2_Cu,pcbnew.In3_Cu):
        INN.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetNetname()))
def okhole(g,net):
    if any(n!=net and gg.distance(g)<mm(0.4) for gg,n in INN): return False
    return all(gg.distance(g)>=HCLR for gg,n in holes)
def add_track(l,pts,w,net):
    for u,v in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(int(u[0]),int(u[1]))); t.SetEnd(pcbnew.VECTOR2I(int(v[0]),int(v[1]))); t.SetWidth(int(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
        items[l].append((LineString([u,v]).buffer(w/2),net))
def add_via(p,net,d=0.5):
    v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(int(p[0]),int(p[1]))); v.SetWidth(mm(d)); v.SetDrill(mm(d/2)); v.SetNet(b.FindNet(net)); b.Add(v)
    for l in L: items[l].append((Point(p).buffer(mm(d)/2),net))
    holes.append((Point(p).buffer(mm(d/2)/2),net))
fps={f.GetReference():f for f in b.GetFootprints()}
def findpad(s):
    m=re.search(r"Pad (\S+) \[.*\] of (\w+)",s)
    if not m: return None
    return [q for q in fps[m.group(2)].Pads() if q.GetNumber()==m.group(1)][0]
def findtrack(s,net):
    m=re.search(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)",s); x,y=mm(float(m.group(1))),mm(float(m.group(2)))
    best=None
    for t in b.GetTracks():
        if t.Type()!=pcbnew.PCB_VIA_T and t.GetNetname()==net:
            for p in (t.GetStart(),t.GetEnd()):
                d=math.dist((p.x,p.y),(x,y))
                if best is None or d<best[0]: best=(d,(p.x,p.y),t.GetLayer())
    return best
r=open('/tmp/drc.rpt').read(); done=0
for it in re.split(r"\n(?=\[)", r):
    if not it.startswith("[unconnected_items]"): continue
    a,c=[l.strip() for l in it.splitlines()[2:4]]
    net=re.search(r"\[([^\]]+)\]",a).group(1)
    if findpad(a) is not None: pa, other = findpad(a), c
    elif findpad(c) is not None: pa, other = findpad(c), a
    else: continue
    A=(pa.GetPosition().x,pa.GetPosition().y); la=pcbnew.F_Cu if pa.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    targets=[]
    pb=findpad(other)
    if pb is not None: targets.append(((pb.GetPosition().x,pb.GetPosition().y),la))
    if net in ("GND", "VBUS"):
        f_ = pa.GetParent()
        for q in f_.Pads():
            if q.GetNetname() == net and q.GetNumber() != pa.GetNumber():
                from shapely.ops import nearest_points
                npt = nearest_points(padpoly(q), Point(A))[0]
                cx_, cy_ = q.GetPosition().x, q.GetPosition().y
                # aim 0.15 mm inside the pad edge
                d_ = math.dist((npt.x, npt.y), (cx_, cy_)) or 1
                targets.append(((npt.x + (cx_ - npt.x) * mm(0.15) / d_, npt.y + (cy_ - npt.y) * mm(0.15) / d_), la))
    if "Track" in other:
        tt=findtrack(other,net)
        if tt: targets.append((tt[1],tt[2]))
    success=False
    for B,lb in targets:
        if math.dist(A,B)>mm(6) or math.dist(A,B)<mm(0.05) or lb!=la: continue
        for w in (mm(0.25),mm(0.2),mm(0.15)):
            mids=[None,(A[0],B[1]),(B[0],A[1])]
            dx,dy=B[0]-A[0],B[1]-A[1]; s=min(abs(dx),abs(dy))
            mids+= [(A[0]+math.copysign(s,dx),A[1]+math.copysign(s,dy)),(B[0]-math.copysign(s,dx),B[1]-math.copysign(s,dy))]
            for m in mids:
                pts=[A,B] if m is None else [A,m,B]
                g=LineString(pts).buffer(w/2)
                if ok(la,g,net): add_track(la,pts,w,net); success=True; break
            if success: break
        if success: break
    if not success and net in ("GND", "VBUS"):
        # via to the GND plane next to the pad
        for rr in (0.55,0.7,0.85,1.0,1.2,1.5):
            for k in range(24):
                ang=2*math.pi*k/24; V=(A[0]+mm(rr)*math.cos(ang),A[1]+mm(rr)*math.sin(ang))
                vg=Point(V).buffer(mm(0.25))
                tg=LineString([A,V]).buffer(mm(0.1))
                if ok(la,tg,net) and all(ok(l,vg,net) for l in L) and okhole(Point(V).buffer(mm(0.125)),net):
                    add_track(la,[A,V],mm(0.2),net); add_via(V,net); success=True; break
            if success: break
    if success: done+=1; print("closed", net, pa.GetNumber())
b.Save(P); print("direct closed", done)
