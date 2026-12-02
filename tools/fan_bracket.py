"""120 mm fan bracket for the power board: STEP (in the board's STEP coordinates), STL (print), DXF (laser-cut).
Board coordinates: KiCad mm, origin = board top-left, y down. STEP: X = 30 + x, Y = -(30 + y), board top at Z = 1.6."""
import cadquery as cq, json, math, os
OUT = "/mnt/user-data/outputs/Power-PCB/mechanical/"
os.makedirs(OUT, exist_ok=True)
HOLES = [(4.5, 4.5), (191.5, 4.5), (4.5, 151.5), (191.5, 151.5)]   # board corner holes H1-H4 (M3)
FAN_C = (113.0, 63.0)        # fan centre over the converter area
FAN = 120.0; FAN_PITCH = 105.0; FAN_T = 25.0
STANDOFF = 20.0              # M3 x 20 mm hex standoff, clears the tallest part (10.5 mm capacitors) by about 8 mm
PLATE_T = 3.0
BOARD_TOP = 1.6
S = lambda x, y: (30.0 + x, -(30.0 + y))        # board -> STEP XY

def plate2d():
    cx, cy = S(*FAN_C)
    ring = cq.Workplane("XY").center(cx, cy).rect(FAN + 4, FAN + 4).extrude(PLATE_T)
    ring = ring.edges("|Z").fillet(6)
    arms = None
    for hx, hy in HOLES:
        px, py = S(hx, hy)
        # nearest fan-ring corner
        qx = cx + math.copysign(FAN / 2 - 4, px - cx); qy = cy + math.copysign(FAN / 2 - 4, py - cy)
        L = math.hypot(qx - px, qy - py); ang = math.degrees(math.atan2(qy - py, qx - px))
        arm = (cq.Workplane("XY").center((px + qx) / 2, (py + qy) / 2).transformed(rotate=(0, 0, ang))
               .slot2D(L + 12, 12).extrude(PLATE_T))
        arms = arm if arms is None else arms.union(arm)
    p = ring.union(arms)
    # fan opening + fan screw holes + corner holes
    p = p.cut(cq.Workplane("XY").center(cx, cy).circle(116 / 2).extrude(PLATE_T))
    for dx in (-FAN_PITCH / 2, FAN_PITCH / 2):
        for dy in (-FAN_PITCH / 2, FAN_PITCH / 2):
            p = p.cut(cq.Workplane("XY").center(cx + dx, cy + dy).circle(4.4 / 2).extrude(PLATE_T))
    for hx, hy in HOLES:
        px, py = S(hx, hy)
        p = p.cut(cq.Workplane("XY").center(px, py).circle(3.4 / 2).extrude(PLATE_T))
    # finger guard: 3 concentric rings + 4 spokes inside the opening (keeps cables and fingers out)
    guard = None
    for r in (20, 36, 52):
        g = cq.Workplane("XY").center(cx, cy).circle(r + 1.2).circle(r - 1.2).extrude(1.6)
        guard = g if guard is None else guard.union(g)
    for a in (45, 135):
        guard = guard.union(cq.Workplane("XY").center(cx, cy).transformed(rotate=(0, 0, a)).rect(116, 2.4).extrude(1.6))
    guard = guard.intersect(cq.Workplane("XY").center(cx, cy).circle(116 / 2 + 0.5).extrude(1.6))
    return p.union(guard)

EXPLODE = float(os.environ.get("EXPLODE", "0"))
z0 = BOARD_TOP + STANDOFF + EXPLODE
plate = plate2d().translate((0, 0, z0))

def fan_model():
    cx, cy = S(*FAN_C)
    frame = (cq.Workplane("XY").center(cx, cy).rect(FAN, FAN).extrude(FAN_T).edges("|Z").fillet(5)
             .cut(cq.Workplane("XY").center(cx, cy).circle(116 / 2).extrude(FAN_T)))
    for dx in (-FAN_PITCH / 2, FAN_PITCH / 2):
        for dy in (-FAN_PITCH / 2, FAN_PITCH / 2):
            frame = frame.cut(cq.Workplane("XY").center(cx + dx, cy + dy).circle(2.2).extrude(FAN_T))
    hub = cq.Workplane("XY").center(cx, cy).circle(20).extrude(FAN_T - 2).translate((0, 0, 1))
    blades = None
    for i in range(7):
        bl = (cq.Workplane("XY").center(cx, cy).transformed(rotate=(0, 0, i * 360 / 7))
              .center(38, 0).rect(36, 14).extrude(2).rotate((0, 0, 0), (1, 0, 0), 0)
              .translate((0, 0, FAN_T / 2 - 1)))
        blades = bl if blades is None else blades.union(bl)
    e = EXPLODE * 0.8
    return frame.translate((0, 0, z0 + PLATE_T + e)), hub.translate((0, 0, z0 + PLATE_T + e)), blades.translate((0, 0, z0 + PLATE_T + e))

def standoff(hx, hy):
    px, py = S(hx, hy)
    return (cq.Workplane("XY").center(px, py).polygon(6, 5.5 / math.cos(math.pi / 6)).extrude(STANDOFF)
            .cut(cq.Workplane("XY").center(px, py).circle(1.25).extrude(STANDOFF)).translate((0, 0, BOARD_TOP)))

frame, hub, blades = fan_model()
asm = cq.Assembly(name="cooling")
asm.add(plate, name="fan_bracket", color=cq.Color(0.83, 0.84, 0.86))
asm.add(frame, name="fan_120mm_frame", color=cq.Color(0.20, 0.21, 0.23))
asm.add(hub, name="fan_hub", color=cq.Color(0.30, 0.31, 0.33))
asm.add(blades, name="fan_blades", color=cq.Color(0.26, 0.27, 0.29))
for i, (hx, hy) in enumerate(HOLES):
    asm.add(standoff(hx, hy), name="standoff_M3x20_%d" % (i + 1), color=cq.Color(0.80, 0.68, 0.35))
asm.save(OUT + ("fan_bracket_assembly.step" if not EXPLODE else "fan_bracket_exploded.step"), "STEP")
if EXPLODE: raise SystemExit
# printable / cuttable bracket on its own, lying flat at Z = 0
flat = plate2d()
cq.exporters.export(flat, OUT + "fan_bracket_120mm.step")
cq.exporters.export(flat, OUT + "fan_bracket_120mm.stl", tolerance=0.05, angularTolerance=0.1)
cq.exporters.export(flat.section(1.0), OUT + "fan_bracket_120mm_outline.dxf")
bb = flat.val().BoundingBox()
json.dump({"fan_centre_board": FAN_C, "standoff": STANDOFF, "plate_top": z0 + PLATE_T, "fan_top": z0 + PLATE_T + FAN_T,
           "bracket_size": [round(bb.xlen, 1), round(bb.ylen, 1), PLATE_T]}, open("/tmp/fan.json", "w"))
print(open("/tmp/fan.json").read())
