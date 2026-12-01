# Manriix AMR power distribution board, rev A (draft)

Open `manriix-power.kicad_pro` in KiCad. The files were written in KiCad 7 format, and KiCad 10 upgrades them the first time you save.

## Sheets
| Page | File | Status |
|---|---|---|
| 1 | manriix-power.kicad_sch | Top level: block overview |
| 2 | input_protection.kicad_sch | Designed: TVS, LM74700-Q1 reverse protection, LM5069-2 hot-swap |
| 3 | jetson1_19v.kicad_sch | Designed: LM5177 19 V / 8 A buck-boost |
| 4 | jetson2_19v.kicad_sch | Designed: same as page 3 |
| 5 | rail_12v_display.kicad_sch | Designed: LM5145 12 V / 10 A (compensation is a first pass) |
| 6 | rail_12v_sensor.kicad_sch | Designed: LM5145 12 V / 12 A (compensation is a first pass) |
| 7 | rail_5v.kicad_sch | Designed: LM76005 5.1 V / 5 A |
| 8 | load_outputs.kicad_sch | Designed: 15 x TPS16630 eFuse load outputs (UV/OV cut-off, switchable) |
| 9 | telemetry.kicad_sch | Designed: always-on 3.3 V (LM5164), USB-C + MCP2221A USB-I2C bridge, 3 x TCA9535, 6 x INA238 |
| 10 | aux_outputs.kicad_sch | Designed: 2 x LM51772 programmable AUX outputs, 3.3-24 V over I2C (compensation is a first pass) |

Connections use net labels. Global labels (VBUS, VOUT_J1, EN_J1, PG_J1, +3V3 and others) link the sheets. Every pin-to-net connection was checked against the intended design with a netlist export: 1469 pins, 0 mismatches; the schematic is complete.

## Open items before layout
1. **LM5177, LM76005, LM51772 and TPS16630 footprints**: TI DCP0038A, RNP0030B, RHA0040 and RGE0024. the U201/U301 footprint field is a placeholder. Import TI's DCP0038A (HTSSOP-38 with PowerPAD) from the LM5177 product page (CAD symbols, footprints & 3D models) or with easyeda2kicad and its LCSC number. Do the same for any part whose stock footprint you want to swap for the LCSC one.
2. **Q102 hot-swap MOSFET**: check its SOA curve. It must handle 100 W for about 5 ms at 29 V (3.4 A). CSD19536KTT is the candidate; confirm the part number and SOA, or pick a D2PAK/TOLL part with a better SOA.
3. **LM5177 compensation** (R206/C202/C203 and R306/C302/C303) is PRELIMINARY. Finalise it with TI's LM5177 design calculator for 250 kHz, 6.8 uH, 3 mOhm RCS and the chosen output caps. Also confirm the boot-diode arrangement in the datasheet.
4. **LCSC / JLCPCB stock**: confirm every part with the JLCPCB Tools plugin, then add the LCSC part number field.
5. Run ERC in KiCad: Inspect → Electrical Rules Checker on the complete schematic.

## Board
`manriix-power.kicad_pcb`: 4 layers (F.Cu signal, In1 GND, In2 mixed, B.Cu signal), 1.6 mm, 2 oz outer and 1 oz inner copper, ENIG. There's no outline or parts yet. Use Tools → Update PCB from Schematic once the footprints are final.

## Documents
- `docs/Power-PCB_Design_Guide.pdf`: full design guide (step log, decisions, calculations, schematics, stackup, floorplan, BOM, open items). The full-size schematic pages are attached at the end.
- `docs/DESIGN_LOG.md`: the same content in Markdown, with images in `docs/img/`
- `manriix-power_schematic.pdf`: every schematic page
- `manriix-power_BOM_draft.csv`: draft BOM (add LCSC numbers here)
