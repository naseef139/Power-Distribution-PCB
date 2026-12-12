"""DC current-flow simulation of the board copper (finite-difference resistor grid, all 6 layers + vias).
For one net: rasterise its filled zones, tracks and pads per layer, inject the load currents at the source
pads, take them out at the sink pads, solve Kirchhoff's equations, and report resistance, IR drop, loss,
peak current density (A per mm of copper width) and a heat-map PNG.
Usage: python3 copper.py  (runs the cases at the bottom)"""
import pcbnew, numpy as np, scipy.sparse as sp, pyamg, collections, re, sys, json
from PIL import Image, ImageDraw
PCB = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(PCB)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
RHO = 1.72e-8 * 1.2                                   # copper at ~70 C
THK = {pcbnew.F_Cu: 70e-6, pcbnew.B_Cu: 70e-6}        # 2 oz outer, 1 oz inner
RSQ = {l: RHO / THK.get(l, 35e-6) for l in CU}
H = 0.25                                              # grid pitch, mm
R_VIA = RHO * 1.6e-3 / (np.pi * 0.3e-3 * 20e-6)      # 0.3 mm hole, 20 um plating, full board thickness
mm = pcbnew.ToMM

def netname(n): return n.split('/')[-1]

def raster(net):
    zs = [z for z in b.Zones() if not z.GetIsRuleArea() and netname(z.GetNetname()) == net]
    trk = [t for t in b.GetTracks() if netname(t.GetNetname()) == net]
    pads = [(f.GetReference(), p) for f in b.GetFootprints() for p in f.Pads() if netname(p.GetNetname()) == net]
    xs, ys = [], []
    for z in zs:
        bb = z.GetBoundingBox(); xs += [mm(bb.GetLeft()), mm(bb.GetRight())]; ys += [mm(bb.GetTop()), mm(bb.GetBottom())]
    for t in trk:
        bb = t.GetBoundingBox(); xs += [mm(bb.GetLeft()), mm(bb.GetRight())]; ys += [mm(bb.GetTop()), mm(bb.GetBottom())]
    for _, p in pads:
        bb = p.GetBoundingBox(); xs += [mm(bb.GetLeft()), mm(bb.GetRight())]; ys += [mm(bb.GetTop()), mm(bb.GetBottom())]
    x0, y0 = min(xs) - 1, min(ys) - 1
    W, Hh = int((max(xs) - x0) / H) + 3, int((max(ys) - y0) / H) + 3
    toimg = lambda x, y: ((x - x0) / H, (y - y0) / H)
    imgs = {l: Image.new('1', (W, Hh), 0) for l in CU}
    def poly(d, outline, val):
        pts = [toimg(mm(outline.CPoint(i).x), mm(outline.CPoint(i).y)) for i in range(outline.PointCount())]
        if len(pts) > 2: d.polygon(pts, fill=val)
    for z in zs:
        for l in z.GetLayerSet().Seq():
            if l not in imgs: continue
            fp = z.GetFilledPolysList(l); d = ImageDraw.Draw(imgs[l])
            for i in range(fp.OutlineCount()):
                poly(d, fp.Outline(i), 1)
                for h in range(fp.HoleCount(i)): poly(d, fp.Hole(i, h), 0)
    vias = []
    for t in trk:
        if t.Type() == pcbnew.PCB_VIA_T:
            vias.append(toimg(mm(t.GetPosition().x), mm(t.GetPosition().y))); continue
        l = t.GetLayer()
        if l not in imgs: continue
        a, c = toimg(mm(t.GetStart().x), mm(t.GetStart().y)), toimg(mm(t.GetEnd().x), mm(t.GetEnd().y))
        ImageDraw.Draw(imgs[l]).line([a, c], fill=1, width=max(1, int(round(mm(t.GetWidth()) / H))))
    padcells = collections.defaultdict(list)
    for ref, p in pads:
        bb = p.GetBoundingBox(); a = toimg(mm(bb.GetLeft()), mm(bb.GetTop())); c = toimg(mm(bb.GetRight()), mm(bb.GetBottom()))
        lay = [l for l in CU if p.IsOnLayer(l)]
        for l in lay: ImageDraw.Draw(imgs[l]).rectangle([a, c], fill=1)
        thru = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        if thru: vias.append(toimg(mm(p.GetPosition().x), mm(p.GetPosition().y)))
        padcells[(ref, p.GetNumber())].append((lay, a, c))
    grid = np.stack([np.array(imgs[l], dtype=bool) for l in CU])
    return grid, vias, padcells, (x0, y0)

