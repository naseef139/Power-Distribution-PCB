"""bootadd.py A|B : A = remove C907/C957 + copper on their pads; B = add 0402s at the planned spots."""
import pcbnew,sys,math
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; mm=pcbnew.FromMM; T=pcbnew.ToMM
PL={'C907':(104.65,135.35,45,'A1'),'C957':(156.09,134.19,0,'A2')}
if sys.argv[1]=='A':
    b=pcbnew.LoadBoard(P)
    fs=[f for f in b.GetFootprints() if f.GetReference() in PL]
    pads=[(p.GetNetCode(),p) for f in fs for p in f.Pads()]
    dead=[t for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T and any(n==t.GetNetCode() and (p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd())) for n,p in pads)]
    for o in dead+fs: b.Remove(o)
    b.Save(P); print('removed',len(dead),'tracks')
else:
    protos=[pcbnew.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty','C_0402_1005Metric') for _ in PL]
    b=pcbnew.LoadBoard(P)
    for (ref,(x,y,o,tag)),f in zip(PL.items(),protos):
        f.SetFPID(pcbnew.LIB_ID('Capacitor_SMD','C_0402_1005Metric')); f.SetReference(ref); f.SetValue('100nF 50V')
        f.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y))); f.SetOrientationDegrees(-o); b.Add(f)
        for p in f.Pads(): p.SetNet(b.FindNet('/AUX programmable outputs (2 x LM51772)/%s_%s'%(tag,'HB1' if p.GetNumber()=='1' else 'SW1')))
        print(ref,[(p.GetNumber(),round(T(p.GetPosition().x),3),round(T(p.GetPosition().y),3)) for p in f.Pads()])
    b.Save(P)
