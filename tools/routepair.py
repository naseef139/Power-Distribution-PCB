"""routepair.py NET WIN GRID [ax ay bx by] : join the two closest connectivity clusters of NET (or given points) with the 4-layer A*."""
import pcbnew, sys, math, shapely
import miniroute4 as M
from shapely.geometry import LineString, Point
import os; M.W_TR=float(os.environ.get("WTR",M.W_TR)); M.VIA_D=float(os.environ.get("VD",M.VIA_D)); M.VIA_DR=float(os.environ.get("VDR",M.VIA_DR))
mm=pcbnew.FromMM; b=pcbnew.LoadBoard(M.PCB); net=sys.argv[1]; win=float(sys.argv[2]); G=mm(float(sys.argv[3]))
NN=[str(n) for n in b.GetNetsByName().keys()]; full=net if net in NN else [n for n in NN if n.endswith(net)][0]
b.BuildConnectivity(); C=b.GetConnectivity()
if len(sys.argv)>7:
    a=(mm(float(sys.argv[4])),mm(float(sys.argv[5]))); c=(mm(float(sys.argv[6])),mm(float(sys.argv[7]))); lc=[pcbnew.F_Cu] if len(sys.argv)>8 and "F" in sys.argv[8].split(",")[-1:] else M.L; la=[pcbnew.F_Cu] if len(sys.argv)>8 and sys.argv[8].startswith("F,") else M.L
else:
    # endpoints: pads + via positions + track ends, clustered by connectivity
    pts=[]
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNetname()==full: pts.append((q, (q.GetPosition().x,q.GetPosition().y), [l for l in M.L if q.IsOnLayer(l)]))
    for t in b.GetTracks():
        if t.GetNetname()!=full: continue
        if t.Type()==pcbnew.PCB_VIA_T: pts.append((t,(t.GetPosition().x,t.GetPosition().y),M.L))
        else:
            for p in (t.GetStart(),t.GetEnd()): pts.append((t,(p.x,p.y),[t.GetLayer()]))
    # union-find on touching same-net items (per layer)
    geo=[]
    for k,(o,p,l) in enumerate(pts):
        if isinstance(o,pcbnew.PAD):
            ol=o.GetEffectivePolygon().Outline(0); g=shapely.Polygon([(ol.CPoint(i).x,ol.CPoint(i).y) for i in range(ol.PointCount())])
            geo.append((g,set(l) if not o.HasHole() else set(M.L)))
        elif o.Type()==pcbnew.PCB_VIA_T: geo.append((Point(*p).buffer(o.GetWidth()/2),set(M.L)))
        else: geo.append((LineString([(o.GetStart().x,o.GetStart().y),(o.GetEnd().x,o.GetEnd().y)]).buffer(o.GetWidth()/2),{o.GetLayer()}))
    for z in b.Zones():
        if z.GetNetname()!=full or z.GetIsRuleArea(): continue
        for L in M.L:
            if z.IsOnLayer(L):
                fp=z.GetFilledPolysList(L)
                for i in range(fp.OutlineCount()):
                    ol=fp.Outline(i); pts.append((z,(ol.CPoint(0).x,ol.CPoint(0).y),[L])); geo.append((shapely.Polygon([(ol.CPoint(j).x,ol.CPoint(j).y) for j in range(ol.PointCount())]).buffer(0),{L}))
    par=list(range(len(pts)))
    def fd(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for i in range(len(geo)):
        for j in range(i+1,len(geo)):
            if geo[i][1]&geo[j][1] and geo[i][0].buffer(1000).intersects(geo[j][0]): par[fd(i)]=fd(j)
    cs=[(fd(k),p,l) for k,(o,p,l) in enumerate(pts) if not isinstance(o,pcbnew.ZONE)]
    best=None
    for i,(ci,p,l) in enumerate(cs):
        for cj,q,m in cs[i+1:]:
            if ci==cj: continue
            d=math.dist(p,q)
            if best is None or d<best[0]: best=(d,p,q,l,m)
    if not best: print('single cluster'); sys.exit()
    _,a,c,la,lc=best; print('closest gap %.1f mm'%pcbnew.ToMM(best[0]), [round(pcbnew.ToMM(v),2) for v in a+c])
import neck, pwrobst
idx=neck.Index(b)
for g,n,l in pwrobst.rects(b):
    if l in idx.items: idx.items[l].append((g,n,'pad'))
idx.trees={l:shapely.STRtree([g for g,n,k in v]) for l,v in idx.items.items()}
res=M.route_one(b,idx,full,a,c,la,lc,win=win,G=G)
if not res: print('no path'); sys.exit(1)
segs,vias=res; ni=b.FindNet(full); ok=True
for layer,pts in segs:
    p2=M.simplify(pts)
    for u,v in zip(p2,p2[1:]):
        if u!=v and not idx.clear(layer,LineString([u,v]).buffer(mm(M.W_TR)/2),full,mm(0.155)): ok=False
for v in vias:
    for layer in idx.items:
        if not idx.clear(layer,Point(*v).buffer(mm(M.VIA_D)/2),full,mm(0.155)): ok=False
if not ok: print('clearance fail'); sys.exit(1)
for layer,pts in segs:
    p2=M.simplify(pts)
    for u,v in zip(p2,p2[1:]):
        if u==v: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*u)); t.SetEnd(pcbnew.VECTOR2I(*v)); t.SetWidth(mm(M.W_TR)); t.SetLayer(layer); t.SetNet(ni); b.Add(t)
for v in vias:
    w=pcbnew.PCB_VIA(b); w.SetPosition(pcbnew.VECTOR2I(*v)); w.SetWidth(mm(M.VIA_D)); w.SetDrill(mm(M.VIA_DR)); w.SetNet(ni); b.Add(w)
b.Save(M.PCB); print('routed',len(vias),'vias', [b.GetLayerName(l) for l,_ in segs])
