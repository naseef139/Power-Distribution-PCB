import pcbnew, shapely
from shapely.geometry import Polygon, LineString, box
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
eb=b.GetBoardEdgesBoundingBox(); inner=box(eb.GetLeft()+mm(0.3),eb.GetTop()+mm(0.3),eb.GetRight()-mm(0.3),eb.GetBottom()-mm(0.3)); board=box(eb.GetLeft()+mm(0.5),eb.GetTop()+mm(0.5),eb.GetRight()-mm(0.5),eb.GetBottom()-mm(0.5))
# 1) footprint silk segments outside / at the edge
rm=0; kill=[]
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if g.GetLayer()!=pcbnew.F_SilkS or isinstance(g,pcbnew.FP_TEXT): continue
        try: seg=g.GetShape()==pcbnew.SHAPE_T_SEGMENT
        except Exception: seg=False
        if not seg: continue
        l=LineString([(g.GetStart().x,g.GetStart().y),(g.GetEnd().x,g.GetEnd().y)]).buffer(g.GetWidth()/2)
        if not inner.contains(l): kill.append((f,g)); rm+=1
for f,g in kill: f.Remove(g)
# 2) board texts
def poly(o): return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
obs=[]
for f in b.GetFootprints():
    for q in f.Pads():
        if q.IsOnLayer(pcbnew.F_Cu) or q.HasHole(): obs.append(poly(q.GetEffectivePolygon().Outline(0)).buffer(mm(0.15)))
    for g in f.GraphicalItems():
        if g.GetLayer()==pcbnew.F_SilkS:
            if isinstance(g,pcbnew.FP_TEXT) and not g.IsVisible(): continue
            bb=g.GetBoundingBox()
            try:
                if not isinstance(g,pcbnew.FP_TEXT) and g.GetShape()==pcbnew.SHAPE_T_SEGMENT: obs.append(LineString([(g.GetStart().x,g.GetStart().y),(g.GetEnd().x,g.GetEnd().y)]).buffer(g.GetWidth()/2+mm(0.1))); continue
            except Exception: pass
            obs.append(box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()).buffer(mm(0.1)))
    r=f.Reference()
    if r.IsVisible() and r.GetLayer()==pcbnew.F_SilkS:
        bb=r.GetBoundingBox(); obs.append(box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()).buffer(mm(0.1)))
texts=[d for d in b.GetDrawings() if d.GetLayer()==pcbnew.F_SilkS and isinstance(d,pcbnew.PCB_TEXT)]
others=[d for d in b.GetDrawings() if d.GetLayer()==pcbnew.F_SilkS and not isinstance(d,pcbnew.PCB_TEXT)]
for d in others:
    bb=d.GetBoundingBox(); obs.append(box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()).buffer(mm(0.1)))
tree=shapely.STRtree(obs); placed=[]
def tb(t): bb=t.GetBoundingBox(); return box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())
def ok(g): return board.contains(g) and not any(obs[j].intersects(g) for j in tree.query(g)) and not any(p.intersects(g) for p in placed)
res=[]
for t in texts:
    p0=t.GetPosition(); s0=t.GetTextSize().x; done=False
    for sc in (1.0,0.8,0.65):
        t.SetTextSize(pcbnew.VECTOR2I(int(s0*sc),int(s0*sc)))
        for r in [i*0.4 for i in range(0,21)]:
            for dx,dy in ((0,0),(0,-1),(0,1),(-1,0),(1,0),(-1,-1),(1,-1),(-1,1),(1,1)) if r else ((0,0),):
                t.SetPosition(pcbnew.VECTOR2I(int(p0.x+dx*mm(r)),int(p0.y+dy*mm(r)))); g=tb(t)
                if ok(g): placed.append(g); done=True; break
            if done: break
        if done: break
    if not done: t.SetPosition(p0); t.SetTextSize(pcbnew.VECTOR2I(s0,s0)); placed.append(tb(t))
    res.append((t.GetText(),'ok' if done else 'left',round(pcbnew.ToMM(t.GetPosition().x-p0.x),1),round(pcbnew.ToMM(t.GetPosition().y-p0.y),1)))
b.Save(P); print('removed edge silk segs',rm); print(res)
