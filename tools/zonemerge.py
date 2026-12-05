"""Merge overlapping zones that share net, layers and priority (KiCad 10 'zones_intersect')."""
import pcbnew,collections
from shapely.geometry import Polygon
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
def poly(z):
    o=z.Outline(); ps=[]
    for i in range(o.OutlineCount()):
        c=o.Outline(i); ps.append(Polygon([(c.CPoint(j).x,c.CPoint(j).y) for j in range(c.PointCount())]).buffer(0))
    from shapely.ops import unary_union; return unary_union(ps)
g=collections.defaultdict(list)
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    g[(z.GetNetname(),tuple(z.GetLayerSet().Seq()),z.GetAssignedPriority())].append(z)
dead=[]; merged=0
for k,zs in g.items():
    if len(zs)<2: continue
    P_=[poly(z) for z in zs]; parent=list(range(len(zs)))
    def f(i):
        while parent[i]!=i: i=parent[i]
        return i
    for i in range(len(zs)):
        for j in range(i+1,len(zs)):
            if P_[i].intersects(P_[j]) and P_[i].intersection(P_[j]).area>0: parent[f(j)]=f(i)
    comp=collections.defaultdict(list)
    for i in range(len(zs)): comp[f(i)].append(i)
    for r,ms in comp.items():
        if len(ms)<2: continue
        base=zs[r].Outline()
        for i in ms:
            if i==r: continue
            base.BooleanAdd(zs[i].Outline(),pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE); dead.append(zs[i]); merged+=1
        base.Simplify(pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
for z in dead: b.Remove(z)
b.Save(P); print('zones merged into others:',merged)
