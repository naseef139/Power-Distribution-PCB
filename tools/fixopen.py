"""Close short unrouted connections from the DRC report with straight traces where clearance allows."""
import pcbnew, re, json, math, sys
from shapely.geometry import LineString, Point
import neck
PCB = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
mm = pcbnew.FromMM
LAY = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
b = pcbnew.LoadBoard(PCB)
rep = open("/tmp/drc.rpt").read()
idx = neck.Index(b)
added = 0
for it in re.split(r"\n(?=\[)", rep):
    if not it.startswith("[unconnected_items]"): continue
    pts = re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (.*?) \[([^\]]+)\] (?:of \S+ )?on ([\w.]+)", it)
    if len(pts) != 2: continue
    (x1, y1, k1, n1, l1), (x2, y2, k2, n2, l2) = pts
    if "Zone" in (k1, k2): continue
    layers = [LAY[l] for l in {l1, l2} if l in LAY]
    if l1 != l2 and not (l1 in LAY and l2 in LAY): pass
    common = [LAY[l1]] if l1 == l2 and l1 in LAY else []
    if "F.Cu - B.Cu" in it or (l1 == "F.Cu" and l2 == "F.Cu"): common = [pcbnew.F_Cu]
    if not common: continue
    a = (mm(float(x1)), mm(float(y1))); c = (mm(float(x2)), mm(float(y2)))
    if math.dist(a, c) > mm(6): continue
    net = b.FindNet(n1)
    for layer in common:
        for w in (0.4, 0.3, 0.25, 0.2):
            g = LineString([a, c]).buffer(mm(w) / 2)
            if idx.clear(layer, g, n1, mm(0.2)):
                t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*a)); t.SetEnd(pcbnew.VECTOR2I(*c))
                t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net); b.Add(t)
                idx.items[layer].append((g, n1, "trk")); added += 1
                break
        else: continue
        break
print("closed", added)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
pcbnew.WriteDRCReport(b, "/tmp/drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
r = open("/tmp/drc.rpt").read()
print(re.findall(r"\*\* Found \d+ unconnected pads", r), len(re.findall(r"^\[clearance\]", r, re.M)), "clearance")
