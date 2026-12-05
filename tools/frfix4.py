"""Incremental Freerouting for the v4 board: every existing wire/via fixed, PWR zones kept as planes + keepouts,
other outer-layer pours removed (refilled afterwards); only the open connections get routed."""
import pcbnew, re, sys
sys.path.insert(0, '/home/claude/gen'); import powerplan as PPL
src, dsn = sys.argv[1], sys.argv[2]
OX = OY = 30.0
b = pcbnew.LoadBoard(src)
for z in [z for z in b.Zones() if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) and not z.GetIsRuleArea() and not z.GetZoneName().startswith('PWR ')]: b.Remove(z)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In4_Cu, pcbnew.LT_POWER)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
assert pcbnew.ExportSpecctraDSN(b, dsn)
s = open(dsn).read().replace('(type route)', '(type fix)')
s = re.sub(r'(\(via "[^"]+" [-\d.]+ [-\d.]+ \(net "?[^)"]+"?\))(?!\(type)', r'\1(type fix)', s)
ko = []
for nm, l, (x0, y0, x1, y1), pr in PPL.Z:
    m = 0.6
    ko.append('    (keepout "" (rect %s %d %d %d %d))' % ({'F': 'F.Cu', 'B': 'B.Cu'}[l], round((OX + x0 + m) * 1000), round(-(OY + y1 - m) * 1000), round((OX + x1 - m) * 1000), round(-(OY + y0 + m) * 1000)))
i = s.index('    (boundary'); s = s[:i] + '\n'.join(ko) + '\n' + s[i:]
open(dsn, 'w').write(s); print("fixed tags", s.count('(type fix)'))
