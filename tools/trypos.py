"""trypos.py REF NET_SUFFIX x y rot ... : for each candidate, move REF (copy), drop its pad tracks, refill, report GND clusters touching NET pins + courtyard clash"""
import pcbnew, sys, shapely, math, subprocess
ref=sys.argv[1]; cands=[tuple(map(float,sys.argv[i:i+3])) for i in range(2,len(sys.argv),3)]
CODE=r'''
import pcbnew,sys,shapely
from shapely.geometry import Point,LineString,Polygon
x,y,rot=map(float,sys.argv[2:5]); ref=sys.argv[1]
b=pcbnew.LoadBoard('/tmp/try_base.kicad_pcb'); mm=pcbnew.FromMM
f=[q for q in b.GetFootprints() if q.GetReference()==ref][0]
old=[(p.GetPosition().x,p.GetPosition().y,p.GetNetname()) for p in f.Pads()]
f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y)))
def cy(fp):
    s=fp.GetCourtyard(pcbnew.F_CrtYd); bb=s.BBox(); return (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())
c=cy(f); clash=[o.GetReference() for o in b.GetFootprints() if o.GetReference()!=ref and (lambda o2: c[0]<o2[2] and c[2]>o2[0] and c[1]<o2[3] and c[3]>o2[1])(cy(o))]
# copper of other nets under new pads
bad=[]
for p in f.Pads():
    pb=p.GetBoundingBox(); pb.Inflate(mm(0.15))
    for t in b.GetTracks():
        if t.GetNetname()!=p.GetNetname() and (t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()==pcbnew.F_Cu) and t.HitTest(pb,False): bad.append(t.GetNetname()[-8:])
import math
for t in list(b.GetTracks()):
    if t.Type()!=pcbnew.PCB_VIA_T and any(t.GetNetname()==n and (math.dist((t.GetStart().x,t.GetStart().y),(px,py))<mm(0.3) or math.dist((t.GetEnd().x,t.GetEnd().y),(px,py))<mm(0.3)) for px,py,n in old): b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); rp="/tmp/try_%s_%s.rpt"%(x,y)
pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MILLIMETRES, True); r=open(rp).read()
import re
gnd=sum(1 for blk in re.split(r"\n(?=\[)",r) if blk.startswith("[unconnected_items]") and "[GND]" in blk)
print("RES",x,y,rot,"clash",clash,"copper",sorted(set(bad)),"gnd_opens",gnd,"opens",r.count("[unconnected_items]"))
'''
for x,y,r in cands:
    o=subprocess.run([sys.executable,'-c',CODE,ref,str(x),str(y),str(r)],capture_output=True,text=True).stdout
    print([l for l in o.splitlines() if l.startswith('RES')] or o[-300:])
