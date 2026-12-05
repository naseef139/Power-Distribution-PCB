import pcbnew,math
from shapely.geometry import Point,LineString,Polygon
from shapely.ops import unary_union
b=pcbnew.LoadBoard('/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'); T=pcbnew.ToMM
g=[];cy=[]
for t in b.GetTracks():
    if t.GetNetname()=='GND': continue
    if t.Type()==pcbnew.PCB_VIA_T: g.append(Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetWidth())/2))
    else: g.append(LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(T(t.GetWidth())/2))
for f in b.GetFootprints():
    s=f.GetCourtyard(pcbnew.F_CrtYd)
    if s.OutlineCount():
        o=s.Outline(0); cy.append(Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())]))
    for p in f.Pads():
        if p.GetNetname()=='GND': continue
        o=p.GetEffectivePolygon().Outline(0); g.append(Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())]))
G=unary_union(g); C=unary_union(cy)
def find(tx,ty,R=10):
    best=None
    for r in [i*0.25 for i in range(int(R/0.25)+1)]:
        for k in range(max(1,int(2*math.pi*r/0.25))):
            x,y=tx+r*math.cos(2*math.pi*k/max(1,int(2*math.pi*r/0.25))),ty+r*math.sin(2*math.pi*k/max(1,int(2*math.pi*r/0.25)))
            if not (34.4<=x<=221.6 and 34.4<=y<=181.6): continue
            if Point(x,y).buffer(3.5).intersects(C): continue
            if Point(x,y).buffer(3.2).distance(G)<0.3: continue
            return (round(x*2)/2,round(y*2)/2,r)
    return None
import sys
for name,tx,ty in [('left-mid',34.5,108),('right-mid',221.5,134),('top-mid',128,34.5),('top-mid2',115,40),('bot-left',60,181.5),('bot-right',196,181.5),('mid-left',80,96),('mid-right',180,110),('mid-top',75,75),('mid-bot',80,150),('c-right',175,150)]:
    print(name,(tx,ty),find(tx,ty))
