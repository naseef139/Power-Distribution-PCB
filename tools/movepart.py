"""Move a small part to the free spot nearest its pins of interest, drop the tracks on its old pads."""
import pcbnew, sys, math
import os; P=os.environ.get('BRD','/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'); b=pcbnew.LoadBoard(P); mm=pcbnew.FromMM
ref, tx, ty = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); R=float(sys.argv[4]) if len(sys.argv)>4 else 3
f=[x for x in b.GetFootprints() if x.GetReference()==ref][0]
def cy(fp):
    s=fp.GetCourtyard(pcbnew.F_CrtYd); bb=s.BBox() if s.OutlineCount() else fp.GetBoundingBox(False,False)
    return (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())
others=[cy(x) for x in b.GetFootprints() if x.GetReference()!=ref]
# copper of other nets (tracks/vias) must not sit under the new pads
trk=[t for t in b.GetTracks()]
old=[(p.GetPosition().x,p.GetPosition().y,p.GetNetname()) for p in f.Pads()]
best=None
for r in [i*0.25 for i in range(int(R/0.25)+1)]:
    n=max(1,int(2*math.pi*r/0.25))
    for k in range(n):
        x=tx+r*math.cos(2*math.pi*k/n); y=ty+r*math.sin(2*math.pi*k/n)
        for rot in (0,90,180,270):
            f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(mm(round(x*20)/20),mm(round(y*20)/20)))
            c=cy(f); g=mm(0.1)
            if any(c[0]<o[2]+g and c[2]>o[0]-g and c[1]<o[3]+g and c[3]>o[1]-g for o in others): continue
            bad=False
            for p in f.Pads():
                pb=p.GetBoundingBox(); pb.Inflate(mm(0.2))
                for t in trk:
                    if t.GetNetname()==p.GetNetname(): continue
                    if t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()==pcbnew.F_Cu:
                        if t.HitTest(pb,False): bad=True; break
                if bad: break
            if bad: continue
            best=(x,y,rot); break
        if best: break
    if best: break
if not best: print("no spot"); sys.exit(1)
x,y,rot=best; f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(mm(round(x*20)/20),mm(round(y*20)/20)))
dead=[t for t in trk if t.Type()!=pcbnew.PCB_VIA_T and any(t.GetNetname()==n and (math.dist((t.GetStart().x,t.GetStart().y),(px,py))<mm(0.3) or math.dist((t.GetEnd().x,t.GetEnd().y),(px,py))<mm(0.3)) for px,py,n in old)]
for t in dead: b.Remove(t)
(b.Save(P) if not os.environ.get("DRY") else None); print("moved",ref,"to",round(x,2),round(y,2),rot,"removed",len(dead),"tracks")