def solve(net, src, snk, title, png):
    """src / snk: {(ref, pad): amps}. Current enters at src pads and leaves at snk pads."""
    grid, vias, padcells, (x0, y0) = raster(net)
    L, Hh, W = grid.shape
    idx = -np.ones(grid.shape, dtype=np.int64); idx[grid] = np.arange(grid.sum()); N = int(grid.sum())
    rows, cols, vals = [], [], []
    def link(a, c, g):
        rows.extend([a, c, a, c]); cols.extend([a, c, c, a]); vals.extend([g, g, -g, -g])
    for k, l in enumerate(CU):
        g = 1 / RSQ[l]
        m = grid[k]
        h = m[:, :-1] & m[:, 1:]; a = idx[k][:, :-1][h]; c = idx[k][:, 1:][h]
        rows += list(a) + list(c) + list(a) + list(c); cols += list(a) + list(c) + list(c) + list(a); vals += [g] * (2 * len(a)) + [-g] * (2 * len(a))
        v = m[:-1, :] & m[1:, :]; a = idx[k][:-1, :][v]; c = idx[k][1:, :][v]
        rows += list(a) + list(c) + list(a) + list(c); cols += list(a) + list(c) + list(c) + list(a); vals += [g] * (2 * len(a)) + [-g] * (2 * len(a))
    gv = 1 / (R_VIA / (L - 1))
    for (vx, vy) in vias:
        j, i = int(round(vx)), int(round(vy))
        stack = [idx[k, i, j] for k in range(L) if 0 <= i < Hh and 0 <= j < W and grid[k, i, j]]
        for a, c in zip(stack, stack[1:]): link(a, c, gv)
    G = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
    def cells(key):
        out = []
        for lay, a, c in padcells[key]:
            for l in lay:
                k = CU.index(l)
                for i in range(int(a[1]), int(c[1]) + 1):
                    for j in range(int(a[0]), int(c[0]) + 1):
                        if 0 <= i < Hh and 0 <= j < W and grid[k, i, j]: out.append(idx[k, i, j])
        return out
    from scipy.sparse.csgraph import connected_components
    ncomp, lab = connected_components(G, directed=False)
    sinkcomp = collections.Counter(lab[c] for key in snk for c in cells(key)).most_common(1)[0][0]
    _cells = cells
    cells = lambda key: [c for c in _cells(key) if lab[c] == sinkcomp]   # copper actually joined to the sinks
    I = np.zeros(N)
    for key, amps in src.items():
        cs = cells(key); assert cs, ('no joined copper at', key); I[cs] += amps / len(cs)
    sink_cells = []
    for key, amps in snk.items():
        cs = cells(key); assert cs, ('no joined copper at', key); I[cs] -= amps / len(cs); sink_cells += cs
    keep = lab == sinkcomp
    # ground the sinks weakly to fix the potential (tiny shunt), then solve
    G = G + sp.csr_matrix((np.full(len(sink_cells), 1e-3), (sink_cells, sink_cells)), shape=(N, N))
    ml = pyamg.smoothed_aggregation_solver(G.tocsr())
    V = ml.solve(I, tol=1e-12, maxiter=2000, accel='cg')
    resid = float(np.linalg.norm(G @ V - I) / np.linalg.norm(I))
    if not np.isfinite(resid) or resid > 1e-3:          # fall back to a direct solve
        import scipy.sparse.linalg as sla
        V = sla.spsolve(G.tocsc(), I); resid = float(np.linalg.norm(G @ V - I) / np.linalg.norm(I))
    V[~keep] = np.nan
    Vg = np.full(grid.shape, np.nan); Vg[grid] = V
    # current density per mm of width: |grad V| / Rsq  (A/m) -> A/mm
    J = np.zeros(grid.shape)
    for k, l in enumerate(CU):
        gy, gx = np.gradient(np.nan_to_num(Vg[k], nan=0.0), H * 1e-3)
        jj = np.hypot(gx, gy) / RSQ[l] * 1e-3
        jj[~grid[k]] = 0
        er = grid[k].copy()       # ignore edge cells where gradient straddles a hole
        er[1:-1, 1:-1] = grid[k][1:-1, 1:-1] & grid[k][:-2, 1:-1] & grid[k][2:, 1:-1] & grid[k][1:-1, :-2] & grid[k][1:-1, 2:]
        jj[~er] = 0; J[k] = jj
    vsrc = np.mean([V[c] for key in src for c in cells(key)])
    vsnk = np.mean([V[c] for key in snk for c in cells(key)])
    itot = sum(src.values()); drop = vsrc - vsnk
    loss = itot * drop
    # 99.9th percentile to skip single-cell numerical spikes at pad corners
    jmax = {pcbnew.BOARD.GetStandardLayerName(l): float(np.percentile(J[k][J[k] > 0], 99.9)) if (J[k] > 0).any() else 0 for k, l in enumerate(CU)}
    top = max(range(L), key=lambda k: J[k].max())
    img = np.max(J, axis=0); norm = np.clip(img / max(1e-9, np.percentile(img[img > 0], 99.5)), 0, 1)
    rgb = np.zeros(img.shape + (3,), np.uint8)
    cu = grid.any(0)
    rgb[cu] = (40, 40, 40)
    hot = norm > 0
    rgb[hot, 0] = (255 * np.clip(norm[hot] * 2, 0, 1)).astype(np.uint8)
    rgb[hot, 1] = (255 * np.clip(norm[hot] * 2 - 1, 0, 1)).astype(np.uint8)
    rgb[hot, 2] = (60 * (1 - norm[hot])).astype(np.uint8)
    Image.fromarray(rgb).resize((rgb.shape[1] * 3, rgb.shape[0] * 3), Image.NEAREST).save(png)
    return dict(case=title, net=net, current_A=itot, drop_mV=drop * 1e3, resistance_mOhm=drop / itot * 1e3,
                loss_W=loss, solver_residual=resid, peak_A_per_mm=jmax, png=png)

if __name__ == '__main__':
    res = []
    out = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/calc'
    P = lambda r, n: (r, n)
    # 1) battery lug to reverse FET, 22 A sustained
    res.append(solve('VBAT_IN', {P('J101', '1'): 22.0}, {P('Q101', '1'): 22 / 3, P('Q101', '2'): 22 / 3, P('Q101', '3'): 22 / 3},
                     'Battery lug J101 -> Q101 (22 A)', out + '/cu_vbat.png'))
    res.append(solve('VRP', {P('Q101', '5'): 22.0}, {P('R101', '1'): 11.0, P('R102', '1'): 11.0},
                     'Q101 drain -> shunts R101/R102 (22 A)', out + '/cu_vrp.png'))
    res.append(solve('HS_SNS', {P('R101', '4'): 11.0, P('R102', '2'): 11.0}, {P('Q102', '2'): 22.0},
                     'Shunts -> hot-swap Q102 drain (22 A)', out + '/cu_hssns.png'))
    print(json.dumps(res, indent=1))
    json.dump(res, open(out + '/copper_results.json', 'w'), indent=1)
