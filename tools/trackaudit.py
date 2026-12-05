"""trackaudit.py [board] : geometry quality of all tracks."""
import pcbnew, sys, math, collections, json
P=sys.argv[1] if len(sys.argv)>1 else '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
def ang(t):
    dx=t.GetEnd().x-t.GetStart().x; dy=t.GetEnd().y-t.GetStart().y
    return math.degrees(math.atan2(dy,dx))%180
off=[t for t in segs if t.GetLength()>0 and min(abs(ang(t)-a) for a in (0,45,90,135,180))>1.0]
tiny=[t for t in segs if 0<T(t.GetLength())<0.25]
zero=[t for t in segs if t.GetLength()==0]
# endpoint graph per (net,layer)
ends=collections.defaultdict(list)
for t in segs:
    for p in (t.GetStart(),t.GetEnd()): ends[(t.GetNetCode(),t.GetLayer(),p.x//1000,p.y//1000)].append(t)
acute=0; jog=0
for k,v in ends.items():
    if len(v)==2:
        a,c=v
        def vec(t,k):
            s,e=t.GetStart(),t.GetEnd()
            if (s.x//1000,s.y//1000)==(k[2],k[3]): return (e.x-s.x,e.y-s.y)
            return (s.x-e.x,s.y-e.y)
        u,w=vec(a,k),vec(c,k); nu=math.hypot(*u); nw=math.hypot(*w)
        if nu and nw:
            cos=(u[0]*w[0]+u[1]*w[1])/nu/nw; th=math.degrees(math.acos(max(-1,min(1,cos))))
            if th<135-1 and th>1: acute+=1   # interior angle sharper than 135 deg = worse than a 45 bend
nets=collections.Counter()
for t in off+tiny: nets[t.GetNetname().split('/')[-1]]+=1
print(json.dumps({'segments':len(segs),'off_angle':len(off),'tiny<0.25mm':len(tiny),'zero_len':len(zero),'sharp_bends(<135deg interior)':acute}))
print('worst nets:',nets.most_common(25))
