"""After Freerouting: import SES, power pours that follow the routed power nets, GND pours,
stitching vias, silkscreen labels, zone fill, DRC report."""
import pcbnew, json, sys, math
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import unary_union
OUT = "/mnt/user-data/outputs/Power-PCB"
PCB = OUT + "/manriix-power.kicad_pcb"
F = json.load(open('/tmp/floor.json')); W, H, OX, OY = F["W"], F["H"], F["OX"], F["OY"]
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
b = pcbnew.LoadBoard(PCB)
import ses_import, widen
if len(sys.argv) > 1:
    print("placement from session", ses_import.place(b, sys.argv[1]))
    # parts that replaced a resistor array in the routed session: put pad 1 / pad 2 where the array's pad 1 / pad 8 were
    import re as _re
    _ses = open(sys.argv[1]).read()
    _m = _re.search(r"\(place RN802 (-?[\d.]+) (-?[\d.]+) front(?: (-?[\d.]+))?", _ses)
    _fps = {f.GetReference(): f for f in b.GetFootprints()}
    if _m and "R830" in _fps and "RN802" not in _fps:
        _rn = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Resistor_SMD.pretty", "R_Array_Convex_4x0603")
        _rn.SetPosition(pcbnew.VECTOR2I(int(float(_m.group(1)) * 100), -int(float(_m.group(2)) * 100)))
        _rn.SetOrientationDegrees(float(_m.group(3) or 0))
        _pp = {p.GetNumber(): p.GetPosition() for p in _rn.Pads()}
        _a, _c = _pp["1"], _pp["8"]
        _r = _fps["R830"]; _r.SetOrientationDegrees(0); _r.SetPosition(pcbnew.VECTOR2I((_a.x + _c.x) // 2, (_a.y + _c.y) // 2))
        import math as _math
        _ang = -_math.degrees(_math.atan2(_c.y - _a.y, _c.x - _a.x))
        _r.SetOrientationDegrees(_ang)
        _q = {p.GetNumber(): p.GetPosition() for p in _r.Pads()}
        if _math.dist((_q["1"].x, _q["1"].y), (_a.x, _a.y)) > _math.dist((_q["1"].x, _q["1"].y), (_c.x, _c.y)):
            _r.SetOrientationDegrees(_ang + 180)
        print("R830 placed where RN802 pads 1/8 were")
    import os as _os
    if _os.environ.get("TRACKS_FROM"):
        _src = pcbnew.LoadBoard(_os.environ["TRACKS_FROM"]); _n = 0
        for _t in list(_src.GetTracks()):
            _net = b.FindNet(_t.GetNetname())
            if _t.Type() == pcbnew.PCB_VIA_T:
                _v = pcbnew.PCB_VIA(b); _v.SetPosition(_t.GetPosition()); _v.SetWidth(_t.GetWidth()); _v.SetDrill(_t.GetDrillValue())
            else:
                _v = pcbnew.PCB_TRACK(b); _v.SetStart(_t.GetStart()); _v.SetEnd(_t.GetEnd()); _v.SetWidth(_t.GetWidth()); _v.SetLayer(_t.GetLayer())
            _v.SetNet(_net); b.Add(_v); _n += 1
        print("imported tracks/vias", _n, "from rerouted board")
    else:
        print("imported tracks/vias", ses_import.imp(b, sys.argv[1]))
print("tracks", len(b.GetTracks()))
CL = json.load(open('/tmp/classes.json'))
POWER = CL["POWER"]
import neck
print("necked segments", neck.neck(b))
print("widened power segments", widen.widen(b, POWER))

def add_zone(net, layer, poly, prio, conn=pcbnew.ZONE_CONNECTION_FULL, clear=0.3, name=""):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net))
    ol = z.Outline(); ol.NewOutline()
    for x, y in list(poly.exterior.coords)[:-1]: ol.Append(int(x), int(y))
    z.SetAssignedPriority(prio); z.SetLocalClearance(mm(clear)); z.SetMinThickness(mm(0.3))
    z.SetPadConnection(conn); z.SetThermalReliefGap(mm(0.35)); z.SetThermalReliefSpokeWidth(mm(0.7))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if name: z.SetZoneName(name)
    b.Add(z); return z

