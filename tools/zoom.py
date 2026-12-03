import pcbnew, sys, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Circle
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
ref, pad = sys.argv[1], sys.argv[2]; R=float(sys.argv[3]) if len(sys.argv)>3 else 4
f=[x for x in b.GetFootprints() if x.GetReference()==ref][0]; p=[q for q in f.Pads() if q.GetNumber()==pad][0]
cx,cy=p.GetPosition().x/1e6,p.GetPosition().y/1e6; net=p.GetNetname()
fig,ax=plt.subplots(1,2,figsize=(16,8))
for k,L in enumerate([pcbnew.F_Cu,pcbnew.B_Cu]):
    a=ax[k]; a.set_xlim(cx-R,cx+R); a.set_ylim(cy+R,cy-R); a.set_aspect('equal'); a.set_title(['F.Cu','B.Cu'][k])
    for t in b.GetTracks():
        s,e=t.GetStart(),t.GetEnd()
        if abs(s.x/1e6-cx)>R+2 and abs(e.x/1e6-cx)>R+2: continue
        col='red' if t.GetNetname()==net else 'gray'
        if t.Type()==pcbnew.PCB_VIA_T: a.add_patch(Circle((s.x/1e6,s.y/1e6),t.GetWidth()/2e6,color=col,alpha=.6))
        elif t.GetLayer()==L: a.plot([s.x/1e6,e.x/1e6],[s.y/1e6,e.y/1e6],color=col,lw=t.GetWidth()/1e6*72*8/(2*R)*3.0,solid_capstyle='round',alpha=.7)
    for ff in b.GetFootprints():
        for q in ff.Pads():
            if not q.IsOnLayer(L): continue
            c=q.GetPosition()
            if abs(c.x/1e6-cx)>R+1 or abs(c.y/1e6-cy)>R+1: continue
            sh=q.GetEffectivePolygon(); o=sh.Outline(0)
            pts=[(o.CPoint(i).x/1e6,o.CPoint(i).y/1e6) for i in range(o.PointCount())]
            a.add_patch(MP(pts,color='red' if q.GetNetname()==net else 'goldenrod',alpha=.5))
plt.savefig('/tmp/zoom.png',dpi=70,bbox_inches='tight'); print(net)
