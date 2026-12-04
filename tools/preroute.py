"""Pre-route the power copper before Freerouting (v4):
 - gate-escape via + stub next to every half-bridge FET gate (the gate pad sits inside power copper)
 - via-in-pad (POFV, free on 6 layers) on the GND / VBUS pads of the hot-loop ceramics and bulk caps
 - GND vias at the low-side FET source pins, VBUS via rows beside the high-side drain tabs
 - stitching vias inside every pre-drawn zone that exists on both outer layers
 - the pre-drawn power zones themselves (powerplan.Z), filled, so the router treats them as fixed copper
"""
import sys, math, pcbnew
sys.path.insert(0, '/home/claude/gen')
import powerplan as PPL
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
OX = OY = 30.0
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(P)
fps = {f.GetReference(): f for f in b.GetFootprints()}
NETS = {str(n): n for n in b.GetNetsByName().keys()}


def net(name):
    if name in NETS: return b.FindNet(name)
    m = [n for n in NETS if n.endswith('/' + name) or n == name]
    assert len(m) == 1, (name, m)
    return b.FindNet(m[0])


PADS = []   # (x0, y0, x1, y1, netcode) board mm
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.IsOnLayer(pcbnew.F_Cu) and not p.IsOnLayer(pcbnew.B_Cu) and p.GetDrillSize().x == 0: continue
        bb = p.GetBoundingBox()
        PADS.append((bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX, bb.GetBottom() / 1e6 - OY, p.GetNetCode(),
                     p.GetDrillSize().x > 0))
VIAS = []   # (x, y, r, netcode)
SEGS = []   # existing tracks: (x0, y0, x1, y1, half-width, netcode)
for _t in b.GetTracks():
    if _t.Type() == pcbnew.PCB_VIA_T:
        _q = _t.GetPosition(); VIAS.append((_q.x / 1e6 - OX, _q.y / 1e6 - OY, _t.GetWidth() / 2e6, _t.GetNetCode()))
    else:
        _a, _c = _t.GetStart(), _t.GetEnd()
        SEGS.append((_a.x / 1e6 - OX, _a.y / 1e6 - OY, _c.x / 1e6 - OX, _c.y / 1e6 - OY, _t.GetWidth() / 2e6, _t.GetNetCode()))


def segdist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - x0 - u * dx, py - y0 - u * dy)


def clear_ok(x, y, r, nc, gap=0.2, allow_same=True):
    for x0, y0, x1, y1, n, th in PADS:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        d = math.hypot(dx, dy)
        if n == nc and allow_same and not th:
            continue
        if d < r + gap: return False
    for vx, vy, vr, n in VIAS:
        if math.hypot(vx - x, vy - y) < vr + r + (0.15 if n == nc else gap): return False
    for x0, y0, x1, y1, hw, n in SEGS:
        if n != nc and segdist(x, y, x0, y0, x1, y1) < r + hw + gap: return False
    if x < 1.0 or y < 1.0 or x > 195.0 or y > 155.0: return False
    for hx, hy in [(4.5, 4.5), (191.5, 4.5), (4.5, 151.5), (191.5, 151.5), (100, 66)]:
        if math.hypot(hx - x, hy - y) < 4.2: return False
    return True


def via(x, y, n, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    v.SetWidth(mm(d)); v.SetDrill(mm(drill)); v.SetNet(n); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    b.Add(v); VIAS.append((x, y, d / 2, n.GetNetCode()))


def track(x0, y0, x1, y1, n, w=0.4, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(OX + x0), mm(OY + y0))); t.SetEnd(pcbnew.VECTOR2I(mm(OX + x1), mm(OY + y1)))
    t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(n); b.Add(t)


def padxy(f, num):
    ps = [p for p in f.Pads() if p.GetNumber() == num]
    q = ps[0].GetPosition(); return q.x / 1e6 - OX, q.y / 1e6 - OY, ps[0]


