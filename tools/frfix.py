"""Export the current board to Freerouting with every existing wire/via fixed (only open connections get routed)."""
import pcbnew, re, sys
src, dsn = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
for z in [z for z in b.Zones() if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) and not z.GetIsRuleArea()]: b.Remove(z)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In4_Cu, pcbnew.LT_POWER)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
assert pcbnew.ExportSpecctraDSN(b, dsn)
s = open(dsn).read().replace('(type route)', '(type fix)')
s = re.sub(r'(\(via "[^"]+" [-\d.]+ [-\d.]+ \(net "?[^)"]+"?\))(?!\(type)', r'\1(type fix)', s)
open(dsn, 'w').write(s); print("fixed tags", s.count('(type fix)'))