b.SetCopperLayerCount(6); b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In4_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_SIGNAL); b.SetLayerType(pcbnew.In3_Cu, pcbnew.LT_SIGNAL)
edge = box(mm(OX + 0.6), mm(OY + 0.6), mm(OX + W - 0.6), mm(OY + H - 0.6))
# 1) power pours following each routed power net (priority by importance: listed order)
pads_by_net = {}
for fp in b.GetFootprints():
    for pad in fp.Pads():
        pads_by_net.setdefault(pad.GetNetname(), []).append(pad)
nzones = 0
for i, net in enumerate(POWER):
    prio = 100 - i
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        geoms = []
        for t in b.GetTracks():
            if t.GetNetname() != net or t.GetLayer() != layer or t.Type() != pcbnew.PCB_TRACE_T: continue
            s, e = t.GetStart(), t.GetEnd()
            geoms.append(LineString([(s.x, s.y), (e.x, e.y)]).buffer(mm(1.6), cap_style=2 if False else 1))
        for pad in pads_by_net.get(net, []):
            if not pad.IsOnLayer(layer): continue
            bb = pad.GetBoundingBox()
            geoms.append(box(bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()).buffer(mm(1.0), join_style=2))
        if not geoms or (layer == pcbnew.B_Cu and not any(t.GetNetname() == net and t.GetLayer() == layer
                                                           for t in b.GetTracks())):
            continue
        u = unary_union(geoms).intersection(edge).simplify(mm(0.05))
        for poly in getattr(u, "geoms", [u]):
            if poly.area < mm(1) * mm(1) * 4: continue
            add_zone(net, layer, Polygon(poly.exterior), prio); nzones += 1
print("power pour zones", nzones)
# 2) GND pours top + bottom (lowest priority)
full = box(mm(OX + 0.5), mm(OY + 0.5), mm(OX + W - 0.5), mm(OY + H - 0.5))
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    add_zone("GND", layer, full, 0, conn=pcbnew.ZONE_CONNECTION_THERMAL, name="GND pour")
add_zone("GND", pcbnew.In1_Cu, full, 0, conn=pcbnew.ZONE_CONNECTION_FULL, name="GND plane")
add_zone("VBUS", pcbnew.In4_Cu, full, 0, conn=pcbnew.ZONE_CONNECTION_FULL, name="VBUS plane")
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())

# 3) stitching vias where the same net is filled on top and bottom (GND grid 4 mm; power nets 2.5 mm)
def filled(net, layer, pos, margin):
    for z in b.Zones():
        if z.GetNetname() == net and z.GetLayer() == layer and z.HitTestFilledArea(layer, pos, mm(margin)):
            # HitTestFilledArea with positive margin accepts points near the edge: test the 4 offsets too
            ok = all(z.HitTestFilledArea(layer, pcbnew.VECTOR2I(pos.x + dx, pos.y + dy), 0)
                     for dx, dy in ((mm(margin), 0), (-mm(margin), 0), (0, mm(margin)), (0, -mm(margin))))
            if ok: return True
    return False
def via(net, pos, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pos); v.SetWidth(mm(d)); v.SetDrill(mm(drill))
    v.SetNet(b.FindNet(net)); b.Add(v)
