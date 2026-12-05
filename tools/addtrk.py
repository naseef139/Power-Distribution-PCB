"""addtrk.py NET LAYER WIDTH x1 y1 x2 y2 [x3 y3 ...] [via x y]...  ; NET may be a suffix. Adds a polyline; 'V' token: next x y = via (0.5/0.25)."""
import pcbnew, sys
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
a=sys.argv[1:]; net=a[0]; NN=[str(n) for n in b.GetNetsByName().keys()]
full=net if net in NN else [n for n in NN if n.endswith(net)][0]; ni=b.FindNet(full)
lay=b.GetLayerID(a[1]); w=mm(float(a[2])); r=a[3:]; pts=[]; i=0
while i<len(r):
    if r[i] in ('V','v'):
        v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(float(r[i+1])),mm(float(r[i+2])))); v.SetWidth(mm(0.5 if r[i]=='V' else 0.4)); v.SetDrill(mm(0.25 if r[i]=='V' else 0.2)); v.SetNet(ni); b.Add(v); i+=3
    elif r[i]=='L': lay=b.GetLayerID(r[i+1]); i+=2
    else: pts.append((lay,mm(float(r[i])),mm(float(r[i+1])))); i+=2
for (l1,x1,y1),(l2,x2,y2) in zip(pts,pts[1:]):
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(x1,y1)); t.SetEnd(pcbnew.VECTOR2I(x2,y2)); t.SetWidth(w); t.SetLayer(l2); t.SetNet(ni); b.Add(t)
b.Save(P); print('added',len(pts)-1,'segs on',full[-20:])
