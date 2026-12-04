"""efplace.py 1|2 : standard local layout around each HTSSOP-20 eFuse. 1 = drop copper on the 5 passives' pads; 2 = place + draw."""
import pcbnew,sys
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM; V=lambda x,y:pcbnew.VECTOR2I(mm(x),mm(y))
fp={f.GetReference():f for f in b.GetFootprints()}
CL=[(84,700),(124,710),(164,720),(104,730),(144,740)]
# ref-suffix: (dx, dy, orientation)   0603: pad1 at -0.775 local x
LAY={1:(-6.0,-0.9,270),2:(-6.0,2.2,270),3:(-6.0,5.3,270),4:(2.6,5.2,180)}
CLAY=(-2.6,5.2,0)
if sys.argv[1]=='1':
    dead=set()
    for cx,base in CL:
        for r in ['R%d'%(base+k) for k in (1,2,3,4)]+['C%d'%(base+1)]:
            for p in fp[r].Pads():
                for t in b.GetTracks():
                    pts=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
                    if t.GetNetCode()==p.GetNetCode() and any(p.HitTest(q) for q in pts): dead.add(t.m_Uuid.AsString())
    rm=[t for t in b.GetTracks() if t.m_Uuid.AsString() in dead]
    for t in rm: b.Remove(t)
    b.Save(P); print('dropped',len(rm))
else:
    def trk(net,w,pts,cx,L=pcbnew.F_Cu):
        n=b.FindNet(net)
        for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
            t=pcbnew.PCB_TRACK(b); t.SetStart(V(cx+x0,156+y0)); t.SetEnd(V(cx+x1,156+y1)); t.SetWidth(mm(w)); t.SetLayer(L); t.SetNet(n); b.Add(t)
    for cx,base in CL:
        for k,(dx,dy,o) in LAY.items():
            f=fp['R%d'%(base+k)]; f.SetOrientationDegrees(o); f.SetPosition(V(cx+dx,156+dy))
        f=fp['C%d'%(base+1)]; f.SetOrientationDegrees(CLAY[2]); f.SetPosition(V(cx+CLAY[0],156+CLAY[1]))
        u=fp['U%d'%(base+1)]; pn={p.GetNumber():p.GetNetname() for p in u.Pads()}
        trk(pn['7'],0.25,[(-2.86,0.975),(-6.0,0.975)],cx); trk(pn['7'],0.25,[(-6.0,-0.075),(-6.0,1.375)],cx)
        trk(pn['8'],0.25,[(-2.86,1.625),(-4.6,1.625),(-4.6,3.6),(-6.0,3.6)],cx); trk(pn['8'],0.25,[(-6.0,3.025),(-6.0,4.475)],cx)
        trk(pn['10'],0.25,[(-3.375,2.925),(-3.375,5.2)],cx)
        trk(pn['11'],0.25,[(3.375,2.925),(3.375,5.2)],cx)
        trk(pn['1'],0.3,[(-6.0,-1.725),(-5.25,-0.975),(-2.86,-0.975)],cx)
        trk('GND',0.4,[(-1.825,5.2),(1.825,5.2)],cx); trk('GND',0.4,[(0,5.2),(0,3.0)],cx)
        trk('GND',0.25,[(-2.86,2.275),(-1.5,2.275)],cx); trk('GND',0.25,[(2.86,2.275),(1.5,2.275)],cx)
        trk('GND',0.3,[(-6.0,6.125),(-6.0,6.5),(-1.825,6.5),(-1.825,5.2)],cx)
        trk(pn['13'],0.2,[(2.86,1.625),(4.9,1.625)],cx); trk(pn['15'],0.2,[(2.86,0.325),(4.9,0.325)],cx)
        for y,net in ((1.625,pn['13']),(0.325,pn['15'])):
            v=pcbnew.PCB_VIA(b); v.SetPosition(V(cx+4.9,156+y)); v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNet(b.FindNet(net)); b.Add(v)
    b.Save(P)
    # verify pad positions vs intended nets
    for cx,base in CL:
        for r in ['R%d'%(base+k) for k in (1,2,3,4)]+['C%d'%(base+1)]:
            print(r,[(p.GetNetname().split('/')[-1],round(pcbnew.ToMM(p.GetPosition().x)-cx,3),round(pcbnew.ToMM(p.GetPosition().y)-156,3)) for p in fp[r].Pads()])
        break
