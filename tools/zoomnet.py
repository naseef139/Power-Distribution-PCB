"""zoom.py board x0 y0 x1 y1 out.png [netsubstr...] : render F/B copper, pads, vias in a window; highlight nets"""
import pcbnew, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
P=sys.argv[1]; x0,y0,x1,y1=map(float,sys.argv[2:6]); out=sys.argv[6]; hl=sys.argv[7:]
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
fig,ax=plt.subplots(figsize=(12,12*(y1-y0)/(x1-x0)))
def poly(o,**k):
    pts=[(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())]
    if len(pts)>2: ax.add_patch(MP(pts,closed=True,**k))
isH=lambda n: any(h in n for h in hl)
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for L,c in ((pcbnew.F_Cu,'#c33'),(pcbnew.B_Cu,'#33c')):
        if not z.IsOnLayer(L): continue
        fp=z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()): poly(fp.Outline(i),fc=('#fd0' if isH(z.GetNetname()) else c),alpha=0.18,ec='none')
for t in b.GetTracks():
    n=t.GetNetname(); col='#fd0' if isH(n) else None
    if t.Type()==pcbnew.PCB_VIA_T:
        p=t.GetPosition(); ax.add_patch(plt.Circle((T(p.x),T(p.y)),T(t.GetWidth())/2,fc=col or '#888',ec='k',lw=.3)); continue
    L=t.GetLayer(); c=col or {pcbnew.F_Cu:'#c33',pcbnew.B_Cu:'#33c',pcbnew.In2_Cu:'#3a3',pcbnew.In3_Cu:'#a3a'}.get(L,'#999')
    ax.plot([T(t.GetStart().x),T(t.GetEnd().x)],[T(t.GetStart().y),T(t.GetEnd().y)],color=c,lw=T(t.GetWidth())*72*12/(x1-x0)/1.0,solid_capstyle='round',alpha=.8 if L in (pcbnew.F_Cu,pcbnew.B_Cu) else .5)
for f in b.GetFootprints():
    p=f.GetPosition()
    if x0-5<T(p.x)<x1+5 and y0-5<T(p.y)<y1+5: ax.text(T(p.x),T(p.y),f.GetReference(),fontsize=7,color='k',ha='center',weight='bold')
    for q in f.Pads():
        o=q.GetEffectivePolygon().Outline(0); poly(o,fc='#fd0' if isH(q.GetNetname()) else '#d84',ec='k',lw=.3,alpha=.9)
ax.set_xlim(x0,x1); ax.set_ylim(y1,y0); ax.set_aspect('equal'); ax.grid(alpha=.2); plt.savefig(out,dpi=110,bbox_inches='tight')
