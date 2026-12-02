"""Battery lug area: solid VBAT+ copper disk (both sides) around J101 so a ring lug, washer or nut can only touch VBAT+."""
import pcbnew, math, re, collections
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(P)
fps = {f.GetReference(): f for f in b.GetFootprints()}
c = fps["J101"].GetPosition(); net = b.FindNet("/Input protection/VBAT_IN")
R = mm(7.0)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net); ol = z.Outline(); ol.NewOutline()
    for i in range(48):
        a = 2 * math.pi * i / 48; ol.Append(int(c.x + R * math.cos(a)), int(c.y + R * math.sin(a)))
    z.SetAssignedPriority(250); z.SetLocalClearance(mm(0.4)); z.SetMinThickness(mm(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetZoneName("VBAT+ lug area"); b.Add(z)
def text(s, x, y, size=0.9, rot=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(pcbnew.VECTOR2I(mm(30 + x), mm(30 + y))); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.15)); t.SetTextAngleDegrees(rot); b.Add(t)
text("M5 2.5Nm", 10, 49.5, 0.8)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
pcbnew.WriteDRCReport(b, '/tmp/drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
r = open('/tmp/drc.rpt').read()
print(re.findall(r'\*\* Found .*', r)); print(collections.Counter(re.findall(r'^\[(\w+)\]', r, re.M)))
