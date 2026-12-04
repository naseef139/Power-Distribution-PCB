"""Hand-route each eFuse SHDN (pin 13) to its R7x5 pull resistor: F stub -> via -> inner path under the IC (below the thermal vias) -> via -> F stub."""
import pcbnew
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); T=pcbnew.ToMM; mm=pcbnew.FromMM
L={'F':pcbnew.F_Cu,'In2':pcbnew.In2_Cu,'In3':pcbnew.In3_Cu,'B':pcbnew.B_Cu}
CLR=0.152; W=0.2; VD=0.45; VDR=0.2
def obstacles(net):
    ob={k:[] for k in L}
    for t in b.GetTracks():
        if t.GetNetname()==net: continue
        if t.Type()==pcbnew.PCB_VIA_T:
            g=Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetWidth())/2)
            for k in L: ob[k].append(g)
        else:
            for k,l in L.items():
                if t.GetLayer()==l: ob[k].append(LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(T(t.GetWidth())/2))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname()==net: continue
            for k,l in L.items():
                if p.IsOnLayer(l):
                    o=p.GetEffectivePolygon().Outline(0); ob[k].append(Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())]))
    for z in []:   # zone fills re-flow around new copper
        if z.GetIsRuleArea() or z.GetNetname()==net: continue
        for k,l in L.items():
            if k=='F' or not z.IsOnLayer(l): continue
            fp=z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                o=fp.Outline(i); ob[k].append(Polygon([(T(o.CPoint(j).x),T(o.CPoint(j).y)) for j in range(o.PointCount())]))
    return {k:unary_union(v) for k,v in ob.items()}
fp={f.GetReference():f for f in b.GetFootprints()}
plan=[]
for cx,base in [(84,700)]:
    u=fp['U%d'%(base+1)]; r=fp['R%d'%(base+5)]
    p13=[p for p in u.Pads() if p.GetNumber()=='13'][0]; net=p13.GetNetname()
    rp=[p for p in r.Pads() if p.GetNetname()==net][0]
    ax,ay=T(p13.GetPosition().x),T(p13.GetPosition().y); rx,ry=T(rp.GetPosition().x),T(rp.GetPosition().y)
    ob=obstacles(net); done=False
    for lay in ('In2','In3','B'):
        for yy in [3.3+0.15*i for i in range(40)]:
          for DY in (0.3,0.5,-0.4,0.8):
            if done: break
            for vx in (4.5,4.9,5.3,5.7,6.1,6.5):
                for lx in (-7.7,-7.3,-8.1,-8.5,-10.3,-10.7):
                    v1=(cx+vx,ay); v2=(rx+ (lx+9.0) ,ry)   # via left of R7x5 pad, same row
                    v2=(cx+lx,ry+DY)
                    path=[v1,(cx+vx,156+yy),(cx+lx,156+yy),v2]
                    g=LineString(path).buffer(W/2)
                    if g.distance(ob[lay])<CLR: continue
                    vs=[Point(v).buffer(VD/2) for v in (v1,v2)]
                    if any(min(vg.distance(ob[k]) for k in L)<CLR for vg in vs): continue
                    s1=LineString([(ax,ay),v1]).buffer(W/2); s2=LineString([(rx,ry),v2]).buffer(W/2)
                    if s1.distance(ob['F'])<CLR or s2.distance(ob['F'])<CLR: continue
                    plan.append((net,lay,(ax,ay),v1,path,v2,(rx,ry))); done=True; break
                if done: break
            if done: break
        if done: break
    print(net, 'OK' if done else 'FAIL', plan[-1][1] if done else '', plan[-1][4] if done else '')
def trk(net,l,a,c,w=W):
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]),mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]),mm(c[1]))); t.SetWidth(mm(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
for net,lay,a,v1,path,v2,rr in plan:
    trk(net,L['F'],a,v1); trk(net,L['F'],rr,v2)
    for s,e in zip(path,path[1:]): trk(net,L[lay],s,e)
    for v in (v1,v2):
        x=pcbnew.PCB_VIA(b); x.SetPosition(pcbnew.VECTOR2I(mm(v[0]),mm(v[1]))); x.SetWidth(mm(VD)); x.SetDrill(mm(VDR)); x.SetNet(b.FindNet(net)); b.Add(x)
b.Save(P)
