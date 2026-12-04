"""Fan out every SMD pad on the plane nets (GND -> In1, VBUS -> In2) with a short track and via,
so the autorouter only has to route the real signal and power nets."""
import pcbnew, math
PCB = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
FPS = list(b.GetFootprints())
PLANES = {"GND", "VBUS"}
CLR = mm(0.3); VIA_D = mm(0.6); VIA_DR = mm(0.3)
edge = b.GetBoardEdgesBoundingBox()
PADOBJ = {}
obst = []   # (x0,y0,x1,y1,net) copper on F.Cu, plus all holes / vias
for fp in FPS:
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        o = (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom(), pad.GetNetname()); obst.append(o); PADOBJ[pad.m_Uuid.AsString()] = o
for _t in b.GetTracks():
    if _t.Type() == pcbnew.PCB_VIA_T:
        _q = _t.GetPosition(); _r = _t.GetWidth() // 2
        obst.append((_q.x - _r, _q.y - _r, _q.x + _r, _q.y + _r, _t.GetNetname(), 'v'))
    else:
        _a, _c = _t.GetStart(), _t.GetEnd(); _w = _t.GetWidth() // 2
        obst.append((min(_a.x, _c.x) - _w, min(_a.y, _c.y) - _w, max(_a.x, _c.x) + _w, max(_a.y, _c.y) + _w, _t.GetNetname(), 'x'))
import sys as _sys; _sys.path.insert(0, '/home/claude/gen'); import powerplan as _PPL
_NN = {str(n): n for n in b.GetNetsByName().keys()}
def _full(nm):
    if nm in _NN: return nm
    m = [n for n in _NN if n.endswith('/' + nm)]; return m[0] if m else nm
PWR = [(mm(30 + x0), mm(30 + y0), mm(30 + x1), mm(30 + y1), _full(n)) for n, l, (x0, y0, x1, y1), p in _PPL.Z if l == 'F']
def ok(x, y, net, r, own=None):
    for x0, y0, x1, y1, n in PWR:
        if n != net and x0 - r - mm(0.3) < x < x1 + r + mm(0.3) and y0 - r - mm(0.3) < y < y1 + r + mm(0.3): return False
    if not (edge.GetLeft() + mm(1) < x < edge.GetRight() - mm(1) and edge.GetTop() + mm(1) < y < edge.GetBottom() - mm(1)):
        return False
    for o in obst:
        x0, y0, x1, y1, n = o[:5]
        if o is own: continue
        if n == net and len(o) > 5 and o[5] == 't': continue   # same-net track: fine
        if len(o) > 5 and o[5] == 'v': gap = mm(0.3) if n != net else mm(0.15)
        elif len(o) > 5 and o[5] == 'x': gap = CLR if n != net else mm(0.0)
        elif n == net: gap = mm(0.05)
        else: gap = CLR
        if x + r + gap > x0 and x - r - gap < x1 and y + r + gap > y0 and y - r - gap < y1:
            return False
        continue
        gap = 0.05e6 if n == net else CLR
        if x + r + gap > x0 and x - r - gap < x1 and y + r + gap > y0 and y - r - gap < y1:
            return False
    return True
n_via = 0
for fp in FPS:
    has_ep = {p.GetNetname() for p in fp.Pads() if p.HasHole() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetDrillSize().x < mm(0.6)}
    for pad in fp.Pads():
        net = pad.GetNetname()
        if net not in PLANES or pad.HasHole() or not pad.IsOnLayer(pcbnew.F_Cu): continue
        if net in has_ep and pad.GetSize().x > mm(1.5) and pad.GetSize().y > mm(1.5): continue   # exposed pad with its own vias
        c = pad.GetPosition(); sx, sy = pad.GetBoundingBox().GetWidth(), pad.GetBoundingBox().GetHeight()
        area = sx * sy / 1e12
        want = 3 if area > 20 else 2 if area > 3 else 1
        cands = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            for d in (0.5, 0.9, 1.4, 2.0):
                dx = math.cos(a); dy = math.sin(a)
                # distance from centre to pad edge along the ray + offset
                tpad = min(abs(sx / 2 / dx) if abs(dx) > 1e-6 else 1e18, abs(sy / 2 / dy) if abs(dy) > 1e-6 else 1e18)
                r = tpad + mm(d) + VIA_D / 2
                cands.append((r, int(c.x + dx * r), int(c.y + dy * r)))
        cands.sort()
        got = 0
        for r, x, y in cands:
            if got >= want: break
            if ok(x, y, net, VIA_D / 2):
                # track from pad centre to via must not cross other-net copper: check midpoints
                good = True
                for f in (0.35, 0.55, 0.75):
                    mx, my = c.x + (x - c.x) * f, c.y + (y - c.y) * f
                    if not ok(mx, my, net, min(mm(0.25), min(sx, sy) // 2), own=PADOBJ[pad.m_Uuid.AsString()]):
                        good = False; break
                if not good: continue
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(x, y)); v.SetWidth(VIA_D); v.SetDrill(VIA_DR)
                v.SetNet(pad.GetNet()); b.Add(v)
                t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(pcbnew.VECTOR2I(x, y)); t.SetWidth(min(mm(0.5), min(sx, sy)) if area < 3 else mm(0.8))
                t.SetLayer(pcbnew.F_Cu); t.SetNet(pad.GetNet()); b.Add(t)
                obst.append((x - VIA_D / 2, y - VIA_D / 2, x + VIA_D / 2, y + VIA_D / 2, net, 'v'))
                # the track itself as obstacle (bbox)
                obst.append((min(c.x, x) - mm(0.25), min(c.y, y) - mm(0.25), max(c.x, x) + mm(0.25), max(c.y, y) + mm(0.25), net, 't'))
                got += 1; n_via += 1
        if got == 0: print("no fanout for", fp.GetReference(), pad.GetNumber(), net)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print("fanout vias", n_via)
