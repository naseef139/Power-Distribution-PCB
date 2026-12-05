"""capplace.py : place E-06 VIN caps next to each controller VIN pin, VBUS pad tied to the pin, GND pad to a via. Searches clear spots."""
import pcbnew,math,json
from shapely.geometry import Point,Polygon,LineString,box
from shapely.ops import unary_union
from shapely import affinity
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
LIB='/usr/share/kicad/footprints/Capacitor_SMD.pretty'
proto=pcbnew.FootprintLoad(LIB,'C_0603_1608Metric')
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM; mm=pcbnew.FromMM; pcbnew.ZONE_FILLER(b).Fill(b.Zones())
JOBS=[('C220','U201','3'),('C320','U301','3'),('C420','U401','20'),('C920','U901','40'),('C970','U951','40')]
fps={f.GetReference():f for f in b.GetFootprints()}
def poly(p):
    o=p.GetEffectivePolygon().Outline(0); return Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())])
def obst(net, layer):
    g=[]
    for t in b.GetTracks():
        if t.GetNetname()==net: continue
        if t.Type()==pcbnew.PCB_VIA_T: g.append(Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetWidth())/2))
        elif t.GetLayer()==layer: g.append(LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(T(t.GetWidth())/2))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname()!=net and p.IsOnLayer(layer): g.append(poly(p))
    for z in b.Zones():   # other-net pours (switch nodes etc.) on this layer
        if z.GetIsRuleArea() or z.GetNetname() in (net,'GND','VBUS') or not z.IsOnLayer(layer): continue
        fp=z.GetFilledPolysList(layer)
        for i in range(fp.OutlineCount()):
            o=fp.Outline(i); g.append(Polygon([(T(o.CPoint(j).x),T(o.CPoint(j).y)) for j in range(o.PointCount())]))
    return unary_union(g)
def courts():
    g=[]
    for f in b.GetFootprints():
        s=f.GetCourtyard(pcbnew.F_Cu if False else pcbnew.F_CrtYd)
        if s.OutlineCount():
            o=s.Outline(0); g.append(Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())]))
    return unary_union(g)
CY=courts()
obV=obst('VBUS',pcbnew.F_Cu); obG=obst('GND',pcbnew.F_Cu)
ALLVIA=unary_union([Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetWidth())/2) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]+[Point(T(p.GetPosition().x),T(p.GetPosition().y)).buffer(T(p.GetDrillSize().x)/2+0.1) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x>0])
allV=obst('VBUS',pcbnew.In2_Cu).union(obst('VBUS',pcbnew.In3_Cu)).union(obst('VBUS',pcbnew.B_Cu)).union(obV)
allv=obst('GND',pcbnew.In2_Cu).union(obst('GND',pcbnew.In3_Cu)).union(obst('GND',pcbnew.B_Cu)).union(obG)
placed=[]
for cref,uref,pin in JOBS:
    pad=[p for p in fps[uref].Pads() if p.GetNumber()==pin][0]; px,py=T(pad.GetPosition().x),T(pad.GetPosition().y)
    best=None
    for r in [1.6+0.25*i for i in range(48)]:
        for k in range(48):
            a=2*math.pi*k/48; cx,cy=px+r*math.cos(a),py+r*math.sin(a)
            for o in (0,90):
                d=(0.825,0) if o==0 else (0,-0.825)   # pad1 offset for rot 0 / rot 90 (pad1 below for 90? computed below)
                for flip in (1,-1):
                    p1=(cx-flip*d[0], cy-flip*d[1]) if True else None
                    p2=(cx+flip*d[0], cy+flip*d[1])
                    w,h=(0.8,0.95) if o==0 else (0.95,0.8)
                    pd1=box(p1[0]-w/2,p1[1]-h/2,p1[0]+w/2,p1[1]+h/2); pd2=box(p2[0]-w/2,p2[1]-h/2,p2[0]+w/2,p2[1]+h/2)
                    cw,ch=(3.0,1.5) if o==0 else (1.5,3.0)
                    cy_=box(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
                    if cy_.intersects(CY): continue
                    if pd1.distance(obV)<0.2 or pd2.distance(obG)<0.2: continue
                    tr=LineString([p1,(px,py)]).buffer(0.2)
                    direct = tr.distance(obV)>=0.16
                    vb=None
                    if not direct:
                        for vr in (0.9,1.1,1.3):
                            for vk in range(16):
                                va=2*math.pi*vk/16; vx,vy=p1[0]+vr*math.cos(va),p1[1]+vr*math.sin(va)
                                vg=Point(vx,vy).buffer(0.3)
                                if vg.distance(allV)<0.2 or vg.distance(ALLVIA)<0.25 or vg.distance(pd2)<0.3: continue
                                vb=(vx,vy); break
                            if vb: break
                        if not vb: continue
                    tr=tr if direct else LineString([p1,vb]).buffer(0.2)
                    # GND via near pad2, away from pad1
                    vpos=None
                    for vr in (0.9,1.1,1.3):
                        for vk in range(16):
                            va=2*math.pi*vk/16; vx,vy=p2[0]+vr*math.cos(va),p2[1]+vr*math.sin(va)
                            vg=Point(vx,vy).buffer(0.3)
                            if vg.distance(allv)<0.2 or vg.distance(ALLVIA)<0.25 or vg.distance(pd1)<0.3 or vg.distance(tr)<0.2: continue
                            vpos=(vx,vy); break
                        if vpos: break
                    if not vpos: continue
                    best=(r,cx,cy,o,flip,p1,p2,vpos,'direct' if direct else list(vb)); break
                if best: break
            if best: break
        if best: break
    print(cref,uref,pin,'->',None if not best else [round(x,2) if isinstance(x,float) else x for x in best[:5]])
    if best: placed.append((cref,uref,best)); CY=CY.union(box(best[1]-1.5,best[2]-1.5,best[1]+1.5,best[2]+1.5))
json.dump([(c,u,list(bb[:5])+[list(bb[5]),list(bb[6]),list(bb[7]),bb[8]]) for c,u,bb in placed],open('/tmp/capplan.json','w'))
