"""List (and with --rm remove) foreign tracks/vias that cut into the pre-drawn PWR copper rectangles."""
import pcbnew, sys
sys.path.insert(0, '/home/claude/gen'); import powerplan as PPL
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b = pcbnew.LoadBoard(P); mm = pcbnew.FromMM
pre = pcbnew.LoadBoard('/tmp/v4_prerouted.kicad_pcb')
def key(t):
    if t.Type() == pcbnew.PCB_VIA_T: q = t.GetPosition(); return ('v', q.x // 1000, q.y // 1000, t.GetNetname())
    a, c = t.GetStart(), t.GetEnd(); return ('t', a.x // 1000, a.y // 1000, c.x // 1000, c.y // 1000, t.GetNetname())
keep = {key(t) for t in pre.GetTracks()}
NN = {str(n) for n in b.GetNetsByName().keys()}
def full(nm):
    if nm in NN: return nm
    m = [n for n in NN if n.endswith('/' + nm)]; return m[0] if m else nm
R = [(mm(30 + x0 + 0.15), mm(30 + y0 + 0.15), mm(30 + x1 - 0.15), mm(30 + y1 - 0.15), full(n), l) for n, l, (x0, y0, x1, y1), p in PPL.Z]
bad = []
for t in b.GetTracks():
    if key(t) in keep: continue
    for x0, y0, x1, y1, n, l in R:
        if t.GetNetname() == n: continue
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() != {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[l]: continue
        bx = pcbnew.BOX2I(pcbnew.VECTOR2I(int(x0), int(y0)), pcbnew.VECTOR2I(int(x1 - x0), int(y1 - y0)))
        if t.HitTest(bx, False):
            bad.append(t); print(t.GetNetname().split('/')[-1], 'via' if t.Type() == pcbnew.PCB_VIA_T else 'trk', round(t.GetPosition().x / 1e6, 2), round(t.GetPosition().y / 1e6, 2), 'in', n.split('/')[-1]); break
if '--rm' in sys.argv:
    for t in bad: b.Remove(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print('removed', len(bad))
