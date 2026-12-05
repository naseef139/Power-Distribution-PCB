"""PCB review data collection (kicad skill workflow, using pcbnew instead of the kicad-happy analyzers)."""
import pcbnew, re, json, math, collections, sys
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P); mm = 1e6
fps = {f.GetReference(): f for f in b.GetFootprints()}
R = {}
# 1) schematic/PCB parity against the netlist
net_s = open('/tmp/net.net').read()
nl = {}
for blk in net_s[net_s.find('(nets'):].split('(net (code')[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk): nl[(r, p)] = name
comps = set(re.findall(r'\(comp \(ref "([^"]+)"\)', net_s))
mism = []
for f in fps.values():
    for p in f.Pads():
        if not p.GetNumber(): continue
        k = (f.GetReference(), p.GetNumber()); n = nl.get(k)
        pn = p.GetNetname()
        if n is None: continue
        if n.startswith('unconnected-'): n = ''
        if pn != n and not (n == '' and pn.startswith('unconnected')): mism.append((k, n, pn))
R['parity'] = dict(sch_parts=len(comps), pcb_footprints=len([f for f in fps if not f.startswith('H')]),
                   missing_on_pcb=sorted(comps - set(fps)), extra_on_pcb=sorted(set(fps) - comps - {r for r in fps if r.startswith('H')}),
                   pad_net_mismatches=mism[:20], n_mismatch=len(mism))
# 2) track / via geometry
w = collections.Counter(); vias = collections.Counter(); minw = {}
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        vias[(round(t.GetWidth() / mm, 2), round(t.GetDrillValue() / mm, 2))] += 1
    else:
        w[round(t.GetWidth() / mm, 3)] += 1
        n = t.GetNetname(); minw[n] = min(minw.get(n, 99), t.GetWidth() / mm)
R['track_widths'] = sorted(w.items()); R['vias'] = sorted(vias.items())
# 3) via-in-pad (needs filled+capped vias)
vip = collections.Counter()
padlist = [(f.GetReference(), p) for f in fps.values() for p in f.Pads() if p.GetDrillSize().x == 0]
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T: continue
    q = t.GetPosition()
    for r, p in padlist:
        if p.HitTest(q) and p.GetNetCode() == t.GetNetCode(): vip[r[0]] += 1; break
R['via_in_pad_by_prefix'] = dict(vip)
# 4) exposed-pad thermal vias
ep = {}
for r, f in fps.items():
    if not r.startswith('U'): continue
    pads = [p for p in f.Pads() if p.GetDrillSize().x == 0 and p.GetSize().x > 1.4 * mm and p.GetSize().y > 1.4 * mm]
    if not pads: continue
    big = max(pads, key=lambda p: p.GetSize().x * p.GetSize().y)
    n = sum(1 for p in f.Pads() if p.GetDrillSize().x > 0 and p.GetNumber() == big.GetNumber())
    n += sum(1 for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and big.HitTest(t.GetPosition()))
    ep[r] = (f.GetValue()[:14], round(big.GetSize().x / mm, 2), round(big.GetSize().y / mm, 2), n)
R['ep_vias'] = ep
# 5) VCC / bootstrap decoupling distance (cap pad to IC pin)
def pad(r, n): return [p for p in fps[r].Pads() if p.GetNumber() == n][0]
def dist(a, c): return math.hypot(a.GetPosition().x - c.GetPosition().x, a.GetPosition().y - c.GetPosition().y) / mm
dec = []
for r, f in fps.items():
    if not r.startswith('U'): continue
    for p in f.Pads():
        n = p.GetNetname().split('/')[-1]
        if re.search(r'(VCC\d?|_BST|_HB\d|_BOOT|\+3V3|VIN|^VBUS)$', n) or n.endswith('VCC'):
            caps = [(dist(p, q), c) for c, g in fps.items() if c.startswith('C') for q in g.Pads() if q.GetNetCode() == p.GetNetCode()]
            if caps:
                d, c = min(caps); dec.append((r, p.GetNumber(), n, c, round(d, 1)))
R['decoupling'] = sorted(set(dec), key=lambda x: -x[4])[:25]
# 6) Kelvin sense nets: must touch only sense pads / IC pins (never a power pad)
kel = {}
for f in fps.values():
    if 'R_2512_Kelvin' in str(f.GetFPID().GetLibItemName()):
        for p in f.Pads():
            if p.GetNumber() in '23' and p.GetNetCode():
                nn = p.GetNetname()
                others = [(g.GetReference(), q.GetNumber()) for g in fps.values() for q in g.Pads() if q.GetNetname() == nn]
                kel[nn.split('/')[-1]] = others
R['kelvin'] = kel
# 7) edge clearance of copper pads
eb = b.GetBoardEdgesBoundingBox(); edge = []
for f in fps.values():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        d = min(bb.GetLeft() - eb.GetLeft(), eb.GetRight() - bb.GetRight(), bb.GetTop() - eb.GetTop(), eb.GetBottom() - bb.GetBottom()) / mm
        if d < 0.3 and not f.GetReference().startswith(('J7', 'J79', 'J20', 'J30')): edge.append((f.GetReference(), p.GetNumber(), round(d, 2)))
R['edge'] = edge
# 8) power-net min widths (non-zone routed parts)
pw = {n: round(v, 2) for n, v in minw.items() if re.search(r'VBUS|VOUT|VBAT|VRP|HS_SNS|_SW|_LA|_ISP|OUT_', n) and v < 0.5}
R['power_net_narrow_tracks'] = pw
json.dump(R, open('/tmp/rev/pcb_checks.json', 'w'), indent=1, default=str)
for k, v in R.items(): print(k, ':', json.dumps(v, default=str)[:600])
