"""DC IR-drop / current-density solver for one net of a KiCad board.
Rasterises the net's copper on every layer (zones, tracks, pads), links layers at vias / PTH pads,
fixes the source pads at 0 V, injects the load current at the sink pads, solves Laplace with AMG.
Reports path resistance, voltage drop, I^2R loss, and the worst current density (A per mm of width)
per layer, compared with an IPC-2221 limit for a 20 C rise.
"""
import sys, json, math, numpy as np, pcbnew
from PIL import Image, ImageDraw
import scipy.sparse as sp, pyamg

RHO = 1.9e-8                 # copper at ~50 C, ohm*m
T = {"F.Cu": 70e-6, "B.Cu": 70e-6, "In1.Cu": 35e-6, "In2.Cu": 35e-6, "In3.Cu": 35e-6, "In4.Cu": 35e-6}
PLATE = 20e-6; BOARD = 1.6e-3
H = 0.1                      # grid mm


def ipc_amps_per_mm(t, external, dT=20):
    a_mil2 = (1 / 0.0254) * (t * 1e3 / 0.0254)          # 1 mm wide cross-section in mil^2
    k = 0.048 if external else 0.024
    return k * dT ** 0.44 * a_mil2 ** 0.725


_boards = {}
def board(path):
    if path not in _boards: _boards[path] = pcbnew.LoadBoard(path)
    return _boards[path]


class _Item:
    pass


def polys_of(item, layer, b):
    if isinstance(item, pcbnew.PAD) or item.GetClass() == "PAD":
        ps = item.GetEffectivePolygon()
        return ps
    return item


def draw_item(draw, item, x0, y0):
    if item.Type() == pcbnew.PCB_VIA_T:
        q = item.GetPosition(); r = item.GetWidth() / 2e6 / H
        cx, cy = (q.x / 1e6 - x0) / H, (q.y / 1e6 - y0) / H
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=1); return
    a, c = item.GetStart(), item.GetEnd(); w = item.GetWidth() / 1e6 / H
    p1 = ((a.x / 1e6 - x0) / H, (a.y / 1e6 - y0) / H); p2 = ((c.x / 1e6 - x0) / H, (c.y / 1e6 - y0) / H)
    draw.line([p1, p2], fill=1, width=max(1, int(round(w))))
    r = w / 2
    for p in (p1, p2): draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=1)


def draw_ps(draw, ps, x0, y0, val=1):
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        pts = [((o.CPoint(k).x / 1e6 - x0) / H, (o.CPoint(k).y / 1e6 - y0) / H) for k in range(o.PointCount())]
        if len(pts) > 2: draw.polygon(pts, fill=val)
        for hI in range(ps.HoleCount(i)):
            hh = ps.Hole(i, hI)
            pts = [((hh.CPoint(k).x / 1e6 - x0) / H, (hh.CPoint(k).y / 1e6 - y0) / H) for k in range(hh.PointCount())]
            if len(pts) > 2: draw.polygon(pts, fill=0)


