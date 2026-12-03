"""Build manriix-power.kicad_pcb: footprints + nets from the schematic, board outline,
floorplan anchors and an affinity-driven greedy placer for the small parts."""
import io, contextlib, os, re, math, json, sys
with contextlib.redirect_stdout(io.StringIO()):
    import erc                                   # regenerates schematic, gives PARTS
import pcbnew

OUT = "/mnt/user-data/outputs/Power-PCB"
PCB = OUT + "/manriix-power.kicad_pcb"
LIBDIRS = {"manriix": OUT + "/manriix.pretty"}
W, H = 196.0, 156.0          # board size, mm
OX, OY = 30.0, 30.0          # board origin on the sheet
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# ---------------------------------------------------------------- netlist (for paths + nets)
net_s = open('/tmp/net.net').read()
paths = {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(sheetpath \(names "[^"]*"\) \(tstamps "([^"]*)"\)\)\s*\(tstamps "([^"]*)"\)', net_s, re.S):
    paths[m.group(1)] = m.group(2) + m.group(3)
nets = {}
for blk in net_s[net_s.find('(nets'):].split('(net (code')[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    nets[name] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk)
pin_net = {}
for n, nodes in nets.items():
    for r, p in nodes: pin_net[(r, p)] = n

PARTS = {p[0]: p for p in erc.PARTS}
VAL = {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)', net_s): VAL[m.group(1)] = m.group(2)

# ---------------------------------------------------------------- board
import shutil
shutil.copy(os.path.dirname(os.path.abspath(__file__)) + "/template.kicad_pcb", PCB)
board = pcbnew.LoadBoard(PCB)
board.SetCopperLayerCount(6)
for _l in (pcbnew.In2_Cu, pcbnew.In3_Cu): board.SetLayerType(_l, pcbnew.LT_SIGNAL)
for _l in (pcbnew.In1_Cu, pcbnew.In4_Cu): board.SetLayerType(_l, pcbnew.LT_POWER)

netobj = {}
for n in nets:
    ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); netobj[n] = ni