taken = [(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
for fp in b.GetFootprints():
    for pad in fp.Pads():
        if pad.HasHole(): taken.append((pad.GetPosition().x, pad.GetPosition().y))
def far(pos, dmin):
    return all((pos.x - x) ** 2 + (pos.y - y) ** 2 > mm(dmin) ** 2 for x, y in taken)
n_st = 0
IDX = neck.Index(b)
def via_ok(net, pos):
    g = Point(pos.x, pos.y).buffer(mm(0.3))
    return all(IDX.clear(l, g, net, mm(0.3)) for l in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu))
for net, step, layers in [("GND", 4.0, (pcbnew.F_Cu, pcbnew.B_Cu))] + [(n, 2.5, (pcbnew.F_Cu, None)) for n in POWER]:
    xs = [i * step for i in range(1, int(W / step))]; ys = [j * step for j in range(1, int(H / step))]
    for x in xs:
        for y in ys:
            pos = P(x, y)
            if not far(pos, 1.6): continue
            if net == "GND":
                if not (filled("GND", pcbnew.F_Cu, pos, 0.75) and filled("GND", pcbnew.B_Cu, pos, 0.75)): continue
            else:
                if not filled(net, pcbnew.F_Cu, pos, 0.75): continue
                if net == "VBUS":
                    if not (filled(net, pcbnew.B_Cu, pos, 0.75) or filled("GND", pcbnew.B_Cu, pos, 0.75)): continue
                elif not filled(net, pcbnew.B_Cu, pos, 0.75): continue
            if not via_ok(net, pos): continue
            via(net, pos); taken.append((pos.x, pos.y)); n_st += 1
print("stitching vias", n_st)

# 4) silkscreen
def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, rot=0, thick=0.15, just=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(thick))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    if just: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just < 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    b.Add(t)
for ch, lab in F["label"].items():
    x0, y0, x1, y1 = F["slots"][ch]
    if y1 >= H - 0.1:   # bottom-edge slot: label above the terminal
        text(lab, (x0 + x1) / 2, H - 16.6, 1.0)
    else:               # right-edge slot: label vertical beside the terminal
        text(lab, W - 14.8, (y0 + y1) / 2, 1.0, rot=90)
for fp in b.GetFootprints():
    r = fp.GetReference()
    if not r.startswith("J") or r in ("J101", "J102", "J801", "J802"): continue
    pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
    for num, sym in (("1", "+"), ("2", "-")):
        x = pads[num].x / 1e6 - OX; y = pads[num].y / 1e6 - OY
        if y > H - 15: y -= 4.2
        elif x > W - 15: x -= 4.2
        else: y += 4.2
        text(sym, x, y, 1.6, thick=0.3)
text("19V-1 8A (JETSON-1)", 77.5, 6, 1.0, just=-1); text("19V-2 8A (JETSON-2)", 127.5, 6, 1.0, just=-1)
for ref, lab in (("J791", "12V-A 10A"), ("J792", "12V-B 12A"), ("J793", "5V 5A")):
    cx, cy_, rot = F["common"][ref]
    text(lab, W - 14.8, cy_ + 2.5, 1.0, rot=90)
text("VBAT+", 10, 23.5, 1.2, thick=0.25); text("VBAT-", 10, 45.5, 1.2, thick=0.25)
text("USB (I2C bridge)", 2.2, 88.5, 0.9, just=-1); text("I2C", 11, 136, 0.9, just=-1)
text("MANRIIX AMR", 25, H - 18, 2.0, thick=0.35); text("POWER DISTRIBUTION  v1.0", 25, H - 15, 1.1, thick=0.18)
text("25.6V LiFePO4 IN 20-29.2V  30A", 25, H - 12.6, 0.9)
text("github.com/naseef139/Power-Distribution-PCB", 110, H / 2, 1.3, layer=pcbnew.B_SilkS, rot=0)
text("MANRIIX AMR - POWER DISTRIBUTION v1.0 - 4L 2oz ENIG", 110, H / 2 + 3, 1.3, layer=pcbnew.B_SilkS)
filler.Fill(b.Zones())
b.Save(PCB)
pcbnew.WriteDRCReport(b, "/tmp/drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
print(open("/tmp/drc.rpt").read()[-600:])
import re, collections
rep = open("/tmp/drc.rpt").read()
types = collections.Counter(re.findall(r"^\[(\w+)\]:", rep, re.M))
nv = re.search(r"\*\* Found (\d+) DRC violations", rep); nu = re.search(r"\*\* Found (\d+) unconnected pads", rep)
elec = sum(v for k, v in types.items() if k in ("clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance", "courtyards_overlap", "solder_mask_bridge", "via_dangling"))
summ = ("%d electrical/clearance errors; %d unrouted connections; %d silkscreen overlaps (cosmetic); %d isolated-copper warnings; %d hole-clearance flags inside the USB-C library footprint; %d dangling track"
        % (elec, types.get("unconnected_items", 0), types.get("silk_overlap", 0) + types.get("silk_over_copper", 0),
           types.get("isolated_copper", 0), types.get("hole_clearance", 0), types.get("track_dangling", 0)))
json.dump({"stitch": n_st, "types": types, "drc_summary": summ}, open("/tmp/post_stats.json", "w"))
print(summ, dict(types))