# ---- 1) gate escapes for every SON5x6 half-bridge FET
ngate = 0
for ref, f in fps.items():
    if not ref.startswith('Q') or ref in ('Q101', 'Q102') or 'TDSON' not in str(f.GetFPID().GetLibItemName()): continue
    x1, y1, _ = padxy(f, '1'); x4, y4, p4 = padxy(f, '4')
    c = f.GetPosition(); cx, cy = c.x / 1e6 - OX, c.y / 1e6 - OY
    L = math.hypot(x4 - x1, y4 - y1); ux, uy = (x4 - x1) / L, (y4 - y1) / L           # along the pin row, outward past pin 4
    px, py = x4 - (cx + (x1 + x4) / 2 - cx), 0                                       # placeholder
    nx, ny = (x4 + x1) / 2 - cx, (y4 + y1) / 2 - cy; Ln = math.hypot(nx, ny); nx, ny = nx / Ln, ny / Ln   # outward from the body
    nc = p4.GetNetCode()
    done = False
    for k in (1.1, 1.4, 1.8):
        for (dx, dy) in [(ux, uy), (nx, ny), ((ux + nx) / 1.414, (uy + ny) / 1.414), (-nx * 0 + ux, uy)]:
            vx, vy = x4 + dx * k, y4 + dy * k
            if clear_ok(vx, vy, 0.3, nc, gap=0.25, allow_same=False if False else True):
                track(x4, y4, vx, vy, p4.GetNet(), 0.4); via(vx, vy, p4.GetNet(), 0.6, 0.3); ngate += 1; done = True; break
        if done: break
    if not done: print("NO GATE VIA", ref)
print("gate escape vias", ngate)

# ---- 2) via-in-pad on hot-loop ceramics / bulk caps (GND -> In1, VBUS -> In4)
GND, VBUS = net('GND'), net('VBUS')
nvip = 0
for ref in PPL.A:
    if not ref.startswith('C') or ref not in fps: continue
    f = fps[ref]
    for p in f.Pads():
        if p.GetNetCode() not in (GND.GetNetCode(), VBUS.GetNetCode()): continue
        q = p.GetPosition(); sx, sy = p.GetSize().x / 1e6, p.GetSize().y / 1e6
        x, y = q.x / 1e6 - OX, q.y / 1e6 - OY
        ang = f.GetOrientationDegrees() % 180
        long_y = (sy > sx) == (ang < 45 or ang > 135)
        offs = [(0, -0.65), (0, 0.65)] if long_y else [(-0.65, 0), (0.65, 0)]
        if max(sx, sy) > 3.5: offs = offs + [(0, 0)]
        for dx, dy in offs:
            if clear_ok(x + dx, y + dy, 0.3, p.GetNetCode(), 0.2):
                via(x + dx, y + dy, p.GetNet()); nvip += 1
print("via-in-pad", nvip)

# ---- 3) GND vias at low-side source pins, VBUS rows beside high-side drain tabs
nsrc = 0
LS = [r for r in PPL.A if r.startswith('Q') and r[-1] in '23' and r not in ('Q102',)]
for ref in LS:
    f = fps[ref]; c = f.GetPosition(); cx, cy = c.x / 1e6 - OX, c.y / 1e6 - OY
    for num in ('1', '2', '3'):
        x, y, p = padxy(f, num)
        if p.GetNetCode() != GND.GetNetCode(): continue
        nx, ny = x - cx, y - cy
        if abs(nx) > abs(ny): nx, ny = math.copysign(1, nx), 0
        else: nx, ny = 0, math.copysign(1, ny)
        for k in (1.0, 1.3):
            if clear_ok(x + nx * k, y + ny * k, 0.3, GND.GetNetCode(), 0.2):
                via(x + nx * k, y + ny * k, GND); nsrc += 1; break
print("LS source vias", nsrc)


def grid_vias(net_obj, r, step=1.5, margin=0.7):
    x0, y0, x1, y1 = r; n = 0
    y = y0 + margin
    while y <= y1 - margin + 1e-6:
        x = x0 + margin
        while x <= x1 - margin + 1e-6:
            if clear_ok(x, y, 0.3, net_obj.GetNetCode(), 0.35): via(x, y, net_obj); n += 1
            x += step
        y += step
    return n


nst = 0
for nm, layer, r, pr in PPL.Z:
    n = net(nm)
    both = any(z[0] == nm and z[2] == r and z[1] == 'B' for z in PPL.Z)
    if layer != 'F': continue
    if nm == 'GND':
        nst += grid_vias(n, r, 1.6)
    elif nm == 'VBUS':
        nst += grid_vias(n, r, 1.6)
    elif both:
        nst += grid_vias(n, r, 2.0)
print("zone stitching vias", nst)

# ---- 4) the zones
L = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
for nm, layer, (x0, y0, x1, y1), pr in PPL.Z:
    z = pcbnew.ZONE(b); z.SetLayer(L[layer]); z.SetNet(net(nm))
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]: ol.Append(mm(OX + x), mm(OY + y))
    z.SetAssignedPriority(pr + 100); z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    z.SetZoneName("PWR " + nm.split('/')[-1]); b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
print("zones", len(PPL.Z))