def load(fpid):
    lib, name = fpid.split(':', 1)
    f = pcbnew.FootprintLoad(LIBDIRS.get(lib, "/usr/share/kicad/footprints/%s.pretty" % lib), name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f

FP = {}
for ref, (r, lib, fpid, sheet, pins) in PARTS.items():
    f = load(fpid)
    f.SetReference(ref); f.SetValue(VAL.get(ref, ""))
    if ref in paths: f.SetPath(pcbnew.KIID_PATH(paths[ref]))
    f.SetProperty("Sheetname", sheet) if hasattr(f, "SetProperty") else None
    for pad in f.Pads():
        n = pin_net.get((ref, pad.GetNumber()))
        if n and not n.startswith("unconnected-"): pad.SetNet(netobj[n])
    board.Add(f); FP[ref] = f
    f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    f.Reference().SetTextThickness(mm(0.12))
    f.Value().SetVisible(False)
    if re.match(r"(R|C|RN)\d", ref) and not fpid.split(":")[1].startswith(("CP_Elec", "R_2512")):
        f.Reference().SetLayer(pcbnew.F_Fab)      # passives: designator on the assembly layer, keeps the silk clean

# ---------------------------------------------------------------- outline (rounded rectangle)
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(layer); s.SetWidth(mm(w)); board.Add(s)
def arc(c, start, ang, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(*c)); s.SetStart(P(*start)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
    s.SetLayer(layer); s.SetWidth(mm(w)); board.Add(s)
R = 4.0
seg((R, 0), (W - R, 0)); seg((W, R), (W, H - R)); seg((W - R, H), (R, H)); seg((0, H - R), (0, R))
arc((W - R, R), (W - R, 0), 90); arc((W - R, H - R), (W, H - R), 90)
arc((R, H - R), (R, H), 90); arc((R, R), (0, R), 90)

# mounting holes M3 (not in the schematic: mechanical only)
HOLES = [(4.5, 4.5), (W - 4.5, 4.5), (4.5, H - 4.5), (W - 4.5, H - 4.5), (W / 2 + 2, H / 2 - 12)]
for i, (x, y) in enumerate(HOLES):
    f = load("MountingHole:MountingHole_3.2mm_M3_Pad_Via"); f.SetReference("H%d" % (i + 1))
    f.SetPosition(P(x, y)); f.Value().SetVisible(False); f.Reference().SetVisible(False)
    for pad in f.Pads(): pad.SetNet(netobj["GND"])
    board.Add(f); FP["H%d" % (i + 1)] = f

# ---------------------------------------------------------------- floorplan
REG = {   # x0, y0, x1, y1 (board mm)
    "Input protection": (0, 0, 44, 80),
    "Telemetry and control": (0, 80, 44, H),
    "Jetson-1 19 V buck-boost (LM5177)": (44, 0, 94, 72),
    "Jetson-2 19 V buck-boost (LM5177)": (94, 0, 144, 72),
    "AUX1": (44, 72, 94, 116), "AUX2": (94, 72, 144, 116),
    "12 V display rail (LM5145)": (144, 0, 182, 54),
    "12 V sensor rail (LM5145)": (144, 54, 182, 114),
    "5.1 V rail (TPS54560B)": (144, 114, 182, H),
}
# eFuse channel slots: (x0,y0,x1,y1, terminal position/rotation)
BOT = ["24V1", "AUX1", "24V2", "AUX2", "FAN"]
SLOT = {}
for i, ch in enumerate(BOT):        # XT30 rotated 180: mating face down, pin 2 is 5 mm to the left of pin 1
    x0 = 44 + i * 20; SLOT[ch] = (x0, 116, x0 + 20, H, (x0 + 10 + 2.5, H - 8.6, 180))
COMMON_POS = {"J791": (W - 8.6, 27 - 2.5, 270), "J792": (W - 8.6, 84 - 2.5, 270), "J793": (W - 8.6, 135 - 2.5, 270)}
A = {}   # anchors: ref -> (x, y, rot)
A.update({"J101": (10, 16, 0), "J102": (10, 38, 0), "D101": (24, 8, 0), "C101": (32, 8, 0),
          "Q101": (22, 22, 0), "U101": (22, 31, 0), "R101": (31, 23, 90), "R102": (36, 23, 90),
          "Q102": (22, 50, 0), "D102": (38, 50, 90), "U102": (34, 34, 0),
          "C105": (11, 71, 0), "C106": (26, 71, 0)})
A.update({"J801": (5, 97, 270), "J802": (5, 140, 270), "U801": (26, 88, 0), "L801": (37, 88, 0),
          "U803": (21, 104, 0), "U804": (13, 124, 0), "U805": (24, 124, 0), "U806": (35, 124, 0)})
for k, (dx, n) in enumerate([(0, 2), (50, 3)]):
    b = 44 + dx
    A.update({"J%d01" % n: (b + 25 - 2.5, 8.6, 0), "L%d01" % n: (b + 25, 34, 0),
              "Q%d01" % n: (b + 7, 26, 90), "Q%d02" % n: (b + 7, 38, 90),
              "Q%d03" % n: (b + 43, 26, 90), "Q%d04" % n: (b + 43, 38, 90),
              "U%d01" % n: (b + 25, 56, 0), "R%d10" % n: (b + 14, 15, 0), "R%d11" % n: (b + 37, 15, 0)})
for b, n in [(44, 9), (94, 95)]:
    pre = "%d" % n if n == 95 else "90"
    A.update({"L%s1" % pre: (b + 25, 88, 0), "U%s1" % pre: (b + 25, 105, 0),
              "Q%s1" % pre: (b + 9, 82, 90), "Q%s2" % pre: (b + 9, 93, 90),
              "Q%s3" % pre: (b + 41, 82, 90), "Q%s4" % pre: (b + 41, 93, 90)})
A.update({"L401": (165, 24, 0), "Q401": (151, 17, 90), "Q402": (151, 29, 90), "U401": (163, 44, 0),
          "R410": (176, 46, 90),
          "L501": (165, 80, 0), "Q501": (151, 73, 90), "Q502": (151, 85, 90), "U501": (163, 100, 0),
          "R510": (176, 102, 90),
          "U601": (155, 128, 0), "L601": (168, 124, 0), "D602": (156, 120, 0), "R607": (176, 136, 90)})
EF = {}  # channel -> eFuse U ref
for ref, p in PARTS.items():
    if 'TPS16630' in p[1]:
        ch = p[4]['17'][0].replace('OUT_', ''); EF[ch] = ref
for ch, u in EF.items():
    x0, y0, x1, y1, (tx, ty, tr) = SLOT[ch]
    j = [r for r, p in PARTS.items() if r.startswith('J') and p[4].get('1', ('',))[0] == 'OUT_' + ch][0]
    A[j] = (tx, ty, tr)
    A[u] = ((x0 + x1) / 2, y0 + 10, 0)
A.update(COMMON_POS)
INA = {"U810": "R101", "U811": "R211", "U812": "R311", "U813": "R410", "U814": "R510", "U815": "R607"}
INA_C = {"U81%d" % i: "C81%d" % (i + 1) for i in range(6)}

# region for every part
GLOBAL = {"GND", "+3V3", "VBUS", "I2C_SDA", "I2C_SCL", "INA_ALERT"}
def sheet_region(ref):
    s = PARTS[ref][3]
    if s.startswith("AUX"):
        num = int(re.sub(r'\D', '', ref)); return "AUX2" if num % 100 >= 50 else "AUX1"
    return s
CH_OF = {}
for ch, u in EF.items():
    un = {v[0] for k, v in PARTS[u][4].items() if k not in ("1", "2", "5")} - GLOBAL - {"GND", "NC"}
    for ref, p in PARTS.items():
        if p[3].startswith("Outputs") and (ref == u or un & {v[0] for v in p[4].values()}
                                                or int(re.sub(r"\D", "", ref)) // 10 == int(u[1:]) // 10):
            CH_OF[ref] = ch
def region(ref):
    if ref in CH_OF: return SLOT[CH_OF[ref]][:4]
    for u, c in INA_C.items():
        if ref in (u, c): return None          # placed next to shunt below
    return REG[sheet_region(ref)]

# ---------------------------------------------------------------- placement helpers
occ = []
CUR_GAP = 0.35
CTRL = {'U201', 'U301', 'U401', 'U501', 'U901', 'U951'}
RING = float(__import__('os').environ.get('RING', 1.0)); DENSE_GAP = float(__import__('os').environ.get('DGAP', 0.5))
DENSE = {'Jetson-1 19 V buck-boost (LM5177)', 'Jetson-2 19 V buck-boost (LM5177)', 'AUX1', 'AUX2', '12 V display rail (LM5145)', '12 V sensor rail (LM5145)'}
def bbox(f):
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
    return (bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX, bb.GetBottom() / 1e6 - OY)
def put(ref, x, y, rot):
    f = FP[ref]; f.SetOrientationDegrees(rot); f.SetPosition(P(x, y))
def free(b, reg, gap=None):
    gap = CUR_GAP if gap is None else gap
    x0, y0, x1, y1 = b
    if x0 < 0.6 or y0 < 0.6 or x1 > W - 0.6 or y1 > H - 0.6: return False
    if reg and (x0 < reg[0] - 0.01 or y0 < reg[1] - 0.01 or x1 > reg[2] + 0.01 or y1 > reg[3] + 0.01): return False
    for o in occ:
        if x0 < o[2] + gap and x1 > o[0] - gap and y0 < o[3] + gap and y1 > o[1] - gap: return False
    return True
for (x, y) in HOLES: occ.append((x - 3.6, y - 3.6, x + 3.6, y + 3.6))
for ref, (x, y, r) in A.items():
    put(ref, x, y, r); b = bbox(FP[ref]); occ.append(b)
placed = dict((r, (x, y)) for r, (x, y, _) in A.items())

def target(ref):
    own = region(ref); pts = []
    sheet = PARTS[ref][3]
    for k, (n, t) in PARTS[ref][4].items():
        if n == "GND" or n == "NC": continue
        full = n if n in nets else next((m for m in nets if m.endswith('/' + n)), None)
        if not full: continue
        for r2, _ in nets[full]:
            if r2 == ref or r2 not in placed: continue
            if n in GLOBAL and (PARTS[r2][3] != sheet or (ref in CH_OF) != (r2 in CH_OF) or CH_OF.get(ref) != CH_OF.get(r2)):
                continue
            w = 0.3 if n in GLOBAL else 1.0
            pts.append((placed[r2][0], placed[r2][1], w))
    if pts:
        sw = sum(p[2] for p in pts)
        tx, ty = sum(p[0] * p[2] for p in pts) / sw, sum(p[1] * p[2] for p in pts) / sw
        if own:
            tx = min(max(tx, own[0] + 1), own[2] - 1); ty = min(max(ty, own[1] + 1), own[3] - 1)
        return tx, ty
    return ((own[0] + own[2]) / 2, (own[1] + own[3]) / 2) if own else (W / 2, H / 2)

def place_near(ref, tx, ty, reg, rots=(0, 90)):
    f = FP[ref]
    for rad in [i * 0.5 for i in range(0, 160)]:
        n = max(1, int(2 * math.pi * rad / 0.5))
        cands = [(tx + rad * math.cos(2 * math.pi * i / n), ty + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for (x, y) in cands:
            for r in rots:
                put(ref, round(x * 4) / 4, round(y * 4) / 4, r)
                b = bbox(f)
                if free(b, reg):
                    occ.append(b); placed[ref] = (x, y); return True
    print("COULD NOT PLACE", ref); return False

# INA238 + its decoupling cap beside its shunt
for u, sh in INA.items():
    sx, sy = placed[sh]
    reg = (sx - 14, sy - 14, sx + 14, sy + 14)
    place_near(u, sx, sy, reg); place_near(INA_C[u], placed[u][0], placed[u][1], reg)

rest = [r for r in PARTS if r not in placed]
def area(r):
    b = bbox(FP[r]); return (b[2] - b[0]) * (b[3] - b[1])
# big parts first, then by connectivity to already-placed parts
rest.sort(key=lambda r: -area(r))
big = [r for r in rest if area(r) > 30]; small = [r for r in rest if area(r) <= 30]
for r in big:
    tx, ty = target(r); place_near(r, tx, ty, region(r))
pending = small[:]
while pending:
    pending.sort(key=lambda r: -sum(1 for k, (n, t) in PARTS[r][4].items() if n not in GLOBAL and n != 'GND'
                                     for m in [n] if any(r2 in placed for r2, _ in nets.get(n, nets.get(next((x for x in nets if x.endswith('/' + n)), ''), [])))))
    ctrl = [p for p in pending if p in CTRL or (p.startswith('U') and float(__import__('os').environ.get('URING', 0.0)) > 0)]
    r = ctrl[0] if ctrl else pending[0]; pending.remove(r)
    CUR_GAP = DENSE_GAP if (r not in CH_OF and sheet_region(r) in DENSE) else float(__import__('os').environ.get('OGAP', 0.35))
    tx, ty = target(r)
    if place_near(r, tx, ty, region(r)) and (r in CTRL or r.startswith('U')):
        rg = RING if r in CTRL else float(__import__('os').environ.get('URING', 0.0))
        bx = bbox(FP[r]); occ.append((bx[0] - rg, bx[1] - rg, bx[2] + rg, bx[3] + rg))
CUR_GAP = 0.35

# ---------------------------------------------------------------- silkscreen
def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, rot=0, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * (0.2 if bold else 0.14)))
    t.SetTextAngleDegrees(rot); board.Add(t)
LABEL = {"24V1": "24V-1 6A", "24V2": "24V-2 6A", "AUX1": "AUX-1 5-24V", "AUX2": "AUX-2 5-24V", "FAN": "FAN 12V"}
json.dump({"slots": {k: v[:4] for k, v in SLOT.items()}, "label": LABEL, "common": COMMON_POS, "regions": REG,
           "anchors": A, "W": W, "H": H, "OX": OX, "OY": OY}, open('/tmp/floor.json', 'w'))
board.Save(PCB)
print("placed", len(placed), "of", len(PARTS))
