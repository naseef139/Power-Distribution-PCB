"""Wiring + mounting models for the assembly views (all in the board STEP's coordinates, mm).
Page coords (x right, y down) -> STEP: X = x, Y = -y. Board top Z = 1.6, bottom Z = 0.
Writes mechanical/assembly_*.step and mechanical/power_board_full_assembly.step."""
import json, math, os
import cadquery as cq
OUT = "/mnt/user-data/outputs/Power-PCB/mechanical/"
C = json.load(open("/tmp/conns.json")); FAN = json.load(open("/tmp/fan.json"))
TOP, BOT = 1.6, 0.0
RED, BLACK, YEL, STEEL, COPPER = (0.80, 0.08, 0.08), (0.06, 0.06, 0.07), (0.95, 0.72, 0.10), (0.72, 0.74, 0.77), (0.80, 0.50, 0.25)
V = lambda x, y, z: cq.Vector(x, -y, z)

def tube(pts, dia):
    """Swept round wire through page-coordinate points (x, y, z)."""
    vs = [V(*p) for p in pts]
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline(vs)]) if len(vs) > 2 else cq.Wire.assembleEdges([cq.Edge.makeLine(vs[0], vs[1])])
    t = (vs[1] - vs[0]).normalized()
    ref = cq.Vector(0, 0, 1) if abs(t.z) < 0.9 else cq.Vector(1, 0, 0)
    xd = t.cross(ref).normalized()
    pl = cq.Plane(origin=vs[0], xDir=xd, normal=t)
    return cq.Workplane(pl).circle(dia / 2).sweep(cq.Workplane("XY").add(path), transition="round")

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), centered=False).translate((min(x0, x1), -max(y0, y1), min(z0, z1)))

def cyl(x, y, z0, h, d, hole=0):
    w = cq.Workplane("XY").circle(d / 2)
    if hole: w = w.circle(hole / 2)
    return w.extrude(h).translate((x, -y, z0))

def hexprism(x, y, z0, h, af, hole=0):
    w = cq.Workplane("XY").polygon(6, af / math.cos(math.pi / 6))
    if hole: w = w.circle(hole / 2)
    return w.extrude(h).translate((x, -y, z0))

parts = {}   # group -> list of (shape, colour)
def add(group, shape, col): parts.setdefault(group, []).append((shape, col))

# ------------------------------------------------------------------ chassis plate + bottom standoffs (step 1)
xs = [C[h]["pos"][0] for h in ("H1", "H2", "H3", "H4")]; ys = [C[h]["pos"][1] for h in ("H1", "H2", "H3", "H4")]
add("chassis", box(min(xs) - 70, max(xs) + 110, min(ys) - 45, max(ys) + 60, -13.0, -10.0), (0.62, 0.64, 0.67))
for h in ("H1", "H2", "H3", "H4", "H5"):
    x, y = C[h]["pos"]
    add("chassis", hexprism(x, y, -10.0, 10.0, 5.5, 3.0), (0.80, 0.68, 0.35))
    add("screws", cyl(x, y, TOP, 2.2, 5.5), STEEL)                       # M3 pan-head screw on top
    add("screws", cyl(x, y, -15.5, 2.5, 5.5), STEEL)                    # screw under the chassis

# ------------------------------------------------------------------ battery lugs, bolts and cables (step 3)
for ref, col, yoff in (("J101", RED, 0), ("J102", BLACK, 0)):
    x, y = C[ref]["pos"]
    add("battery", cyl(x, y, TOP, 1.2, 10.0, 5.3), COPPER)                                  # lug ring
    add("battery", box(x - 14, x - 3, y - 3.8, y + 3.8, TOP, TOP + 1.2), COPPER)             # lug tongue
    barrel = cq.Workplane("YZ").circle(3.6).extrude(12).translate((x - 26, -y, TOP + 2.4))
    add("battery", barrel, col)                                                              # heat-shrink over barrel
    add("battery", hexprism(x, y, TOP + 1.2, 3.5, 8.0), STEEL)                               # bolt head
    add("battery", cyl(x, y, -8.0, 9.6, 5.0), STEEL)                                         # bolt shank
    add("battery", cyl(x, y, -1.0, 1.0, 10.0, 5.3), STEEL)                                   # flat washer
    add("battery", hexprism(x, y, -5.0, 4.0, 8.0, 5.0), STEEL)                               # nut
    yt = (C["J101"]["pos"][1] + C["J102"]["pos"][1]) / 2 + (-4 if ref == "J101" else 4)
    pts = [(x - 26, y, TOP + 2.4), (x - 40, y, TOP + 2.4), (x - 52, (y + yt) / 2, -4.0), (x - 64, yt, -7.0)]
    add("battery", tube(pts, 6.5), col)
