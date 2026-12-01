# Manriix AMR power distribution board: design guide and progress log

Rev A draft, 1 December 2026. This guide records what was reviewed, decided and designed for the robot's power PCB, how to navigate the KiCad project, and what is left to do. It is updated as each block is finished.

| Item | Status |
|---|---|
| Old LM25116 board review | Done |
| SZBK07 reference comparison | Done |
| Load list and power budget | Done |
| Architecture and part selection | Done |
| KiCad project, backup, board stackup | Done |
| Input protection schematic (page 2) | Done (draft) |
| Jetson-1 / Jetson-2 19 V schematics (pages 3-4) | Done (draft, compensation preliminary) |
| 12 V display / 12 V sensor / 5 V rails (pages 5-7) | Done (draft, compensation first-pass) |
| 2 x programmable AUX outputs, LM51772 (page 10) | Done (draft, first-pass comp) |
| Load eFuses (page 8) | Done (draft) |
| Telemetry: USB-I2C bridge, I/O expanders, INA238s, 3.3 V (page 9) | Done (draft) |
| Footprints, LCSC part numbers | To do |
| PCB placement and routing | To do |
| Fab outputs, JLCPCB order | To do |
| Bring-up and test plan | To do |

## 1. How to navigate the project

Everything lives in **~/Documents/Manriix-AMR-docs/Power-PCB/**. Open **manriix-power.kicad_pro** in KiCad; in the Schematic Editor double-click a sheet box on the top page to enter it, and press Alt+Backspace (or the up-arrow in the toolbar) to go back up. Net labels with the same name are connected; global labels (with a flag outline) connect across sheets.

| File | What it is |
|---|---|
| manriix-power.kicad_pro | Project - open this in KiCad |
| manriix-power.kicad_sch | Page 1 - top level, one box per block |
| input_protection.kicad_sch | Page 2 - TVS, reverse protection, hot-swap |
| jetson1_19v.kicad_sch / jetson2_19v.kicad_sch | Pages 3-4 - LM5177 19 V buck-boost rails |
| rail_12v_display / rail_12v_sensor / rail_5v .kicad_sch | Pages 5-7 - 12 V display, 12 V sensor, 5.1 V rails |
| aux_outputs.kicad_sch | Page 10 - AUX1 / AUX2 programmable outputs |
| load_outputs.kicad_sch | Page 8 - 15 eFuse load outputs |
| telemetry.kicad_sch | Page 9 - telemetry and control |
| manriix-power.kicad_pcb | Board - 4-layer stackup set, no parts yet |
| manriix-power_schematic.pdf | All schematic pages as a PDF |
| manriix-power_BOM_draft.csv | Draft bill of materials (430 parts in 145 lines) |
| docs/Power-PCB_Design_Guide.pdf, docs/DESIGN_LOG.md | This guide (PDF and Markdown) |
| ../Buck Converter_KiCad6_backup/ | Untouched copy of the old LM25116 project |

## 2. Step log - what was done, in order

| # | Step | Result |
|---|---|---|
| 1 | Read the old Buck Converter project (schematic, PCB, BOM, fab files) | 4 x LM25116 channels on a 281 x 112 mm 2-layer board; critical defects found (section 3) |
| 2 | Compared with the SZBK07 module it copied and TI's reference circuit | Most defects inherited from SZBK07; some added in the copy |
| 3 | Reviewed the clip-on heatsinks | Live heatsinks (drain potential), missing clips, vibration risk |
| 4 | Collected the robot's load list from the component sheet and wiring diagram | Power budget per rail (section 4) |
| 5 | Chose the architecture and parts, checked against TI datasheets | 19 V buck-boost x2, 12 V x2, 5 V, protected input, eFuses, telemetry |
| 6 | Installed KiCad, backed up the old project, created Power-PCB project | 4-layer 2 oz stackup, 9 hierarchical sheets |
| 7 | Calculated and drew input protection and both Jetson rails | Values from datasheet equations, notes on each sheet |
| 8 | Checked connectivity with a netlist export | 286 pins, 0 mismatches, no accidental single-pin nets |
| 9 | Produced this guide, BOM, schematic PDF; Git repository initialised | docs/ folder, first commit |
| 10 | Decided on adjustable outputs (section 5a) | Main rails fixed; 2 programmable AUX outputs (LM51772) + 1 spare 24 V |
| 11 | Calculated and drew the 12 V display, 12 V sensor and 5.1 V rails | Pages 5-7; full netlist re-check: 527 pins, 0 mismatches |
| 12 | Connected GitHub; pushed the project | github.com/naseef139/Power-Distribution-PCB |
| 13 | Calculated and drew AUX1 / AUX2 programmable outputs | Page 10; netlist re-check: 747 pins, 0 mismatches |
| 14 | Calculated and drew 15 eFuse load outputs | Page 8; netlist re-check: 1197 pins, 0 mismatches |
| 15 | Drew telemetry and control; fixed an enable-name clash (eFuse switches renamed SW_*) | Page 9; schematic complete: 1469 pins, 0 mismatches, no single-pin nets |

## 3. Why the old board was replaced

![Old LM25116 board (copper + silkscreen): four copied SZBK07 channels, TO-220 FETs on clip heatsinks, hand-wound toroids.](img/old_board.png)

*Old LM25116 board (copper + silkscreen): four copied SZBK07 channels, TO-220 FETs on clip heatsinks, hand-wound toroids.*

| Severity | Finding |
|---|---|
| Critical | CS/CSG and the low-side FET source tied to GND: no cycle-by-cycle current limit or hiccup protection (inherited from SZBK07). |
| Critical | All 36 small capacitors are one 2.2 uF / 10 V part (CRAMP should be ~270 pF, CSS ~10 nF, CCOMP ~nF); C4 is 10 V across the output divider. |
| Critical | DC+ / DC- input lugs had no net - power only entered through the small per-channel connectors. |
| Major | Current sensed in the output negative lead: shared robot ground (USB, chassis) bypasses it. |
| Major | No fuse, reverse-polarity, TVS or inrush protection; trimpot-set voltages drift with vibration. |
| Major | Hand-wound toroid inductors; 2-layer 1 oz copper; no ceramic capacitors in the hot loop. |
| Major | Clip heatsinks sit at drain potential (VIN / switch node), clips missing from the BOM, 38 mm tall. |

## 4. Loads and power budget

| Rail | Loads | Peak | Design |
|---|---|---|---|
| Jetson-1 19 V | Jetson AGX Orin 64 GB dev kit | 7 A | 8 A |
| Jetson-2 19 V | Jetson AGX Orin 64 GB dev kit (+ ZED Link Quad on its board) | 7 A | 8 A |
| 12 V display | 2 x ViewSonic VA3209 (4 A each) | 8 A | 10 A |
| 12 V sensor | ZED Link Quad 3 A, Unitree L1 2 A, USB3 hub 3 A, router 2 A, fans 1 A | 11 A fused / ~7 A real | 12 A (decision) |
| 5.1 V | OAK-D Pro W 3 A, 6 x HC-SR04 | 3.5 A | 5 A |
| 24 V outputs | ZLAC AUX x2, bumper loop | < 0.5 A each | 2 A eFuse each |
| Spare 24 V (approved) | 1 x switched 24 V eFuse output for future devices | - | up to 5 A |
| AUX1, AUX2 (approved) | 2 x LM51772 buck-boost, 5-24 V at the connector, set over I2C, current limit over I2C | - | up to 5 A each |

![Planned peak load against converter design current per rail.](img/budget.png)

*Planned peak load against converter design current per rail.*

Worst case input is about 540 W: 23 A from a 25.6 V pack, 29 A from a nearly empty 20 V pack - just under the 30 A logic fuse. Realistic running load is 12-15 A. Motor current (ZLAC8030D, AK70) stays on the busbars and never crosses this PCB.

## 5. Architecture

![Power chain: busbar -> input protection -> protected VBUS -> five converters -> switchable per-load outputs, all monitored.](img/block.png)

*Power chain: busbar -> input protection -> protected VBUS -> five converters -> switchable per-load outputs, all monitored.*

| Block | Part | Why (datasheet limits) |
|---|---|---|
| Surge clamp | SMDJ33CA (bidirectional TVS) | 33 V standoff above 29.2 V full charge; clamps ~53 V, below the 60 V ICs |
| Reverse polarity | LM74700-Q1 + 60 V N-FET | 3.2-65 V ideal-diode controller, 20 mV drop |
| Hot-swap / breaker | LM5069-2 | 9-80 V, adjustable current limit, power limit, UV/OV, auto-retry |
| Jetson 19 V x2 | LM5177 | 4-switch buck-boost, 3.5-60 V in (85 V abs max): holds 19 V below 20 V pack |
| 12 V x2 | LM5145 | 75 V sync buck controller, hiccup over-current protection |
| 5 V | LM76005 | 60 V, 5 A integrated buck (65 V tolerant) |
| Per-load switch | TPS1663 | 4.5-60 V, 0.6-6 A adjustable eFuse, software on/off |
| Telemetry | INA238 x6 + TCA9535 x3 + MCP2221A | 85 V common mode, high-side sensing; Jetson reads/controls everything over USB-I2C, no board firmware |
| Always-on 3.3 V | LM5164 | 100 V, 1 A COT buck straight from VBUS |

## 5a. Decision: adjustable outputs

Question raised: should every output be adjustable in voltage and current, like the SZBK07 modules? Decision (1 Dec 2026): main loads stay fixed; two programmable AUX outputs and one spare switched 24 V output are added for future, unpredictable sensors.

- **Main outputs stay fixed.** The Jetsons, cameras, monitors and LiDAR each accept one voltage. A fixed 0.1 % resistor divider cannot drift or be knocked; a trimpot or a software setting that goes wrong can put 24 V into a Jetson. Fixed rails are also simpler, more efficient and easier to protect with an output TVS sized just above the rail.
- **Current limits are already adjustable where it matters.** Every load output gets a TPS1663 eFuse (0.6-6 A limit set by one resistor) that the Jetson can switch off and on; the converters have their own hiccup limits; INA238s report every rail.
- **Spare output (approved):** one switched 24 V output with its own eFuse. Fixed 12 V / 5 V spares are not needed because the AUX outputs cover any voltage.
- **Two programmable AUX outputs (approved, page 10):** range 5-24 V at the connector (the eFuse needs at least 4.5 V; a 3.3 V device uses 5 V plus its own regulator). Each is an LM51772 four-switch buck-boost. TI specifies dynamic Vo programming via I2C from 3.3 V up to 48 V in 20 mV steps and an average current limit programmable from 0.5 A to 7 A in 50 mA steps. On this board it would default OFF at power-up, be limited to 3.3-24 V in firmware, and sit behind an eFuse whose over-voltage cut-off is set at about 25 V. Its 55 V input rating is close to the input TVS clamp, so this is checked during the page-10 design. Budget: the AUX outputs share the 30 A input limit, so firmware caps their combined power.

## 6. Design calculations

**Input protection (page 2)**

| Parameter | Equation / choice | Result |
|---|---|---|
| Sense resistor | R101 // R102 = 2 x 3 mOhm 2512 | 1.5 mOhm |
| Current limit | VCL / RSNS = 48.5 / 55 / 61.5 mV | 32 / 37 / 41 A (min/typ/max) |
| Circuit breaker | 105 mV / 1.5 mOhm | ~70 A |
| Power limit | RPWR = 1.3e5 x RSNS x (P - VDS x 1.18 mV / RSNS), P = 100 W | 15.0 k |
| Start-up time | C V^2 / 2P with ~700 uF bus | 3.0 ms |
| Fault timer | C = 1.5 x t x 85 uA / 4 V -> 100 nF | 4.7 ms |
| UVLO | R104 95.3k / R105 14.3k | on 21.2 V, off 19.2 V |
| OVLO | R106 47.5k / R107 4.02k | off 32.0 V, on 31.0 V |

**Jetson 19 V buck-boost (pages 3 and 4)** - VIN 19.2-29.2 V (designed down to 16 V), 19.0 V at 8 A, 250 kHz.

| Parameter | Equation / choice | Result |
|---|---|---|
| Frequency | RT = (1/fsw - 20 ns) x 30.3 GOhm/s | 121 k -> 250 kHz |
| Output voltage | 1.0 V x (1 + 84.5k / 4.70k) | 18.98 V |
| Inductor | buck ripple 3.9 A pp at 29.2 V, boost 1.5 A pp at 16 V | 6.8 uH, Isat >= 20 A |
| Current sense | 38.5 mV / (10.74 A x 1.2) | 3 mOhm -> 12.8-19.5 A peak limit |
| Slope comp. | RSLOPE = L / RCS x 50e6 (RCS/L = 441 Hz, inside 100-1316 Hz) | 113 k |
| CFG | 16.2 k | spread spectrum on, hiccup on, PSM 15 % |
| Soft start | 47 nF x 1 V / 10 uA | 4.7 ms |
| Enable | 100k / 9.31k + MCU pull-down EN_Jx | on above 15.2 V |
| Compensation | R206/C202/C203 | PRELIMINARY - TI calculator |

**12 V display and 12 V sensor rails (pages 5 and 6)** - LM5145 voltage-mode sync buck, 300 kHz, same 6.8 uH inductor and 60 V FETs as the Jetson rails.

| Parameter | Equation / choice | Result |
|---|---|---|
| Frequency | RT = 1e4 / fsw(kHz) | 33.2 k -> 300 kHz |
| Output voltage | 0.8 V x (1 + 33.2k / 2.37k) | 12.01 V |
| Ripple | (29.2 - 12) x 12 / (29.2 x 300k x 6.8u) | 3.5 A pp |
| Current limit | RILIM = (I_LIM - dI/2) x RDS(on) / 200 uA | 154 R -> 12 A (display), 182 R -> 13.9 A (sensor), +/-30 % |
| UVLO / enable | 100k / 7.5k; MCU line EN_12VD / EN_12VS | on 17.2 V |
| Soft start | 12.5 nF per ms, 68 nF | 5.4 ms |
| Type-III comp. | f0 2.8 kHz, fc 30 kHz: RC1 23.7k, CC1 10n, CC2 47p, CC3 1.8n, RC2 1.82k | first pass - verify |

**5.1 V rail (page 7)** - LM76005, integrated FETs, internally compensated, 400 kHz default.

| Parameter | Equation / choice | Result |
|---|---|---|
| Output voltage | VFB 1.0 V; RFBB = 100k / (5.1 - 1) | 24.3 k -> 5.12 V |
| Ripple | (29.2 - 5.1) x 5.1 / (29.2 x 400k x 6.8u) | 1.55 A pp (31 %) |
| Mode | SYNC/MODE to GND | auto PFM at light load |
| Support parts | BOOT 470 nF, VCC 2.2 uF, BIAS 1 uF from VOUT, CFF 47 pF | per datasheet |
| Soft start | SS/TRK open | 6.3 ms internal |

**AUX1 / AUX2 programmable outputs (page 10)** - LM51772 four-switch buck-boost, 3.3-24 V, up to 5 A, set over I2C.

| Parameter | Equation / choice | Result |
|---|---|---|
| I2C address | ADDR/SLOPE to GND / to VCC2 | 0x6A (AUX1), 0x6B (AUX2) |
| Output voltage | internal FB (FB to VCC2): VOUT_TARGET1 x 10 mV | 1-24 V range, set 3.3-24 V |
| Frequency | RT = 1 / (32 pF x fsw) | 78.7 k -> 400 kHz |
| Inductor | buck 2.7 A pp worst case, boost 2.0 A pp (16 -> 24 V) | 6.8 uH, Isat >= 15 A |
| Peak current sense | 45 mV / (8.9 A x 1.2) | 4 mOhm -> 11.3-13.8 A |
| Average current limit | RISNS 10 mOhm, 5-70 mV over I2C | 0.5-7 A (firmware max 5 A) |
| Slope comp. | RCS / (fsw x L) x 625 | 0.92 (NVM default 0.875) |
| Safety | power-up defaults not trusted | eFuse on page 8, OFF at power-up, OVP ~25 V |
| Compensation | from TI 20 V / 100 W example: 7.32k, 15 nF, 270 pF | first pass - verify |

**Load outputs (page 8)** - one TPS16630 eFuse per load: I_OL = 18 / R_ILIM(kOhm), UV and OV cut-off from a 3-resistor divider (R3 = 10.0k), dVdT 22 nF, auto-retry. Jetson outputs stay on the LM5177 limit (7-8 A is above the eFuse's 6 A).

| Channel | Load | From | Limit | R_ILIM | UV / OV | R1 / R2 / R3 | Power-up |
|---|---|---|---|---|---|---|---|
| ZLAC1 | ZLAC8030D #1 AUX+ | VBUS | 2.0 A | 9.09k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | ON |
| ZLAC2 | ZLAC8030D #2 AUX+ | VBUS | 2.0 A | 9.09k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | ON |
| BUMPER | Bumper NC loop | VBUS | 2.0 A | 9.09k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | ON |
| SPARE24 | Spare 24 V | VBUS | 5.0 A | 3.57k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | OFF |
| MONF | Monitor front | VOUT_12VD | 5.0 A | 3.57k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| MONB | Monitor back | VOUT_12VD | 5.0 A | 3.57k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| ZEDLQ | ZED Link Quad J10 | VOUT_12VS | 3.0 A | 6.04k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| L1 | Unitree L1 | VOUT_12VS | 2.0 A | 9.09k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| HUB | USB3 hub | VOUT_12VS | 3.0 A | 6.04k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| ROUTER | Router | VOUT_12VS | 2.0 A | 9.09k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| FANS | Fans x2 | VOUT_12VS | 1.0 A | 17.8k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| OAK | OAK-D Pro W | VOUT_5V | 3.0 A | 6.04k | 4.6 / 5.6 V | 34.8k / 2.15k / 10.0k | ON |
| HCSR | HC-SR04 x6 | VOUT_5V | 2.0 A | 9.09k | 4.6 / 5.6 V | 34.8k / 2.15k / 10.0k | ON |
| AUX1 | AUX1 5-24 V | VOUT_AUX1_PRE | 5.0 A | 3.57k | 4.6 / 25.6 V | 158k / 45.3k / 10.0k | OFF |
| AUX2 | AUX2 5-24 V | VOUT_AUX2_PRE | 5.0 A | 3.57k | 4.6 / 25.6 V | 158k / 45.3k / 10.0k | OFF |

**Telemetry and control (page 9)** - no firmware on the board: Jetson-1 drives the I2C bus through an MCP2221A USB-I2C bridge (Linux hid-mcp2221 driver).

| I2C address | Device | Function |
|---|---|---|
| 0x20 | TCA9535 | SW_* eFuse switches for the 15 loads (outputs) |
| 0x21 | TCA9535 | EN_* for J1, J2, 12VD, 12VS, 5V, AUX1, AUX2 (outputs, drive low only) + PG_* and BUS_PG (inputs) |
| 0x22 | TCA9535 | FLT_* for the 15 loads + PG_3V3 (inputs) |
| 0x40-0x45 | INA238 x6 | input, Jetson-1, Jetson-2, 12 V display, 12 V sensor, 5.1 V: current, voltage, power, die temperature |
| 0x6A / 0x6B | LM51772 | AUX1 / AUX2 voltage, current limit and monitoring |

| Parameter | Equation / choice | Result |
|---|---|---|
| 3.3 V frequency | RRON = VOUT x 2500 / fsw(kHz) | 20.5 k -> 400 kHz |
| 3.3 V output | 1.2 V x (1 + 100k / 57.6k) | 3.28 V |
| 3.3 V ripple | (29.2 - 3.3) x 3.3 / (29.2 x 400k x 22u); 0.2 R ripple resistor | 0.33 A pp, ~65 mV |
| Power-up state | expander pins start as inputs | hardware pull-ups / pull-downs decide |
| USB | USB-C (USB 2.0 device), 5.1 k CC, USBLC6 ESD | to Jetson-1 |

## 7. Schematics

Pages 1, 2, 3, 5, 7, 8, 9 and 10 are shown here; every page is attached at full size at the end of this PDF and in manriix-power_schematic.pdf.

![Page 1 - top level.](img/sch-1.png)

*Page 1 - top level.*

![Page 2 - input protection.](img/sch-2.png)

*Page 2 - input protection.*

![Page 3 - Jetson-1 19 V buck-boost (page 4 is identical with J2 nets).](img/sch-3.png)

*Page 3 - Jetson-1 19 V buck-boost (page 4 is identical with J2 nets).*

![Page 5 - 12 V display rail (page 6, 12 V sensor, is identical with 12VS nets and RILIM 182 R).](img/sch-5.png)

*Page 5 - 12 V display rail (page 6, 12 V sensor, is identical with 12VS nets and RILIM 182 R).*

![Page 7 - 5.1 V rail.](img/sch-7.png)

*Page 7 - 5.1 V rail.*

![Page 8 - load outputs, 15 TPS16630 eFuse channels.](img/sch-8.png)

*Page 8 - load outputs, 15 TPS16630 eFuse channels.*

![Page 9 - telemetry and control.](img/sch-9.png)

*Page 9 - telemetry and control.*

![Page 10 - AUX1 (top) and AUX2 (bottom) programmable outputs.](img/sch-10.png)

*Page 10 - AUX1 (top) and AUX2 (bottom) programmable outputs.*

## 8. PCB

The board file is set up but not placed or routed yet. Placement and routing start once every schematic page is finished and the footprints are final (section 10): routing a power board before then means re-doing it. When the layout is done this section gets the routed copper of each layer, the 3D view and the DRC report. The stackup and proposed floorplan are below.

![4-layer stackup set in Board Setup.](img/stackup.png)

*4-layer stackup set in Board Setup.*

![Proposed floorplan (about 160 x 100 mm) - a starting point for placement, not a layout.](img/floorplan.png)

*Proposed floorplan (about 160 x 100 mm) - a starting point for placement, not a layout.*

- Keep each converter's hot loop (input ceramics, high-side and low-side FETs) on one layer, as small as possible.
- Solid GND on In1; VBUS and rail pours on In2; 2 oz outer layers carry the high currents.
- Kelvin-route every sense pair (LM5069 SENSE, LM5177 CSA/CSB, INA238 shunts) to the inner pad edges.
- Thermal vias under every FET and the LM5177 PowerPAD; bottom side is pressed onto an aluminium plate with a thermal pad.
- Connectors on the board edge, one labelled terminal per load; M5 lugs land straight into wide pours.

## 9. Bill of materials (draft)

430 parts in 145 lines for the blocks designed so far. LCSC numbers are added once stock is confirmed with the JLCPCB Tools plugin. Same data as manriix-power_BOM_draft.csv.

| Refs | Qty | Value / part | Footprint | Notes |
|---|---|---|---|---|
| C101, C103, C607 | 3 | 100nF 100V X7R | C_0805_2012Metric |  |
| C102, C104 | 2 | 100nF 25V X7R | C_0603_1608Metric |  |
| C105, C106 | 2 | 220uF 50V alu | CP_Elec_10x10.5 |  |
| C107, C108, C207, C208, C209, C210, C307, C308, C309, C310, C408, C409, C410, C411, C508, C509, C510, C511, C605, C606, C910, C911, C960, C961 | 24 | 4.7uF 100V X7R | C_1210_3225Metric |  |
| C201, C301 | 2 | 47nF 25V C0G | C_0603_1608Metric |  |
| C202, C302 | 2 | 47nF (prelim) | C_0603_1608Metric | Finalise with TI calculator |
| C203, C303 | 2 | 1nF (prelim) | C_0603_1608Metric | Finalise with TI calculator |
| C204, C304 | 2 | 47uF 6.3V X5R | C_0805_2012Metric |  |
| C205, C206, C305, C306, C406, C506 | 6 | 100nF 50V X7R | C_0603_1608Metric |  |
| C211, C311, C412, C512, C912, C962 | 6 | 100uF 63V alu | CP_Elec_10x10.5 |  |
| C212, C213, C214, C215, C312, C313, C314, C315, C913, C914, C915, C963, C964, C965 | 14 | 10uF 50V X7R | C_1210_3225Metric |  |
| C216, C316 | 2 | 220uF 35V polymer | CP_Elec_10x10.5 |  |
| C401, C501 | 2 | 68nF 25V X7R | C_0603_1608Metric |  |
| C402, C502 | 2 | 10nF C0G (CC1) | C_0603_1608Metric |  |
| C403, C503 | 2 | 47pF C0G (CC2) | C_0603_1608Metric |  |
| C404, C504 | 2 | 1.8nF C0G (CC3) | C_0603_1608Metric |  |
| C405, C505 | 2 | 2.2uF 16V X7R | C_0805_2012Metric |  |
| C407, C507 | 2 | 33pF C0G (CILIM) | C_0603_1608Metric |  |
| C413, C414, C415, C416, C513, C514, C515, C516 | 8 | 22uF 25V X7R | C_1210_3225Metric |  |
| C417, C418, C517, C518 | 4 | 220uF 16V polymer | CP_Elec_10x10.5 |  |
| C601 | 1 | 47pF C0G (CFF) | C_0603_1608Metric |  |
| C602 | 1 | 2.2uF 16V X7R (VCC) | C_0603_1608Metric |  |
| C603 | 1 | 1uF 16V X7R (BIAS) | C_0603_1608Metric |  |
| C604 | 1 | 470nF 25V X7R (BOOT) | C_0603_1608Metric |  |
| C608, C609, C610, C611 | 4 | 47uF 10V X7R | C_1210_3225Metric |  |
| C701, C711, C721, C731, C741, C751, C761, C771, C781, C1701, C1711, C1721, C1731, C1741, C1751 | 15 | 22nF 50V (dVdT) | C_0603_1608Metric |  |
| C702, C712, C722, C732, C742, C752, C762, C772, C782, C1702, C1712, C1722, C1732, C1742, C1752 | 15 | 100nF 50V | C_0805_2012Metric |  |
| C801 | 1 | 2.2uF 100V X7R | C_1210_3225Metric |  |
| C802 | 1 | 100nF 100V | C_0805_2012Metric |  |
| C803 | 1 | 2.2nF 50V (BST, check) | C_0603_1608Metric | Check LM5164 datasheet |
| C804 | 1 | 22uF 10V X7R | C_0805_2012Metric |  |
| C805, C807, C808, C809, C811, C812, C813, C814, C815, C816 | 10 | 100nF | C_0603_1608Metric |  |
| C806 | 1 | 470nF (VUSB) | C_0603_1608Metric |  |
| C901, C951 | 2 | 47nF 25V (SS) | C_0603_1608Metric |  |
| C902, C952 | 2 | 15nF C0G (CC1) | C_0603_1608Metric |  |
| C903, C953 | 2 | 270pF C0G (CC2) | C_0603_1608Metric |  |
| C904, C954 | 2 | 100nF (ILIMCOMP, check) | C_0603_1608Metric | Check datasheet |
| C905, C955 | 2 | 4.7uF 10V (VCC1) | C_0805_2012Metric |  |
| C906, C956 | 2 | 22uF 10V (VCC2) | C_0805_2012Metric |  |
| C907, C908, C957, C958 | 4 | 100nF 50V | C_0603_1608Metric |  |
| C909, C959 | 2 | 82pF C0G (CDIFF) | C_0603_1608Metric |  |
| C916, C966 | 2 | 100uF 35V polymer | CP_Elec_10x10.5 |  |
| D101 | 1 | SMDJ33CA | D_SMC |  |
| D102 | 1 | B560C 60V 5A | D_SMC |  |
| D201, D301 | 2 | SMBJ20A | D_SMB |  |
| D401, D501 | 2 | SMBJ14A | D_SMB |  |
| D601 | 1 | SMBJ6.0A | D_SMB |  |
| J101 | 1 | VBAT+ M5 lug | MountingHole_5.3mm_M5_Pad_Via |  |
| J102 | 1 | VBAT- M5 lug | MountingHole_5.3mm_M5_Pad_Via |  |
| J201 | 1 | Jetson-1 19 V out | TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal |  |
| J301 | 1 | Jetson-2 19 V out | TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal |  |
| J701 | 1 | ZLAC8030D #1 AUX+ | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J711 | 1 | ZLAC8030D #2 AUX+ | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J721 | 1 | Bumper NC loop | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J731 | 1 | Spare 24 V | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J741 | 1 | Monitor front | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J751 | 1 | Monitor back | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J761 | 1 | ZED Link Quad J10 | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J771 | 1 | Unitree L1 | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J781 | 1 | USB3 hub | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J801 | 1 | USB-C to Jetson-1 (USB 2.0) | USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A |  |
| J802 | 1 | I2C ext (3V3 SDA SCL GND) | JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal |  |
| J1701 | 1 | Router | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J1711 | 1 | Fans x2 | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J1721 | 1 | OAK-D Pro W | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J1731 | 1 | HC-SR04 x6 | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J1741 | 1 | AUX1 5-24 V | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| J1751 | 1 | AUX2 5-24 V | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal |  |
| L201, L301, L401, L501 | 4 | 6.8uH Isat>=20A XAL1510-682 | L_Coilcraft_XAL1510-682 | Or equivalent 6.8 uH, Isat >= 20 A, DCR <= 6 mOhm |
| L601 | 1 | 6.8uH Isat>=9A XAL6060-682 | L_Coilcraft_XAL6060-XXX |  |
| L801 | 1 | 22uH Isat>=1A SRN6045TA | L_Bourns_SRN6045TA |  |
| L901, L951 | 2 | 6.8uH Isat>=15A XAL1010-682 | L_Coilcraft_XAL1010-XXX |  |
| Q101 | 1 | CSD18540Q5B 60V | TDSON-8-1 |  |
| Q102 | 1 | CSD19536KTT (check SOA) | TO-263-2 | Verify SOA: 100 W / 5 ms at 29 V |
| Q201, Q202, Q203, Q204, Q301, Q302, Q303, Q304, Q901, Q902, Q903, Q904, Q951, Q952, Q953, Q954 | 16 | BSC028N06LS3 60V LL | TDSON-8-1 |  |
| Q401, Q402, Q501, Q502 | 4 | BSC028N06LS3 60V | TDSON-8-1 |  |
| R101, R102 | 2 | 3m 1% 2512 >=1W | R_2512_6332Metric |  |
| R103, R907, R908, R957, R958 | 5 | 10R | R_0603_1608Metric |  |
| R104 | 1 | 95.3k 1% | R_0603_1608Metric |  |
| R105 | 1 | 14.3k 1% | R_0603_1608Metric |  |
| R106 | 1 | 47.5k 1% | R_0603_1608Metric |  |
| R107, R742, R752, R762, R772, R782, R1702, R1712 | 8 | 4.02k 1% | R_0603_1608Metric |  |
| R108 | 1 | 15.0k 1% | R_0603_1608Metric |  |
| R109 | 1 | 100k | R_0603_1608Metric |  |
| R201, R301, R401, R501, R601, R801, R805, R901, R951 | 9 | 100k 1% | R_0603_1608Metric |  |
| R202, R302 | 2 | 9.31k 1% | R_0603_1608Metric |  |
| R203, R303 | 2 | 121k 1% | R_0603_1608Metric |  |
| R204, R304 | 2 | 113k 1% | R_0603_1608Metric |  |
| R205, R305 | 2 | 16.2k 1% | R_0603_1608Metric |  |
| R206, R306 | 2 | 4.7k (prelim) | R_0603_1608Metric | Finalise with TI calculator |
| R207, R307 | 2 | 84.5k 1% | R_0603_1608Metric |  |
| R208, R308 | 2 | 4.70k 1% | R_0603_1608Metric |  |
| R209, R309, R408, R508, R605, R807, R810, R813, R814, R815, R816, R905, R955 | 13 | 10k | R_0603_1608Metric |  |
| R210, R310 | 2 | 3m 1% 2512 (RCS) | R_2512_6332Metric |  |
| R211, R311, R410, R510 | 4 | 2m 1% 2512 (INA238 shunt) | R_2512_6332Metric |  |
| R402, R502 | 2 | 7.50k 1% | R_0603_1608Metric |  |
| R403, R503 | 2 | 33.2k 1% | R_0603_1608Metric |  |
| R404, R504 | 2 | 33.2k 1% (RFB1) | R_0603_1608Metric |  |
| R405, R505 | 2 | 2.37k 1% (RFB2) | R_0603_1608Metric |  |
| R406, R506 | 2 | 23.7k (RC1) | R_0603_1608Metric | First-pass comp, verify |
| R407, R507 | 2 | 1.82k (RC2) | R_0603_1608Metric | First-pass comp, verify |
| R409 | 1 | 154R 1% (RILIM) | R_0603_1608Metric |  |
| R509 | 1 | 182R 1% (RILIM) | R_0603_1608Metric |  |
| R602, R703, R713, R723, R733, R743, R753, R763, R773, R783, R802, R902, R952, R1703, R1713, R1723, R1733, R1743, R1753 | 19 | 10.0k 1% | R_0603_1608Metric |  |
| R603 | 1 | 100k 1% (RFBT) | R_0603_1608Metric |  |
| R604 | 1 | 24.3k 1% (RFBB) | R_0603_1608Metric |  |
| R606 | 1 | 5m 1% 2512 (INA238 shunt) | R_2512_6332Metric |  |
| R701, R711, R721, R731 | 4 | 243k 1% | R_0603_1608Metric |  |
| R702, R712, R722, R732 | 4 | 7.15k 1% | R_0603_1608Metric |  |
| R704, R714, R724, R774, R1704, R1734 | 6 | 9.09k 1% (ILIM) | R_0603_1608Metric |  |
| R705, R715, R725, R745, R755, R765, R775, R785, R1705, R1715, R1725, R1735 | 12 | 100k (default ON) | R_0603_1608Metric |  |
| R734, R744, R754, R1744, R1754 | 5 | 3.57k 1% (ILIM) | R_0603_1608Metric |  |
| R735, R1745, R1755 | 3 | 100k (default OFF) | R_0603_1608Metric |  |
| R741, R751, R761, R771, R781, R1701, R1711 | 7 | 102k 1% | R_0603_1608Metric |  |
| R764, R784, R1724 | 3 | 6.04k 1% (ILIM) | R_0603_1608Metric |  |
| R803 | 1 | 20.5k 1% (RON) | R_0603_1608Metric |  |
| R804 | 1 | 0.2R (ripple ESR) | R_0603_1608Metric |  |
| R806 | 1 | 57.6k 1% | R_0603_1608Metric |  |
| R808 | 1 | 5.1k (CC1) | R_0603_1608Metric |  |
| R809 | 1 | 5.1k (CC2) | R_0603_1608Metric |  |
| R811 | 1 | 2.2k (SDA pull-up) | R_0603_1608Metric |  |
| R812 | 1 | 2.2k (SCL pull-up) | R_0603_1608Metric |  |
| R903, R953 | 2 | 78.7k 1% (RT) | R_0603_1608Metric |  |
| R904, R954 | 2 | 7.32k (RCOMP) | R_0603_1608Metric | First-pass comp, verify |
| R906, R956 | 2 | 4m 1% 2512 (RCS) | R_2512_6332Metric |  |
| R909, R959 | 2 | 10m 1% 2512 (RISNS) | R_2512_6332Metric |  |
| R910, R960 | 2 | 0R (ISNS sense to VOUT) | R_0603_1608Metric |  |
| R1714 | 1 | 17.8k 1% (ILIM) | R_0603_1608Metric |  |
| R1721, R1731 | 2 | 34.8k 1% | R_0603_1608Metric |  |
| R1722, R1732 | 2 | 2.15k 1% | R_0603_1608Metric |  |
| R1741, R1751 | 2 | 158k 1% | R_0603_1608Metric |  |
| R1742, R1752 | 2 | 45.3k 1% | R_0603_1608Metric |  |
| RN801, RN802, RN803, RN804 | 4 | 4x10k | R_Array_Convex_4x0603 |  |
| U101 | 1 | LM74700-Q1 (DBV) | SOT-23-6 |  |
| U102 | 1 | LM5069MM-2 | VSSOP-10_3x3mm_P0.5mm |  |
| U201, U301 | 2 | LM5177DCPR | TI DCP0038A HTSSOP-38 EP (import) | Import TI footprint |
| U401, U501 | 2 | LM5145RGYR | Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm_ThermalVias |  |
| U601 | 1 | LM76005RNPR | TI RNP0030B WQFN-30 (import) | Import TI footprint |
| U701, U711, U721, U731, U741, U751, U761, U771, U781, U1701, U1711, U1721, U1731, U1741, U1751 | 15 | TPS16630RGER | TI RGE0024 VQFN-24 (import) | Import TI footprint |
| U801 | 1 | LM5164DDAR | HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias |  |
| U802 | 1 | USBLC6-2SC6 | SOT-23-6 |  |
| U803 | 1 | MCP2221A-I/SL | SOIC-14_3.9x8.7mm_P1.27mm |  |
| U804, U805, U806 | 3 | TCA9535PWR | TSSOP-24_4.4x7.8mm_P0.65mm |  |
| U810, U811, U812, U813, U814, U815 | 6 | INA238AIDGSR | VSSOP-10_3x3mm_P0.5mm |  |
| U901, U951 | 2 | LM51772RHAR | TI RHA0040 VQFN-40 (import) | Import TI footprint |

## 10. Open items and risks

| # | Item | Action |
|---|---|---|
| 1 | LM5177 footprint is a placeholder | Import TI DCP0038A (HTSSOP-38 PowerPAD) before layout |
| 2 | Q102 hot-swap FET SOA | Confirm 100 W for ~5 ms at 29 V on its SOA curve; confirm part number |
| 3 | LM5177 compensation and boot-diode arrangement | TI LM5177 design calculator; datasheet check |
| 4 | LM76005 and LM51772 footprints are placeholders | Import TI RNP0030B (WQFN-30) and the LM51772 RHA (VQFN-40) drawing before layout |
| 4d | TPS16630 footprint (RGE0024 VQFN-24) | Import TI drawing and check the exposed-pad size |
| 4c | LM51772 first-pass items (comp, ILIMCOMP, BIAS, DTRK, power-up enable bits) | Check the full datasheet / TI calculator; eFuse keeps AUX off until firmware is ready |
| 4b | LM5145 type-III compensation (pages 5-6) is first-pass | Verify phase margin with TI's LM5145 calculator once output caps are chosen |
| 5 | Stock at LCSC / JLCPCB | Check every line; add LCSC numbers |
| 6 | KiCad ERC | Run in KiCad 10 (warnings expected only for unfinished sheets) |
| 7 | BMS charge-FET opening during regen | Keep the input TVS; consider a larger bus bulk capacitor |

## 11. Next steps

- Run ERC in KiCad 10 on the complete schematic and fix anything it flags.
- Import the TI footprints (LM5177, LM76005, LM51772, TPS16630); add LCSC numbers with JLCPCB Tools; resolve the first-pass items (compensation, Q102 SOA, LM5164 support parts).
- Design page 8: TPS1663 eFuse per load and the 24 V AUX outputs.
- Design page 9: MCU with USB to Jetson-1, INA238 per rail and on the input, 3.3 V supply, enable and power-good lines.
- Finalise footprints and LCSC numbers, then place and route; generate JLCPCB files with Fabrication Toolkit.
- Bring-up plan: power each rail from a current-limited bench supply before connecting any load.

## 12. Version control

The Power-PCB folder is ready to be a Git repository (a KiCad .gitignore is included). Commit and push once GitHub is connected - see the commands in DESIGN_LOG.md.

## Summary

The old board copied four SZBK07 bench modules, including their disabled current sensing, and added placeholder capacitor values and unconnected input lugs, so it was replaced rather than patched. The new board takes the 30 A logic trunk through a TVS, reverse-polarity protection and a 32 A hot-swap breaker, then feeds two 19 V buck-boost rails for the Jetsons (stable even below 20 V pack voltage), two 12 V rails, a 5 V rail, two programmable AUX outputs, switchable eFuse outputs and per-rail telemetry read by the Jetson over USB. Input protection, both Jetson rails, both 12 V rails, the 5.1 V rail , the two AUX outputs, the 15 eFuse load outputs and the telemetry page are drawn: the schematic is complete and connectivity-checked (1469 pins, 0 mismatches). Next: footprints, LCSC part numbers and the PCB layout.

## Git commands (run in a terminal once GitHub is set up)
```bash
cd ~/Documents/Manriix-AMR-docs/Power-PCB
git init -b main
git add .
git commit -m "Power PCB rev A draft: input protection and Jetson 19 V rails"
git remote add origin https://github.com/<your-account>/<repo>.git
git push -u origin main
```
