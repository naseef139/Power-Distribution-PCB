import pcbnew,json
LIB='/usr/share/kicad/footprints/Capacitor_SMD.pretty'
plan=json.load(open('/tmp/capplan.json'))
FPN=lambda c:'C_0402_1005Metric' if c=='C520' else 'C_0603_1608Metric'
protos=[pcbnew.FootprintLoad(LIB,FPN(c)) for c,u,bb in plan]
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM; V=lambda p:pcbnew.VECTOR2I(mm(p[0]),mm(p[1]))
for (c,u,bb),f in zip(plan,protos):
    r,cx,cy,o,flip,p1,p2,vg,vb=bb
    f.SetFPID(pcbnew.LIB_ID('Capacitor_SMD',FPN(c))); f.SetReference(c); f.SetValue('100nF 100V X7R (VIN)')
    f.SetPosition(V((cx,cy))); f.SetOrientationDegrees(o if flip==1 else (o+180)%360); b.Add(f)
    for p in f.Pads(): p.SetNet(b.FindNet('VBUS' if p.GetNumber()=='1' else 'GND'))
    got={p.GetNumber():(pcbnew.ToMM(p.GetPosition().x),pcbnew.ToMM(p.GetPosition().y)) for p in f.Pads()}
    print(c,'pad1',[round(x,2) for x in got['1']],'want',[round(x,2) for x in p1])
    for net,a,v in (('GND',p2,vg),('VBUS',p1,vb)):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(v)); t.SetWidth(mm(0.3 if c=='C520' else 0.4)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t)
        x=pcbnew.PCB_VIA(b); x.SetPosition(V(v)); x.SetWidth(mm(0.6)); x.SetDrill(mm(0.3)); x.SetNet(b.FindNet(net)); b.Add(x)
b.Save(P)
