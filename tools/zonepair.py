"""Merge KiCad-10-flagged touching same-net zone pairs (by UUID prefix)."""
import pcbnew
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P)
PAIRS=[('727151f3','db2bfc4b'),('4f1a9463','c8b48d90'),('4b3a4a7c','e72a8b4e'),('36888fdf','4311addb')]
Z={z.m_Uuid.AsString()[:8]:z for z in b.Zones()}
for a,c in PAIRS:
    za,zc=Z[a],Z[c]; print(a,'area before',za.Outline().Area()/1e12, zc.Outline().Area()/1e12)
    za.Outline().BooleanAdd(zc.Outline(),pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE); print('  after',za.Outline().Area()/1e12,'outlines',za.Outline().OutlineCount())
dead=[Z[c] for _,c in PAIRS]
for z in dead: b.Remove(z)
b.Save(P)
b2=pcbnew.LoadBoard(P); print('remaining', [z.m_Uuid.AsString()[:8] for z in b2.Zones() if z.m_Uuid.AsString()[:8] in [c for _,c in PAIRS]])
