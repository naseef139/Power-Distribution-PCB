"""Pull Kelvin sense-track endpoints 0.15 mm away from the neighbouring current pad (KiCad 10 clearance flag)."""
import pcbnew,math
from shapely.geometry import LineString,Polygon
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); T=pcbnew.ToMM; mm=pcbnew.FromMM
def poly(p):
    o=p.GetEffectivePolygon().Outline(0); return Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())])
tr=[t for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T]
moved=0; worst=[]
for f in b.GetFootprints():
    if 'R_2512_Kelvin' not in f.GetFPID().GetLibItemName().wx_str(): continue
    pads={p.GetNumber():p for p in f.Pads()}
    a=math.radians(-f.GetOrientationDegrees()); u=(math.cos(a),math.sin(a))
    for s,c in (('2','1'),('3','4')):
        sp,cp=pads[s],pads[c]; sx,sy=T(sp.GetPosition().x),T(sp.GetPosition().y); cx,cy=T(cp.GetPosition().x),T(cp.GetPosition().y)
        sg=1 if (sx-cx)*u[0]+(sy-cy)*u[1]>0 else -1
        nx,ny=sx+sg*0.15*u[0],sy+sg*0.15*u[1]
        for t in tr:
            if t.GetNetCode()!=sp.GetNetCode(): continue
            for get,set_ in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                q=get()
                if abs(T(q.x)-sx)<0.01 and abs(T(q.y)-sy)<0.01:
                    set_(pcbnew.VECTOR2I(mm(nx),mm(ny))); moved+=1
        cpoly=poly(cp)
        for t in tr:
            if t.GetNetCode()!=sp.GetNetCode(): continue
            g=LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(T(t.GetWidth())/2)
            d=g.distance(cpoly)
            if d<0.3: worst.append((f.GetReference(),s,round(d,3)))
b.Save(P); print('endpoints moved',moved); print('closest sense-track to current pad:',sorted(worst,key=lambda w:w[2])[:6])