# XT90 at the cable ends (battery side, female shrouded)
xb = C["J101"]["pos"][0] - 75; yb = (C["J101"]["pos"][1] + C["J102"]["pos"][1]) / 2
add("battery", box(xb + 11, xb - 11, yb - 10.5, yb + 10.5, -10.0, 0.0), (0.93, 0.78, 0.15))     # XT90 (board-side male)
add("battery", box(xb - 11, xb - 36, yb - 10.5, yb + 10.5, -10.0, 0.0), (0.85, 0.70, 0.12))     # XT90 (battery-side female)
for dy, col in ((-4, RED), (4, BLACK)):
    add("battery", tube([(xb - 36, yb + dy, -5.0), (xb - 60, yb + dy, -5.0), (xb - 80, yb + dy * 2, -6.5)], 6.5), col)

# ------------------------------------------------------------------ output plugs, wires and fuse boxes (step 4)
EDGE = {0: (0, -1), 180: (0, 1), -90: (1, 0), 270: (1, 0)}
def plug_and_wires(ref, gauge, route):
    d = C[ref]; p1 = d["pads"]["1"]; p2 = d["pads"]["2"]
    ox, oy = EDGE[int(round(d["rot"]))]
    cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ex, ey = cx + ox * 8.05, cy + oy * 8.05                    # board edge at the connector
    L = 17.0
    if ox:
        add("outputs", box(ex - 1, ex + L, cy - 5.3, cy + 5.3, TOP + 0.3, TOP + 7.2), YEL)
    else:
        add("outputs", box(cx - 5.3, cx + 5.3, ey - L if oy < 0 else ey + 1, ey + 1 if oy < 0 else ey + L, TOP + 0.3, TOP + 7.2), YEL)
    rx, ry = ex + ox * L, ey + oy * L
    for (px, py), col in ((p1, RED), (p2, BLACK)):
        sx = rx if ox else px; sy = ry if oy else py
        pts = [(sx, sy, TOP + 3.7)] + [(sx + ox * a + (0 if ox else 0), sy + oy * a, TOP + 3.7 + b) for a, b in route]
        add("outputs", tube(pts, gauge), col)
    return rx, ry

for ref in ("J201", "J301"):                        # Jetsons: up and away over the top edge
    plug_and_wires(ref, 3.2, [(12, 0), (28, 6), (40, 22)])
for ref in ("J701", "J711", "J731", "J741"):         # 24 V and AUX: out of the bottom edge and along the chassis
    plug_and_wires(ref, 2.6, [(12, 0), (22, -7), (32, -13.8), (60, -13.8)])
# common ports -> fuse boxes on the chassis, right of the board
fx0 = C["J791"]["pos"][0] + 40
for k, (ref, lab) in enumerate((("J791", "12V-A"), ("J792", "12V-B"), ("J793", "5V"))):
    rx, ry = plug_and_wires(ref, 3.0, [(10, 0), (22, -4), (30, -8)])
    cy = C[ref]["pads"]["1"][1] + 2.5
    add("fuses", box(fx0, fx0 + 46, cy - 16, cy + 16, -10, 2), (0.10, 0.10, 0.11))          # fuse block body
    add("fuses", box(fx0 + 1, fx0 + 45, cy + 12, cy + 15, 2, 3.5), (0.75, 0.55, 0.20))       # GND bus bar
    for i in range(6):
        colf = [(0.9, 0.2, 0.2), (0.2, 0.45, 0.9), (0.95, 0.85, 0.2), (0.1, 0.7, 0.3), (0.95, 0.55, 0.1), (0.75, 0.75, 0.78)][i]
        add("fuses", box(fx0 + 4 + i * 7, fx0 + 9 + i * 7, cy - 9, cy + 4, 2, 8.5), colf)     # blade fuses
    for (pin, col, dy) in (("1", RED, -2.5), ("2", BLACK, 2.5)):
        px, py = C[ref]["pads"][pin]
        add("fuses", tube([(rx + 30, py, TOP - 4.3), (fx0 - 8, py, -2), (fx0 + 1, cy + dy, 0.5)], 3.0), col)

# ------------------------------------------------------------------ fan wire (step 5)
fan_c = FAN["fan_centre_board"]; fcx, fcy = 30 + fan_c[0], 30 + fan_c[1]
rx, ry = plug_and_wires("J721", 1.6, [(8, 0), (14, 8), (14, 30)])
corner = (fcx + 58, fcy + 58, 37.0)
for col, dx in ((RED, -1.2), (BLACK, 1.2)):
    add("fanwire", tube([(rx + dx, ry + 14, 33.7), (rx + dx, ry + 6, 40), (corner[0] - 8 + dx, corner[1] + 8, 40), (corner[0] + dx, corner[1], corner[2])], 1.6), col)

def save(groups, name):
    asm = cq.Assembly(name=name)
    i = 0
    for g in groups:
        for shp, col in parts.get(g, []):
            asm.add(shp, name="%s_%d" % (g, i), color=cq.Color(*col)); i += 1
    asm.save(OUT + name + ".step", "STEP")
    return OUT + name + ".step"
os.makedirs(OUT, exist_ok=True)
for g in ("chassis", "screws", "battery", "outputs", "fuses", "fanwire"):
    save([g], "assembly_" + g)
print("saved groups:", {g: len(v) for g, v in parts.items()})
