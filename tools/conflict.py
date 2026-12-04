"""conflict.py BOARD regex [CLR] : delete tracks/vias of matching nets that violate clearance against other-net copper (pads, tracks, vias); repeat-safe."""
import pcbnew,sys,re
from shapely.geometry import LineString,Point,Polygon
from shapely.strtree import STRtree
P,rx=sys.argv[1],re.compile(sys.argv[2]); CLR=float(sys.argv[3]) if len(sys.argv)>3 else 0.15
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
CU=[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.In4_Cu,pcbnew.B_Cu]
geo={l:[] for l in CU}; meta={l:[] for l in CU}
def tgeom(t):
    if t.Type()==pcbnew.PCB_VIA_T: return Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetWidth())/2,12)
    return LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(T(t.GetWidth())/2,8)
tr=list(b.GetTracks())
for k,t in enumerate(tr):
    g=tgeom(t)
    for l in CU:
        if (t.Type()==pcbnew.PCB_VIA_T) or t.GetLayer()==l: geo[l].append(g); meta[l].append(('t',k,t.GetNetCode()))
for f in b.GetFootprints():
    for p in f.Pads():
        for l in CU:
            if not p.IsOnLayer(l): continue
            try:
                ol=p.GetEffectivePolygon().Outline(0); g=Polygon([(T(ol.CPoint(i).x),T(ol.CPoint(i).y)) for i in range(ol.PointCount())])
            except Exception: continue
            if p.GetDrillSize().x>0 and l not in (pcbnew.F_Cu,pcbnew.B_Cu) and p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH: pass
            geo[l].append(g); meta[l].append(('p',f.GetReference()+'.'+p.GetNumber(),p.GetNetCode()))
trees={l:STRtree(geo[l]) for l in CU}
bad=set()
for k,t in enumerate(tr):
    if not rx.search(t.GetNetname()): continue
    g=tgeom(t); ls=CU if t.Type()==pcbnew.PCB_VIA_T else [t.GetLayer()]
    for l in ls:
        for i in trees[l].query(g.buffer(CLR-0.001)):
            m=meta[l][i]
            if m[2]==t.GetNetCode() or (m[0]=='t' and m[1]==k): continue
            if g.distance(geo[l][i])<CLR-0.001: bad.add(k); break
        if k in bad: break
rm=[tr[k] for k in bad]
import collections; print('conflicting',len(rm),collections.Counter(t.GetNetname() for t in rm))
for t in rm: b.Remove(t)
b.Save(P)