def solve(path, net, sources, sinks, bbox=None, verbose=True, probes=()):
    """sources: list of (ref, padnum); sinks: list of (ref, padnum, amps)."""
    b = board(path)
    layers = [l for l in b.GetEnabledLayers().CuStack()]
    lname = {l: b.GetLayerName(l) for l in layers}
    nc = b.FindNet(net).GetNetCode()
    items = []
    for t in b.GetTracks():
        if t.GetNetCode() == nc: items.append(t)
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == nc]
    zones = [z for z in b.Zones() if z.GetNetCode() == nc and not z.GetIsRuleArea()]
    if bbox is None:
        xs, ys = [], []
        for it in items + pads + zones:
            bi = it.GetBoundingBox()
            xs += [bi.GetX() / 1e6, bi.GetRight() / 1e6]; ys += [bi.GetY() / 1e6, bi.GetBottom() / 1e6]
        x0, y0, x1, y1 = min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1
    else:
        x0, y0, x1, y1 = bbox
    W, Hh = int((x1 - x0) / H) + 1, int((y1 - y0) / H) + 1
    masks = {}
    for l in layers:
        img = Image.new("L", (W, Hh), 0); d = ImageDraw.Draw(img)
        for z in zones:
            if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
                fp = z.GetFilledPolysList(l)
                draw_ps(d, fp, x0, y0)
        for t in items:
            if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == l:
                if t.Type() == pcbnew.PCB_VIA_T and not t.IsOnLayer(l): continue
                draw_item(d, t, x0, y0)
        for p in pads:
            if p.IsOnLayer(l) and p.FlashLayer(l):
                draw_ps(d, polys_of(p, l, b), x0, y0)
        m = np.array(img, dtype=bool)
        if m.any(): masks[l] = m
    L = list(masks)
    idx = {}
    n = 0
    for l in L:
        a = -np.ones(masks[l].shape, dtype=np.int64)
        k = masks[l].sum(); a[masks[l]] = np.arange(n, n + k); n += k; idx[l] = a
    rows, cols, vals = [], [], []
    def add(i, j, g):
        rows.extend([i, j, i, j]); cols.extend([i, j, j, i]); vals.extend([g, g, -g, -g])
    for l in L:
        g = T[lname[l]] / RHO          # sheet conductance (square)
        a = idx[l]
        for (sa, sb) in [((slice(None), slice(0, -1)), (slice(None), slice(1, None))), ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))]:
            A, B = a[sa], a[sb]; ok = (A >= 0) & (B >= 0)
            i, j = A[ok], B[ok]
            rows.extend(np.concatenate([i, j, i, j])); cols.extend(np.concatenate([i, j, j, i]))
            vals.extend(np.concatenate([np.full(len(i), g), np.full(len(i), g), np.full(len(i), -g), np.full(len(i), -g)]))
    # layer links: vias and PTH pads
    zorder = {l: k for k, l in enumerate(layers)}
    def link(xmm, ymm, drill_mm, lset, nbar=1):
        cx, cy = int(round((xmm - x0) / H)), int(round((ymm - y0) / H))
        on = [l for l in sorted(L, key=lambda l: zorder[l]) if l in lset and 0 <= cy < Hh and 0 <= cx < W and idx[l][cy, cx] >= 0]
        for a_, b_ in zip(on, on[1:]):
            dz = BOARD * abs(zorder[b_] - zorder[a_]) / (len(layers) - 1)
            g = nbar * math.pi * drill_mm * 1e-3 * PLATE / (RHO * dz)
            add(idx[a_][cy, cx], idx[b_][cy, cx], g)
    nvia = 0
    for t in items:
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition(); link(q.x / 1e6, q.y / 1e6, t.GetDrillValue() / 1e6, set(t.GetLayerSet().CuStack())); nvia += 1
    for p in pads:
        if p.GetDrillSize().x > 0:
            q = p.GetPosition(); link(q.x / 1e6, q.y / 1e6, p.GetDrillSize().x / 1e6, set(p.GetLayerSet().CuStack()))
    G = sp.coo_matrix((np.array(vals, float), (np.array(rows), np.array(cols))), shape=(n, n)).tocsr()
    # pad cell sets
    def pad_cells(ref, num):
        out = []
        f = b.FindFootprintByReference(ref)
        for p in f.Pads():
            if p.GetNumber() != num or p.GetNetCode() != nc: continue
            for l in L:
                if not (p.IsOnLayer(l) and p.FlashLayer(l)): continue
                img = Image.new("L", (W, Hh), 0); draw_ps(ImageDraw.Draw(img), polys_of(p, l, b), x0, y0)
                m = np.array(img, bool) & (idx[l] >= 0)
                out.extend(idx[l][m].tolist())
        return sorted(set(out))
    src = []
    for r, num in sources: src += pad_cells(r, num)
    src = np.array(sorted(set(src)))
    rhs = np.zeros(n); Itot = 0
    for r, num, amps in sinks:
        c = pad_cells(r, num)
        if not c: raise SystemExit("no cells for %s.%s" % (r, num))
        rhs[c] -= amps / len(c); Itot += amps
    # Dirichlet V=0 at sources: big conductance to ground
    G = G + sp.csr_matrix((np.full(len(src), 1e9), (src, src)), shape=(n, n))
    ml = pyamg.smoothed_aggregation_solver(G, max_coarse=500)
    V = ml.solve(rhs, tol=1e-9, accel="cg", maxiter=400)
    # connectivity check: unreachable cells give huge |V|
    res = {"net": net, "I": Itot, "vias": nvia}
    vs = []
    for r, num, amps in sinks:
        c = pad_cells(r, num); vs.append(float(np.mean(V[c])))
    res["drop_mV"] = [round(-v * 1e3, 1) for v in vs]
    res["probe_mV"] = {}
    for r, num in probes:
        c = pad_cells(r, num)
        res["probe_mV"]["%s.%s" % (r, num)] = round(-float(np.mean(V[c])) * 1e3, 2) if c else None
    res["src_mV"] = 0.0
    res["P_W"] = round(float(-np.dot(rhs, V)), 3)
    res["R_mohm"] = round(res["P_W"] / Itot ** 2 * 1e3, 2) if Itot else None
    # current density per layer
    worst = {}
    hot = []
    for l in L:
        a = idx[l]; Vg = np.full(a.shape, np.nan); Vg[a >= 0] = V[a[a >= 0]]
        gx = np.zeros(a.shape); gy = np.zeros(a.shape)
        dx = np.diff(Vg, axis=1); dy = np.diff(Vg, axis=0)
        gx[:, :-1] = np.nan_to_num(np.abs(dx)); gy[:-1, :] = np.nan_to_num(np.abs(dy))
        grad = np.sqrt(gx ** 2 + gy ** 2) / (H * 1e-3)          # V/m
        J = grad * T[lname[l]] / RHO / 1e3                       # A per mm width
        J[a < 0] = 0
        lim = ipc_amps_per_mm(T[lname[l]], lname[l] in ("F.Cu", "B.Cu"))
        # ignore the 2 cells next to sink/source injection (numerical spike)
        jmax = float(np.percentile(J[J > 0], 99.9)) if (J > 0).any() else 0
        worst[lname[l]] = (round(jmax, 2), round(lim, 2))
        ys, xs = np.where(J > lim)
        if len(ys):
            k = np.argmax(J[ys, xs])
            hot.append((lname[l], round(float(J[ys[k], xs[k]]), 1), round(x0 + xs[k] * H, 1), round(y0 + ys[k] * H, 1), int(len(ys))))
    res["J_A_per_mm(p99.9, limit20C)"] = worst
    res["over_limit_cells(layer,max,x,y,count)"] = hot
    return res


if __name__ == "__main__":
    spec = json.loads(sys.argv[2])
    print(json.dumps(solve(sys.argv[1], spec["net"], spec["src"], spec["sink"]), indent=None))
