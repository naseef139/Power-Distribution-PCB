"""Add a via to each filled piece of the outer-layer GND/VBUS pours that has no via down to its inner plane."""
import pcbnew, sys
from shapely.geometry import Polygon, Point
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
vias={}
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: vias.setdefault(t.GetNetname(),[]).append((t.GetPosition().x,t.GetPosition().y))
holes=[(t.GetPosition().x,t.GetPosition().y) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x>0: holes.append((p.GetPosition().x,p.GetPosition().y))
INN=[]
from shapely.geometry import LineString
for t in b.GetTracks():
    if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer() in (pcbnew.In2_Cu,pcbnew.In3_Cu): INN.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetNetname()))
added=0
for z in list(b.Zones()):
    net=z.GetNetname()
    if net not in ("GND","VBUS"): continue
    for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
        if not z.IsOnLayer(layer) or not z.HasFilledPolysForLayer(layer): continue
        fp=z.GetFilledPolysList(layer)
        for i in range(fp.OutlineCount()):
            o=fp.Outline(i); poly=Polygon([(o.CPoint(k).x,o.CPoint(k).y) for k in range(o.PointCount())])
            if poly.area < mm(1)*mm(1): continue
            if any(poly.contains(Point(v)) for v in vias.get(net,[])): continue
            inner=poly.buffer(-mm(0.45))
            if inner.is_empty: continue
            # candidate points on a grid inside
            x0,y0,x1,y1=inner.bounds; best=None; step=mm(0.25)
            y=y0
            while y<=y1 and best is None:
                x=x0
                while x<=x1:
                    pt=Point(x,y)
                    if inner.contains(pt) and all(pt.distance(Point(h))>mm(0.75) for h in holes) and all(gg.distance(pt)>mm(0.45) for gg,nn in INN if nn!=net): best=(int(x),int(y)); break
                    x+=step
                y+=step
            if best is None: print("no spot", net, layer, poly.bounds); continue
            v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(*best)); v.SetWidth(mm(0.5)); v.SetDrill(mm(0.25)); v.SetNet(b.FindNet(net)); b.Add(v)
            holes.append(best); vias.setdefault(net,[]).append(best); added+=1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print("stitch vias added", added)
