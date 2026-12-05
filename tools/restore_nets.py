"""restore_nets.py SRC DST regex : replace DST copper of matching nets by SRC copper (tracks+vias)."""
import pcbnew,sys,re
src,dst,rx=sys.argv[1],sys.argv[2],re.compile(sys.argv[3])
S=pcbnew.LoadBoard(src)
items=[]
for t in S.GetTracks():
    if not rx.search(t.GetNetname()): continue
    if t.Type()==pcbnew.PCB_VIA_T: items.append(('v',t.GetNetname(),t.GetPosition().x,t.GetPosition().y,t.GetWidth(),t.GetDrill()))
    else: items.append(('t',t.GetNetname(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(),t.GetLayer()))
D=pcbnew.LoadBoard(dst)
dead=[t for t in D.GetTracks() if rx.search(t.GetNetname())]
for t in dead: D.Remove(t)
for it in items:
    n=D.FindNet(it[1])
    if it[0]=='v':
        v=pcbnew.PCB_VIA(D); v.SetPosition(pcbnew.VECTOR2I(it[2],it[3])); v.SetWidth(it[4]); v.SetDrill(it[5]); v.SetNet(n); D.Add(v)
    else:
        t=pcbnew.PCB_TRACK(D); t.SetStart(pcbnew.VECTOR2I(it[2],it[3])); t.SetEnd(pcbnew.VECTOR2I(it[4],it[5])); t.SetWidth(it[6]); t.SetLayer(it[7]); t.SetNet(n); D.Add(t)
D.Save(dst); print('removed',len(dead),'restored',len(items))
