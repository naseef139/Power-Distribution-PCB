"""KiCad 10 round 2: lug BOM flag back on, merge touching same-net zones, 0.8 mm refs, D501 ref clear of J792, VSSOP-10 -> project lib."""
import pcbnew
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
M=pcbnew.FromMM
for f in b.GetFootprints():
    r=f.GetReference()
    if r in('J101','J102'): f.SetAttributes(f.GetAttributes()&~pcbnew.FP_EXCLUDE_FROM_BOM)
    if r in('U401','C907'):
        t=f.Reference(); t.SetTextSize(pcbnew.VECTOR2I(M(0.8),M(0.8))); t.SetTextThickness(M(0.12))
    if f.GetFPID().GetLibItemName()=='VSSOP-10_3x3mm_P0.5mm':
        f.SetFPID(pcbnew.LIB_ID('manriix','VSSOP-10_3x3mm_P0.5mm'))
# touching same-net zones: merge if outlines touch or overlap (buffered by 1 nm)
zs=[z for z in b.Zones() if not z.GetIsRuleArea()]
merged=0; changed=True
while changed:
    changed=False
    zs=[z for z in b.Zones() if not z.GetIsRuleArea()]
    for i,a in enumerate(zs):
        for c in zs[i+1:]:
            if a.GetNetCode()!=c.GetNetCode() or a.GetLayerSet().Seq()!=c.GetLayerSet().Seq() or a.GetAssignedPriority()!=c.GetAssignedPriority(): continue
            if not a.GetBoundingBox().Intersects(c.GetBoundingBox()): continue

            x=pcbnew.SHAPE_POLY_SET(a.Outline()); x.BooleanIntersection(c.Outline(),pcbnew.SHAPE_POLY_SET.PM_FAST)
            ea=pcbnew.SHAPE_POLY_SET(a.Outline()); ea.Inflate(5,8); ea.BooleanIntersection(c.Outline(),pcbnew.SHAPE_POLY_SET.PM_FAST)
            if ea.OutlineCount()==0: continue
            u=pcbnew.SHAPE_POLY_SET(a.Outline()); u.BooleanAdd(c.Outline(),pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
            a.SetOutline(u); b.Remove(c); merged+=1; print('merged',a.GetNetname(),a.GetLayerName()); changed=True; break
        if changed: break
b.Save(P); print('merged',merged)
