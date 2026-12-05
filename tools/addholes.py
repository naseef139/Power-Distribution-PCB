"""Add extra M3 mounting holes (GND-plated, like H1-H5) and clear the edge-stitching vias they land on (their own 8-via ring replaces them)."""
import pcbnew,math,sys
NEW=[('H6',34.5,108),('H7',221.5,85),('H8',221.5,134),('H9',60,181.5),('H10',196,181.5),('H11',76.5,75)]
if sys.argv[1]=='A':
    P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
    rm=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()=='GND' and any(math.dist((T(t.GetPosition().x),T(t.GetPosition().y)),(x,y))<4.2 for _,x,y in NEW)]
    for t in rm: b.Remove(t)
    b.Save(P); print('vias removed',len(rm))
else:
    protos=[pcbnew.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_3.2mm_M3_Pad_Via') for _ in NEW]
    P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
    ex=[f for f in b.GetFootprints() if f.GetReference()=='H1'][0]
    for (r,x,y),f in zip(NEW,protos):
        f.SetFPID(pcbnew.LIB_ID('MountingHole','MountingHole_3.2mm_M3_Pad_Via')); f.SetReference(r); f.SetValue(ex.GetValue())
        f.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y))); b.Add(f); f.Reference().SetVisible(ex.Reference().IsVisible())
        for p in f.Pads(): p.SetNet(b.FindNet('GND'))
    b.Save(P); print('holes added',len(NEW))
