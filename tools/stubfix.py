"""Plane-net pads cut off from their pour: add an outward stub so the pour reaches them (exact clearance check)."""
import pcbnew, sys, math, re
from shapely.geometry import LineString, Polygon, Point
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
def poly(q):
    o=q.GetEffectivePolygon().Outline(0); return Polygon([(o.CPoint(i).x,o.CPoint(i).y) for i in range(o.PointCount())])
obs=[]
for f in b.GetFootprints():
    for q in f.Pads():
        if q.IsOnLayer(pcbnew.F_Cu): obs.append((poly(q),q.GetNetname()))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: obs.append((Point(t.GetPosition().x,t.GetPosition().y).buffer(t.GetWidth()/2),t.GetNetname()))
    elif t.GetLayer()==pcbnew.F_Cu: obs.append((LineString([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]).buffer(t.GetWidth()/2),t.GetNetname()))
fps={f.GetReference():f for f in b.GetFootprints()}
r=open('/tmp/drc.rpt').read(); n=0
for it in re.split(r"\n(?=\[)", r):
    if not it.startswith("[unconnected_items]") or "Zone [" not in it: continue
    m=re.search(r"Pad (\S+) \[(GND|VBUS)\] of (\w+)",it)
    if not m: continue
    q=[p for p in fps[m.group(3)].Pads() if p.GetNumber()==m.group(1)][0]; net=m.group(2)
    c=q.GetPosition(); fc=fps[m.group(3)].GetPosition()
    sx,sy=q.GetSize().x,q.GetSize().y
    # outward direction along pad long axis, away from footprint centre
    if sx>=sy: d=(1 if c.x>fc.x else -1,0)
    else: d=(0,1 if c.y>fc.y else -1)
    for L in (0.6,0.8,1.0,1.3):
        e=(c.x+d[0]*mm(L)+d[0]*max(sx,sy)/2, c.y+d[1]*mm(L)+d[1]*max(sx,sy)/2)
        g=LineString([(c.x,c.y),e]).buffer(mm(0.125))
        if all(gg.distance(g)>=mm(0.16) for gg,nn in obs if nn!=net):
            t=pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(pcbnew.VECTOR2I(int(e[0]),int(e[1]))); t.SetWidth(mm(0.25)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t); n+=1
            print("stub", m.group(3), m.group(1), L); break
        if True:
            bad=[nn[-25:] for gg,nn in obs if nn!=net and gg.distance(g)<mm(0.16)]; print("blocked", m.group(3), m.group(1), L, bad[:4])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print("stubs", n)
