# Manriix AMR power distribution board, rev A

![3D model](docs/img/pcb3d_iso2.png)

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
| 7 | rail_5v.kicad_sch | Designed: TPS54560B 5.1 V / 5 A (TI 5 V example values) |
| 8 | load_outputs.kicad_sch | Outputs: 3 common rail ports (12V-A, 12V-B, 5V) for external fuse boxes + 5 TPS16630 eFuse ports (24V-1, 24V-2, FAN, AUX-1, AUX-2); all XT30 |
| 9 | telemetry.kicad_sch | Designed: always-on 3.3 V (LM5164), USB-C + MCP2221A USB-I2C bridge, 3 x TCA9535, 6 x INA238 |
| 10 | aux_outputs.kicad_sch | Designed: 2 x LM51772 programmable AUX outputs, 3.3-24 V over I2C (compensation is a first pass) |

Connections use net labels. Global labels (VBUS, VOUT_J1, EN_J1, PG_J1, +3V3 and others) link the sheets. Every pin-to-net connection was checked against the intended design with a netlist export: 1469 pins, 0 mismatches; the schematic is complete.

## Libraries
- `manriix.kicad_sym` + `sym-lib-table`: the project's custom symbols (LM5069, LM5177, LM5145, LM51772, TPS16630, INA238, USBLC6, MOSFETs)
- `manriix.pretty` + `fp-lib-table`: footprints built from TI land patterns: LM5177 DCP0038A (HTSSOP-38, 2.9x4.7 mm pad) and LM51772 RHA0040P (VQFN-40, 3.3 mm pad)

## Verification status
- Scripted electrical rule check: 0 violations (8 rules), and every symbol pin has a pad on its footprint. See guide section 10.
- Hot-swap FET SOA, LM5145 loop (70 deg phase margin, 47 deg worst case), TPS54560B (TI example) and LM5164 parts: checked.
- Still open: LM5177 / LM51772 loop check at bring-up; a hand review of the autorouted layout before ordering (see guide section 8).

## Outputs (all XT30, female on the board)
| Port | Edge | From | Max | Protection on the board |
|---|---|---|---|---|
| 19V-1, 19V-2 | top | Jetson LM5177 rails | 8 A | converter limit + INA238 (add a 10 A inline fuse per Jetson cable) |
| 12V-A | right | 12 V display rail | 10 A | converter limit + INA238 -> external fuse box |
| 12V-B | right | 12 V sensor rail | 12 A | converter limit + INA238 -> external fuse box |
| 5V | right | 5.1 V rail | 5 A | converter limit + INA238 -> external fuse box |
| 24V-1, 24V-2 | bottom | battery bus | 6 A | TPS16630 eFuse, switchable |
| AUX-1, AUX-2 | bottom | LM51772, 5-24 V | 5 A | TPS16630 eFuse, OFF at power-up |
| FAN | bottom | 12 V | 1 A | TPS16630 eFuse, ON at power-up, switched by tools/fan_control.py |

## Board
`manriix-power.kicad_pcb`: 196.1 x 156.1 mm, 6 layers (F.Cu, In1, In2, In3, In4, B.Cu), 1.6 mm, 2 oz outer / 1 oz inner, ENIG, **black solder mask / white silkscreen**, 11 M3 mounting holes. All 345 assembled parts are on the top side. It's placed and routed. Every output is an AMASS XT30 socket; pin 1 (+) is marked on the silkscreen.

The layout is generated from the schematic by scripts (`tools/` folder): `build_pcb.py` (outline, floorplan, placement), `fanout.py` (GND/VBUS plane vias), `route.py` (DSN export for Freerouting), `post.py` (power pours, stitching vias, silkscreen, DRC). Re-run them after a schematic change, or edit the board by hand in KiCad.

## 3D model
`manriix-power_3D.step`: the assembled board as a STEP solid (all 343 parts), for FreeCAD / Fusion 360 / SolidWorks / Onshape. The XAL inductors, USB-C socket and three TI QFNs are simple bodies at datasheet size.

## Cooling and battery wiring
- `mechanical/`: 120 mm fan bracket (STL to print, DXF to laser-cut, STEP), the bracket + fan + standoff assembly (same coordinates as the board STEP) and `cooling_and_harness_parts.csv`.
- `tools/fan_control.py`: fan thermostat for the Jetson (reads the six INA238 die temperatures over USB, switches J1711 FANS 12V).
- Battery: M5 ring lugs bolted through J101 (+) / J102 (-), with a 7 mm VBAT+-only copper area around J101. Use an XT90 quick-disconnect and a 30 A fuse in the cable (guide section 8c).

## JLCPCB order files (`fab/`)
- `manriix-power_gerbers_JLCPCB.zip`: Gerbers + drill files.

**JLCPCB order checklist (confirmed settings):**

| Option | Value |
|---|---|
| Layers / material | 6, FR-4 TG155 (auto-selected with 0.2 mm vias) |
| Thickness | 1.6 mm |
| **PCB colour** | **Black** solder mask, white silkscreen |
| Surface finish | ENIG |
| Copper | outer 2 oz, inner 1 oz |
| Via covering | Epoxy Filled & Capped |
| Min via hole | 0.2 mm / (0.3/0.35 mm) — adds 4-wire Kelvin test |
| Electrical test | Flying probe, full |
| Assembly | Standard PCBA, top side only, edge rails by JLCPCB |
| Confirm Parts Placement | **Yes** (engineer checks every rotation / pin 1) |
| Parts selection | By customer (uploaded BOM) |

Black mask makes traces hard to inspect by eye; use the Gerber viewer and the 3D preview for checks.
- `manriix-power_BOM_JLCPCB.csv`: assembly BOM (Comment, Designator, Footprint, LCSC Part #, MPN). JLCPCB matches the LCSC numbers when you upload it; confirm each match.
- `manriix-power_CPL_JLCPCB.csv`: pick-and-place positions (mm from the bottom-left corner). Check the rotation preview in JLCPCB before paying.

## Documents
- `docs/Power-PCB_Design_Guide.pdf`: full design guide (step log, decisions, calculations, schematics, stackup, floorplan, BOM, open items). The full-size schematic pages are attached at the end.
- `docs/DESIGN_LOG.md`: the same content in Markdown, with images in `docs/img/`
- `manriix-power_schematic.pdf`: every schematic page
- `manriix-power_BOM_draft.csv`: engineering BOM grouped by value
