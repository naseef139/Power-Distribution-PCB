"""Exposed/thermal pads of ICs: solid zone connection (better heat path, no starved-thermal flags);
board min hole 0.2 mm so the footprint thermal vias pass (JLCPCB 4-layer supports 0.2 mm)."""
import pcbnew
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P); n = 0
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetDrillSize().x < pcbnew.FromMM(0.3) and p.GetNetname() in ("GND", "VBUS") or \
           (f.GetReference().startswith("U") and p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH):
            p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL); n += 1
ds = b.GetDesignSettings()
ds.m_MinThroughDrill = pcbnew.FromMM(0.2); ds.m_HoleToHoleMin = pcbnew.FromMM(0.2)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(P); print("pads set solid", n)
