"""Re-place silkscreen reference designators so they avoid pads, other silk, and the board edge.
Greedy: candidate spots around the courtyard (4 sides, 0/90 deg), size 0.8 then 0.6; hide if nothing fits."""
import pcbnew, shapely
from shapely.geometry import Polygon, LineString, box
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM; T=pcbnew.ToMM
eb=b.GetBoardEdgesBoundingBox(); board=box(eb.GetLeft()+mm(0.5),eb.GetTop()+mm(0.5),eb.GetRight()-mm(0.5),eb.GetBottom()-mm(0.5))
def poly(o): return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
obs=[]   # fixed obstacles: pads (F side, +0.15 mm), silk graphics, board texts
for f in b.GetFootprints():
    for q in f.Pads():
        if q.IsOnLayer(pcbnew.F_Cu) or q.HasHole(): obs.append(poly(q.GetEffectivePolygon().Outline(0)).buffer(mm(0.15)))
    for g in f.GraphicalItems():
        if g.GetLayer()==pcbnew.F_SilkS and g.GetClass()!='MTEXT' and not isinstance(g,pcbnew.FP_TEXT):
            bb=g.GetBoundingBox(); 
            try:
                if g.GetShape()==pcbnew.SHAPE_T_SEGMENT: obs.append(LineString([(g.GetStart().x,g.GetStart().y),(g.GetEnd().x,g.GetEnd().y)]).buffer(g.GetWidth()/2+mm(0.1))); continue
            except Exception: pass
            obs.append(box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()).buffer(mm(0.1)))
for d in b.GetDrawings():
    if d.GetLayer()==pcbnew.F_SilkS:
        bb=d.GetBoundingBox(); obs.append(box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()).buffer(mm(0.1)))
# vias are covered with soldermask; silk over a via is fine but JLC clips over open copper only -> ignore vias
tree=shapely.STRtree(obs); placed=[]
def clear(g):
    if not board.contains(g): return False
    if any(obs[j].intersects(g) for j in tree.query(g)): return False
    return not any(p.intersects(g) for p in placed)
def tbox(t):
    bb=t.GetBoundingBox(); return box(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())
moved=shrunk=hidden=kept=0
fps=sorted([f for f in b.GetFootprints() if f.Reference().IsVisible() and f.Reference().GetLayer()==pcbnew.F_SilkS], key=lambda f:(f.GetPosition().y,f.GetPosition().x))
# first pass: keep the ones that are already fine
todo=[]
for f in fps:
    g=tbox(f.Reference())
    if clear(g): placed.append(g); kept+=1
    else: todo.append(f)
for f in todo:
    t=f.Reference(); cy=f.GetCourtyard(pcbnew.F_CrtYd)
    bb=cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False,False)
    cx,cyy=(bb.GetLeft()+bb.GetRight())//2,(bb.GetTop()+bb.GetBottom())//2
    done=False
    for size in (0.8,0.6):
        t.SetTextSize(pcbnew.VECTOR2I(mm(size),mm(size))); t.SetTextThickness(mm(0.12 if size>0.7 else 0.1))
        for ang in (0,90):
            t.SetTextAngleDegrees(ang - f.GetOrientationDegrees())
            hw=tbox(t)
            w=hw.bounds[2]-hw.bounds[0]; h=hw.bounds[3]-hw.bounds[1]; g0=mm(0.15)
            cands=[(cx,bb.GetTop()-h/2-g0),(cx,bb.GetBottom()+h/2+g0),(bb.GetLeft()-w/2-g0,cyy),(bb.GetRight()+w/2+g0,cyy)]
            # slide along each side
            more=[]
            for (x,y) in cands:
                for s in (0,-1,1,-2,2,-3,3):
                    if abs(y-cyy)>1: more.append((x+s*mm(0.6),y))
                    else: more.append((x,y+s*mm(0.6)))
            for k,(x,y) in enumerate(more):
                t.SetPosition(pcbnew.VECTOR2I(int(x),int(y))); g=tbox(t)
                if clear(g): placed.append(g); done=True; break
            if done: break
        if done: break
    if done: (moved if size==0.8 else shrunk).__class__; 
    if done:
        if size==0.8: moved+=1
        else: shrunk+=1
    else:
        t.SetVisible(False); hidden+=1
b.Save(P); print('kept',kept,'moved',moved,'shrunk',shrunk,'hidden',hidden)
