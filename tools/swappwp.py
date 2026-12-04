"""swappwp.py A|B board : A strips copper on old TPS16630 RGE pads + removes them (writes /tmp/pwp.json); B adds HTSSOP-20 PWP0020T."""
import pcbnew,sys,json
st,P=sys.argv[1],sys.argv[2]
LIB='/usr/share/kicad/footprints/Package_SO.pretty'
FPN='HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias'
NEWMAP={'1':'IN','2':'IN','3':'IN','4':'IN','5':'IN','6':'IN','7':'UV','8':'OV','9':'GND','10':'DVDT','11':'ILIM',
        '12':'GND','13':'SW','15':'FLT','18':'OUT','19':'OUT','20':'OUT','21':'GND'}
OLDROLE={'1':'IN','6':'UV','7':'OV','9':'DVDT','10':'ILIM','12':'SW','14':'FLT','17':'OUT','8':'GND'}
if st=='A':
    b=pcbnew.LoadBoard(P); kill=set(); info=[]; dead=[]
    for fp in b.GetFootprints():
        if not fp.GetValue().startswith('TPS1663'): continue
        roles={OLDROLE[p.GetNumber()]:p.GetNetname() for p in fp.Pads() if p.GetNumber() in OLDROLE}
        for t in b.GetTracks():
            pts=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
            for pad in fp.Pads():
                if pad.GetNetCode() and pad.GetNetCode()==t.GetNetCode() and any(pad.HitTest(pcbnew.VECTOR2I(p.x,p.y)) for p in pts):
                    kill.add(t.m_Uuid.AsString())
        p=fp.GetPosition(); info.append(dict(ref=fp.GetReference(),x=p.x,y=p.y,roles=roles)); dead.append(fp.m_Uuid.AsString())
    rm=[t for t in b.GetTracks() if t.m_Uuid.AsString() in kill]+[f for f in b.GetFootprints() if f.m_Uuid.AsString() in dead]
    for o in rm: b.Remove(o)
    json.dump(info,open('/tmp/pwp.json','w')); b.Save(P); print('removed',len(kill),'items,',len(dead),'fps')
else:
    fps=[pcbnew.FootprintLoad(LIB,FPN)]
    b=pcbnew.LoadBoard(P)
    for d in json.load(open('/tmp/pwp.json')):
        n=pcbnew.FootprintLoad(LIB,FPN); n.SetFPID(pcbnew.LIB_ID('Package_SO',FPN))
        n.SetReference(d['ref']); n.SetValue('TPS16630PWPR'); n.SetPosition(pcbnew.VECTOR2I(d['x'],d['y']))
        for pad in n.Pads():
            r=NEWMAP.get(pad.GetNumber())
            if r: pad.SetNet(b.FindNet(d['roles'][r]))
        b.Add(n); print(d['ref'],'placed')
    b.Save(P)
