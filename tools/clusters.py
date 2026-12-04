"""clusters.py NET : connectivity clusters of NET (pads, vias, tracks, zone fill islands per copper layer); prints the small ones."""
import pcbnew, sys, shapely
from shapely.geometry import Point, LineString, Polygon
b=pcbnew.LoadBoard('/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); T=pcbnew.ToMM
CU=[l for l in range(pcbnew.PCB_LAYER_ID_COUNT) if pcbnew.IsCopperLayer(l) and b.IsLayerEnabled(l)]
NN=[str(x) for x in b.GetNetsByName().keys()]; n=sys.argv[1]; full=n if n in NN else [x for x in NN if x.endswith(n)][0]
G=[]  # (geom, layerset, label)
for f in b.GetFootprints():
    for q in f.Pads():
        if q.GetNetname()!=full: continue
        ol=q.GetEffectivePolygon().Outline(0); g=Polygon([(ol.CPoint(i).x,ol.CPoint(i).y) for i in range(ol.PointCount())])
        G.append((g,{l for l in CU if q.IsOnLayer(l)},'%s.%s'%(f.GetReference(),q.GetNumber())))
for t in b.GetTracks():
    if t.GetNetname()!=full: continue
    if t.Type()==pcbnew.PCB_VIA_T: G.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2),set(CU),'via %.2f,%.2f'%(T(t.GetPosition().x),T(t.GetPosition().y))))
    else: G.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),{t.GetLayer()},'trk %s %.2f,%.2f-%.2f,%.2f'%(b.GetLayerName(t.GetLayer()),T(t.GetStart().x),T(t.GetStart().y),T(t.GetEnd().x),T(t.GetEnd().y))))
for z in b.Zones():
    if z.GetNetname()!=full or z.GetIsRuleArea(): continue
    for L in CU:
        if not z.IsOnLayer(L): continue
        fp=z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            ol=fp.Outline(i); g=Polygon([(ol.CPoint(j).x,ol.CPoint(j).y) for j in range(ol.PointCount())]).buffer(0)
            c=g.representative_point(); G.append((g,{L},'zone %s %s island@%.2f,%.2f %.1fmm2'%(z.GetZoneName(),b.GetLayerName(L),T(c.x),T(c.y),g.area/1e12)))
tr=shapely.STRtree([g for g,_,_ in G]); par=list(range(len(G)))
def fd(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for i,(g,ls,_) in enumerate(G):
    for j in tr.query(g.buffer(1000)):
        if j>i and ls & G[j][1] and g.buffer(1000).intersects(G[j][0]): par[fd(i)]=fd(j)
cl={}
for i in range(len(G)): cl.setdefault(fd(i),[]).append(i)
cs=sorted(cl.values(),key=len)
print(full[-20:],'clusters',len(cs),'sizes',[len(c) for c in cs][:10],'...')
for c in (cs if len(sys.argv)>2 else cs[:-1]):
    if len(c)<=40: print('  cluster:',[G[i][2] for i in c if not G[i][2].startswith("trk")])
