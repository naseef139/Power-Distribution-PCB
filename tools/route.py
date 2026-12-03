"""Planes -> Specctra DSN -> Freerouting -> SES import."""
import pcbnew, subprocess, sys, os, time
PCB = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
W, H, OX, OY = 220.0, 156.0, 30.0, 30.0
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
b.SetCopperLayerCount(6); b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In4_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_SIGNAL); b.SetLayerType(pcbnew.In3_Cu, pcbnew.LT_SIGNAL)

def zone(net, layer, pts, prio=0, name=""):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net))
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(mm(OX + x), mm(OY + y))
    z.SetAssignedPriority(prio); z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if net != "GND" else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if name: z.SetZoneName(name)
    b.Add(z); return z
FULL = [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]
zone("GND", pcbnew.In1_Cu, FULL, name="GND plane")
zone("VBUS", pcbnew.In4_Cu, FULL, name="VBUS plane")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
dsn = "/tmp/fr/board.dsn"; ses = "/tmp/fr/board.ses"
assert pcbnew.ExportSpecctraDSN(b, dsn)
print("DSN exported")
if "--export-only" in sys.argv: sys.exit()
t = time.time()
p = subprocess.run(["xvfb-run", "-a", "java", "-jar", "/tmp/fr/freerouting.jar", "-de", dsn, "-do", ses,
                    "-mp", sys.argv[1] if len(sys.argv) > 1 else "40", "-mt", "1"],
                   capture_output=True, text=True, timeout=9000)
print(p.stdout[-3000:], p.stderr[-2000:], "time %.0fs" % (time.time() - t))
