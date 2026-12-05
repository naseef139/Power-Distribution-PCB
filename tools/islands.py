"""islands.py NETSUFFIX : for every zone of the net, each filled island + the same-net items touching it"""
import pcbnew, sys
from shapely.geometry import Polygon, Point, LineString
import os; P=os.environ.get('BRD','/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'); b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
suf=sys.argv[1]
items=[]
for f in b.GetFootprints():
    for q in f.Pads():
        if q.GetNetname().endswith(suf):
            o=q.GetEffectivePolygon().Outline(0); items.append((f.GetReference()+'.'+q.GetNumber(),Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())]),q.GetLayerSet()))
for t in b.GetTracks():
    if not t.GetNetname().endswith(suf): continue
    if t.Type()==pcbnew.PCB_VIA_T: items.append(('via@%.1f,%.1f'%(T(t.GetPosition().x),T(t.GetPosition().y)),Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2),None))
    else: items.append(('trk %s %.1f,%.1f-%.1f,%.1f'%(b.GetLayerName(t.GetLayer()),T(t.GetStart().x),T(t.GetStart().y),T(t.GetEnd().x),T(t.GetEnd().y)),LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetLayer()))
for z in b.Zones():
    if z.GetIsRuleArea() or not z.GetNetname().endswith(suf): continue
    for L in (pcbnew.F_Cu,pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        fp=z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            o=fp.Outline(i); g=Polygon([(o.CPoint(k).x,o.CPoint(k).y) for k in range(o.PointCount())]).buffer(0)
            c=g.centroid; hits=[n for n,gg,l in items if gg.intersects(g) and (l is None or (isinstance(l,int) and l==L) or (not isinstance(l,int) and l.Contains(L)))]
            print(repr(z.GetZoneName()),b.GetLayerName(L),'island %d area %.2fmm2 @%.1f,%.1f'%(i,g.area/1e12,T(c.x),T(c.y)),hits)
