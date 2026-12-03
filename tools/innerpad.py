"""Connect a pad to a nearby same-net inner-layer track end with one via (exact clearance check on all layers)."""
import pcbnew, math, sys
from shapely.geometry import Point, LineString, Polygon
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
ref,num,ex,ey,lname=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
IL={'In2.Cu':pcbnew.In2_Cu,'In3.Cu':pcbnew.In3_Cu,'B.Cu':pcbnew.B_Cu}[lname]
end=(mm(ex),mm(ey)); pad=[p for f in b.GetFootprints() if f.GetReference()==ref for p in f.Pads() if p.GetNumber()==num][0]
net=pad.GetNet(); pc=pad.GetPosition(); NN=net.GetNetname()
obs=[]
for t in b.GetTracks():
    if t.GetNetname()==NN: continue
    if t.Type()==pcbnew.PCB_VIA_T: obs.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2),'all'))
    else: obs.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetLayer()))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname()==NN: continue
        o=p.GetEffectivePolygon().Outline(0); g=Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
        obs.append((g,'all' if p.GetDrillSize().x>0 else (pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)))
        if p.GetDrillSize().x>0: obs.append((Point(p.GetPosition().x,p.GetPosition().y).buffer(p.GetDrillSize().x/2+mm(0.12)),'all'))
best=None; R=1.8
for i in range(-18,19):
    for j in range(-18,19):
        v=(pc.x+mm(i*0.1), pc.y+mm(j*0.1)); vg=Point(v).buffer(mm(0.25))
        if any(g.distance(vg)<mm(0.16) for g,l in obs): continue
        tF=LineString([(pc.x,pc.y),v]).buffer(mm(0.075)); tI=LineString([end,v]).buffer(mm(0.075))
        if any(g.distance(tF)<mm(0.155) for g,l in obs if l in ('all',pcbnew.F_Cu)): continue
        if any(g.distance(tI)<mm(0.155) for g,l in obs if l in ('all',IL)): continue
        d=math.dist(v,(pc.x,pc.y))+math.dist(v,end)
        if best is None or d<best[0]: best=(d,v)
print(ref,num,'best',best and (round(best[1][0]/1e6,2),round(best[1][1]/1e6,2)))
if best:
    v=best[1]
    via=pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(*map(int,v))); via.SetWidth(mm(0.5)); via.SetDrill(mm(0.25)); via.SetNet(net); b.Add(via)
    for (a,c,l) in ((end,v,IL),(v,(pc.x,pc.y),pcbnew.F_Cu)):
        if a==c: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*map(int,a))); t.SetEnd(pcbnew.VECTOR2I(*map(int,c))); t.SetWidth(mm(0.15)); t.SetLayer(l); t.SetNet(net); b.Add(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P)
