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
| Outputs (page 8): common ports + 5 eFuse ports, XT30 | Done (revised 2 Dec) |
| Telemetry: USB-I2C bridge, I/O expanders, INA238s, 3.3 V (page 9) | Done (draft) |
| Electrical rule check, footprints, design verification | Done |
| JLCPCB BOM (MPNs) and pick-and-place file | Done (LCSC numbers matched at upload) |
| PCB placement and routing | Placed; routed except 39 connections to finish by hand (section 8) |
| Fab outputs (Gerbers, drill, BOM, CPL) | Generated (regenerate after the last connections are routed) |
| JLCPCB order | To do |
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
| load_outputs.kicad_sch | Page 8 - outputs: 3 common rail ports + 5 eFuse ports (XT30) |
| telemetry.kicad_sch | Page 9 - telemetry and control |
| manriix-power.kicad_pcb | Board - placed and routed (a few connections left), 4 layers |
| fab/ | JLCPCB files: Gerber zip, BOM, CPL (pick-and-place) |
| manriix-power_3D.step | 3D CAD model of the assembled board (STEP) |
| mechanical/ | 120 mm fan bracket (STL / DXF / STEP), fan and harness assembly STEP files, cooling and harness parts list |
| tools/fan_control.py | Fan thermostat for the Jetson (reads the INA238 temperatures, switches the fan) |
| mechanical/ | Fan bracket (STEP / STL / DXF), fan assembly STEP, cooling and harness parts list |
| tools/fan_control.py | Fan thermostat for the Jetson (reads board temperatures over USB) |
| manriix-power_schematic.pdf | All schematic pages as a PDF |
| manriix-power_BOM_draft.csv | Draft bill of materials (343 parts in 137 lines) |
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
| 16 | Scripted electrical rule check; built/assigned the missing TI footprints; swapped the 5 V regulator to TPS54560B; verified SOA, LM5145 loop and LM5164 parts | 0 rule violations, every pin has a pad; section 10 |
| 17 | JLCPCB BOM with manufacturer part numbers and a pick-and-place (CPL) file | fab/ folder; LCSC numbers matched by JLCPCB's BOM tool at upload |
| 18 | Board outline, floorplan and placement of all parts (scripted, top side only) | First 220 x 156 mm with 19 screw terminals; on 2 Dec revised to 196 x 156 mm, 343 parts, 10 XT30 outputs |
| 19 | Net classes, GND / VBUS planes, autorouting (Freerouting, about 1.5 h), a local gap-closing router, power pours, trace widening, stitching vias, silkscreen | Section 8: 0 clearance errors, 39 connections left for hand routing |
| 20 | Fab outputs and renders | Gerbers + drill zip, BOM, CPL; board renders in this guide |
| 21 | 3D STEP model, cooling design (fan bracket, thermal estimate, fan thermostat), battery lug safety copper and harness | Sections 8b and 8c; mechanical/ folder |
| 22 | Outputs redesigned on request: XT30 connectors, common 12V-A / 12V-B / 5V ports for external fuse boxes, 5 eFuse ports; board re-placed and re-routed | Section 5b; 0 clearance errors |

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
| 24 V outputs (24V-1, 24V-2) | ZLAC AUX x2, bumper loop, future 24 V devices (via fuse box) | < 0.5 A each today | 6 A eFuse each |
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
| 5 V | TPS54560B | 60 V, 5 A current-mode buck, standard HSOP-8 PowerPAD; built from TI's own 5 V / 5 A example (replaced the LM76005, whose WQFN footprint could not be verified) |
| Outputs | XT30 connectors; TPS1663 eFuse on the 24 V, fan and AUX ports | Common rail ports feed external fuse boxes; battery-bus and AUX ports keep a 6 A eFuse, software on/off |
| Telemetry | INA238 x6 + TCA9535 x3 + MCP2221A | 85 V common mode, high-side sensing; Jetson reads/controls everything over USB-I2C, no board firmware |
| Always-on 3.3 V | LM5164 | 100 V, 1 A COT buck straight from VBUS |

## 5a. Decision: adjustable outputs

Question raised: should every output be adjustable in voltage and current, like the SZBK07 modules? Decision (1 Dec 2026): main loads stay fixed; two programmable AUX outputs and one spare switched 24 V output are added for future, unpredictable sensors.

- **Main outputs stay fixed.** The Jetsons, cameras, monitors and LiDAR each accept one voltage. A fixed 0.1 % resistor divider cannot drift or be knocked; a trimpot or a software setting that goes wrong can put 24 V into a Jetson. Fixed rails are also simpler, more efficient and easier to protect with an output TVS sized just above the rail.
- **Current limits are already adjustable where it matters.** Every load output gets a TPS1663 eFuse (0.6-6 A limit set by one resistor) that the Jetson can switch off and on; the converters have their own hiccup limits; INA238s report every rail.
- **Spare output (approved):** one switched 24 V output with its own eFuse. Fixed 12 V / 5 V spares are not needed because the AUX outputs cover any voltage.
- **Two programmable AUX outputs (approved, page 10):** range 5-24 V at the connector (the eFuse needs at least 4.5 V; a 3.3 V device uses 5 V plus its own regulator). Each is an LM51772 four-switch buck-boost. TI specifies dynamic Vo programming via I2C from 3.3 V up to 48 V in 20 mV steps and an average current limit programmable from 0.5 A to 7 A in 50 mA steps. On this board it would default OFF at power-up, be limited to 3.3-24 V in firmware, and sit behind an eFuse whose over-voltage cut-off is set at about 25 V. Its 55 V input rating is close to the input TVS clamp, so this is checked during the page-10 design. Budget: the AUX outputs share the 30 A input limit, so firmware caps their combined power.

## 5b. Decision: common output ports, external fuse boxes and XT30 connectors

Revised on 2 December 2026 at your request. Instead of one labelled port per device, the board now has **common ports per voltage**, and each port feeds an **external blade-fuse box** that spreads power to the devices. Every output connector is an **AMASS XT30**: it is keyed so it can't go in backwards, it holds better than a screw terminal on a vibrating robot, and it is rated **15 A continuous / 30 A momentary** (AMASS). That covers every port on the board, the 12 A 12V-B rail included.

| Port | Edge | From | Max current | Protection on the board |
|---|---|---|---|---|
| 19V-1, 19V-2 | top | Jetson LM5177 rails | 8 A | converter current limit + INA238; add a 10 A inline fuse in each Jetson cable |
| 12V-A | right | 12 V display rail | 10 A | LM5145 hiccup limit + INA238; feeds fuse box A |
| 12V-B | right | 12 V sensor rail | 12 A | LM5145 hiccup limit + INA238; feeds fuse box B |
| 5V | right | 5.1 V rail | 5 A | TPS54560B current limit + INA238; feeds fuse box C (or one fuse) |
| 24V-1, 24V-2 | bottom | battery bus (VBUS) | 6 A each | TPS16630 eFuse, switchable; the bus itself is limited only at 32 A, so these keep an eFuse |
| AUX-1, AUX-2 | bottom | LM51772, 5-24 V | 5 A each | TPS16630 eFuse, OFF at power-up |
| FAN | bottom | 12 V sensor rail | 1 A | TPS16630 eFuse, ON at power-up, switched by fan_control.py |

- **Why the 24 V, AUX and FAN ports keep their eFuse.** The battery bus can deliver 32 A before the hot-swap trips, which would overheat an XT30 and the cable to a fuse box. The AUX ports are programmable, so an eFuse with over-voltage cut-off protects against a wrong setting. The fan port must be switchable.
- **No fuse slots on the board.** The fuses live in the external boxes, where you can change them and size each one for its device. The board protects the cable up to each box. The rail converters limit current and report it per rail through the INA238s. There's also a 30 A main fuse in the battery harness (section 8c).
- **Fuse boxes:** standard automotive ATO/ATC blade-fuse blocks with a negative (GND) bus bar, one per voltage. Feed each from its XT30 port with 1.5 mm2 (16 AWG) wire for 12V-A / 12V-B and 1.0 mm2 for 5V. Fit one fuse per device, rated at about 1.5 x the device's running current.
- **What you give up:** the board can no longer switch or fault-report individual 12 V / 5 V devices. A shorted device blows its own fuse in the box, and the rail keeps running. Rail-level current, voltage and power are still reported per rail.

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

**5.1 V rail (page 7)** - TPS54560B, values from TI's 5 V / 5 A / 400 kHz design example.

| Parameter | Equation / choice | Result |
|---|---|---|
| Output voltage | 0.8 V x (1 + 54.9k / 10.2k) | 5.11 V |
| Frequency | RT = 101756 x fsw^-1.008 | 243 k -> 400 kHz |
| Ripple | (29.2 - 5.1) x 5.1 / (29.2 x 400k x 6.8u) | 1.55 A pp |
| Compensation | R4 16.9k, C5 4.7 nF, C8 47 pF with 3 x 47 uF (as TI example) | TI lab-verified values |
| UVLO / enable | 442k / 33.2k, EN 1.2 V, 3.4 uA hysteresis | on 16.6 V, off 15.1 V |
| Catch diode | B560C 60 V 5 A (as TI example) | ~2 W at 3.5 A: copper pour |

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

**Outputs (page 8)** - common ports 12V-A, 12V-B and 5V come straight from their rails (each rail has its converter current limit and an INA238). The eFuse ports use one TPS16630 each: I_OL = 18 / R_ILIM(kOhm), UV and OV cut-off from a 3-resistor divider (R3 = 10.0k), dVdT 22 nF, auto-retry. Jetson outputs stay on the LM5177 limit (7-8 A is above the eFuse's 6 A).

| Channel | Load | From | Limit | R_ILIM | UV / OV | R1 / R2 / R3 | Power-up |
|---|---|---|---|---|---|---|---|
| 24V1 | 24V-1 out (battery bus) | VBUS | 6.0 A | 3.01k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | ON |
| 24V2 | 24V-2 out (battery bus) | VBUS | 6.0 A | 3.01k | 18.2 / 31.2 V | 243k / 7.15k / 10.0k | ON |
| FAN | Cooling fan 12 V | VOUT_12VS | 1.0 A | 17.8k | 9.9 / 13.9 V | 102k / 4.02k / 10.0k | ON |
| AUX1 | AUX1 5-24 V | VOUT_AUX1_PRE | 5.0 A | 3.57k | 4.6 / 25.6 V | 158k / 45.3k / 10.0k | OFF |
| AUX2 | AUX2 5-24 V | VOUT_AUX2_PRE | 5.0 A | 3.57k | 4.6 / 25.6 V | 158k / 45.3k / 10.0k | OFF |

**Telemetry and control (page 9)** - no firmware on the board: Jetson-1 drives the I2C bus through an MCP2221A USB-I2C bridge (Linux hid-mcp2221 driver).

| I2C address | Device | Function |
|---|---|---|
| 0x20 | TCA9535 | SW_* eFuse switches: 24V1, 24V2, FAN, AUX1, AUX2 = port 0 bits 0-4 (outputs) |
| 0x21 | TCA9535 | EN_* for J1, J2, 12VD, 12VS, 5V, AUX1, AUX2 (outputs, drive low only) + PG_* and BUS_PG (inputs) |
| 0x22 | TCA9535 | FLT_* for the 5 eFuse ports (port 0 bits 0-4) + PG_3V3 (inputs) |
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

![Page 8 - outputs: three common rail ports (12V-A, 12V-B, 5V) and five TPS16630 eFuse ports (24V-1, 24V-2, FAN, AUX-1, AUX-2), all on XT30 connectors.](img/sch-8.png)

*Page 8 - outputs: three common rail ports (12V-A, 12V-B, 5V) and five TPS16630 eFuse ports (24V-1, 24V-2, FAN, AUX-1, AUX-2), all on XT30 connectors.*

![Page 9 - telemetry and control.](img/sch-9.png)

*Page 9 - telemetry and control.*

![Page 10 - AUX1 (top) and AUX2 (bottom) programmable outputs.](img/sch-10.png)

*Page 10 - AUX1 (top) and AUX2 (bottom) programmable outputs.*

## 8. PCB layout

The layout was generated by script from the schematic, so it can be rebuilt after any schematic change. Footprints and nets come straight from the netlist. Large parts were anchored by hand in a floorplan, and an affinity placer put each small part next to the parts it connects to. Freerouting routed the board, and a post-processing step added the copper pours, stitching vias and silkscreen. Open it in KiCad (PCB Editor) to inspect or adjust anything.

| Property | Value |
|---|---|
| Size | 196 x 156 mm, 4 mm corner radius, 5 x M3 mounting holes (GND) |
| Stackup | 4 layers, 1.6 mm, 2 oz outer / 1 oz inner (choose 1 oz inner at JLCPCB), ENIG |
| Layer use | F.Cu parts + power pours; In1 solid GND; In2 solid VBUS (24 V bus); B.Cu signals + GND pour |
| Assembly | All parts on the top side (single-sided SMT + 10 XT30 connectors) |
| Net classes | Power (40 nets): routed at 0.3 mm so they can reach fine-pitch pins, then widened up to 2 mm wherever clearance allows and covered by copper pours; Drive 0.3 mm (44 nets); Default 0.2 mm; 0.2 mm clearance |
| Routed | 9706 tracks, 1522 vias (623 stitching), 177 copper pour zones |
| DRC | 0 clearance/short/hole errors; 39 connections still unrouted (listed below); 78 silkscreen overlaps or silk past the board edge (cosmetic, JLCPCB clips them); 4 isolated-copper warnings; 1 dangling track stub(s); 4 hole-spacing flags inside the USB-C library footprint (normal for that part) |

**Connections still open.** The autorouter left 39 connections unrouted. They show as ratsnest lines in KiCad: route them by hand (press X on a pad), then re-run DRC. Almost all of them sit at the fine-pitch pins of the six regulator controllers (U201/U301 LM5177, U401/U501 LM5145, U901/U951 LM51772): gate-drive (HO/LO/HB/SW), soft-start, compensation and their GND pads. Route these by hand with short, direct tracks; gate-drive loops should be kept as short as possible anyway.

| Net | Open connections |
|---|---|
| GND | 6 |
| +3V3 | 1 |
| 12VD_COMP | 1 |
| 12VD_LO | 1 |
| 12VD_SS | 1 |
| 12VS_ILIM | 1 |
| 12VS_SS | 1 |
| A1_COMP | 1 |
| A1_CSA | 1 |
| A1_CSB | 1 |
| A1_HO1 | 1 |
| A1_ILC | 1 |
| A1_LO2 | 1 |
| A1_RT | 1 |
| A1_SW1 | 1 |
| A2_HO1 | 1 |
| A2_HO2 | 1 |
| A2_SS | 1 |
| A2_SW1 | 1 |
| A2_SW2 | 1 |
| J1_CFG | 1 |
| J1_HO2 | 1 |
| J1_SW2 | 1 |
| J2_HB2 | 1 |
| J2_HO2 | 1 |
| (others) | 9 |

![Top side (rendered from the Gerber layers: ENIG pads, green mask, white silkscreen).](img/pcb_top.png)

*Top side (rendered from the Gerber layers: ENIG pads, green mask, white silkscreen).*

![3D model of the assembled board (manriix-power_3D.step), seen from the battery-input corner.](img/pcb3d_iso.png)

*3D model of the assembled board (manriix-power_3D.step), seen from the battery-input corner.*

![3D model from the output side: 12V-A, 12V-B and 5V on the right edge; 24V-1, AUX-1, 24V-2, AUX-2 and FAN on the bottom edge; 19V-1 and 19V-2 on the top edge. All outputs are yellow XT30 sockets.](img/pcb3d_iso2.png)

*3D model from the output side: 12V-A, 12V-B and 5V on the right edge; 24V-1, AUX-1, 24V-2, AUX-2 and FAN on the bottom edge; 19V-1 and 19V-2 on the top edge. All outputs are yellow XT30 sockets.*

**3D CAD model.** manriix-power_3D.step is the fully assembled board as a STEP solid model, with all 343 parts on it. Open it in FreeCAD, Fusion 360, SolidWorks or Onshape to place the board in the robot's frame and check heights and connector clearances. Most parts use KiCad's library models. The XAL inductors, the USB-C socket and three TI QFN packages use simple body blocks at the datasheet size, so their outlines are correct but not their detail. The tallest parts are the 10 mm power inductors and the 10.5 mm electrolytic capacitors. KiCad's own 3D viewer (View > 3D Viewer) shows the same board.

![Floorplan: power flows from the battery lugs (left) through input protection into the converters, then out to the labelled XT30 outputs on the top, bottom and right edges.](img/pcb_blocks.png)

*Floorplan: power flows from the battery lugs (left) through input protection into the converters, then out to the labelled XT30 outputs on the top, bottom and right edges.*

![Copper layers: F.Cu (top), In1.Cu (GND plane), In2.Cu (VBUS plane), B.Cu (bottom).](img/pcb_layers.png)

*Copper layers: F.Cu (top), In1.Cu (GND plane), In2.Cu (VBUS plane), B.Cu (bottom).*

![Bottom side (seen from below).](img/pcb_bottom.png)

*Bottom side (seen from below).*

**Outputs.** Every output is an AMASS XT30 socket (female on the board, so no live pins are exposed). Pin 1 is + (marked + on the silkscreen) and pin 2 is GND. Top edge: 19V-1 and 19V-2 (Jetsons, 8 A). Right edge: 12V-A (display rail, 10 A), 12V-B (sensor rail, 12 A) and 5V (5 A): these are common ports that feed external fuse boxes. Bottom edge: 24V-1 and 24V-2 (battery bus, 6 A eFuse each), AUX-1 and AUX-2 (5-24 V, set over I2C) and FAN (12 V, 1 A, switched). The battery lugs (M5) are at the top left, with USB-C and the I2C header below them on the left edge.

**Review before ordering.** An autorouted power board is a strong first draft. It is not a hand-optimised layout, so a person should check these points in KiCad before paying for boards:

- Hot loops: input ceramics to high-side and low-side FETs of each converter should be as short as possible on F.Cu. Move the 1210 input capacitors closer to the FETs if they ended up across the inductor.
- Kelvin sensing: the INA238, LM5069 and LM5177/LM51772 sense lines should leave from the inner ends of the shunt pads, not from the middle of a pour.
- Switch nodes (SW1/SW2/LA, 12V*_SW, 5V_SW) should stay compact and away from the feedback and compensation parts.
- Thermal: the bottom of the board under the FETs and inductors is solid GND; it can sit on an aluminium plate with a 1 mm thermal pad.
- The 3D view in KiCad (View > 3D Viewer) shows connector orientation and clearances.

## 8b. Cooling

**Where the heat comes from.** The board itself does not need heatsink fins: every hot part is a surface-mount package that sheds heat into the copper, and the bottom-cooled FET and QFN packages cannot take a clip-on heatsink. What it needs is air moving across the top. The table is an estimate from typical TI efficiency curves and the planned loads (section 4). Measure the real numbers at bring-up with the INA238s.

| Block | Output typ / peak | Loss typical | Loss peak |
|---|---|---|---|
| Input path (2 FETs, shunt, lugs) | 13 A / 30 A in | 1.4 W | 7.0 W |
| Jetson-1 19 V (LM5177) | 76 / 133 W | 3.2 W | 6.3 W |
| Jetson-2 19 V (LM5177) | 76 / 133 W | 3.2 W | 6.3 W |
| 12 V display (LM5145) | 60 / 96 W | 2.5 W | 5.1 W |
| 12 V sensor (LM5145) | 84 / 132 W | 4.0 W | 7.7 W |
| 5.1 V (TPS54560B) | 10 / 18 W | 1.1 W | 2.4 W |
| AUX-1 (LM51772, 12 V) | 0 / 36 W | 0.0 W | 1.9 W |
| AUX-2 (LM51772, 12 V) | 0 / 36 W | 0.0 W | 1.9 W |
| 5 eFuses (TPS16630, 31 mOhm each) | - | 0.0 W | 2.8 W |
| Whole board | 328 / 872 W out | 15 W | 41 W |

| Cooling | Board average rise, typical | Board average rise, peak | Verdict |
|---|---|---|---|
| None (still air, open frame) | 30 C | 80 C | OK for light loads only; hot spots run 20-30 C above the average |
| One 120 mm fan blowing down | 10 C | 28 C | Recommended: keeps every part well inside its rating at full load |

A 10 C air temperature rise at peak load needs only about 7 CFM, and a 120 mm fan moves 40-70 CFM, so one fan is plenty even when it's partly blocked. Inside a closed robot body, give the warm air a way out: vents on the side opposite the fan, or the robot's own fan pulling air through.

**Do the MOSFETs need heatsinks? No.** Every MOSFET on this board is a surface-mount power package (SuperSO8 / SON 5x6, and one D2PAK) that cools through its **bottom** metal pad into the 2 oz copper pours, the thermal vias and the inner planes. A heatsink stuck on top touches only the plastic, which barely conducts heat, so it does almost nothing. The copper area and the air flowing over the board do the cooling. Estimated junction temperatures with the board in 40 C air (worst case inside the robot):

| MOSFET | Part (package) | Loss typical / peak | Tj typical, no fan | Tj peak, no fan | Tj peak, with fan |
|---|---|---|---|---|---|
| Q101 reverse-polarity | CSD18540Q5B (SON 5x6) | 0.49 / 2.27 W | 60 C | 131 C | 113 C |
| Q102 hot-swap | CSD19536KTT (D2PAK) | 0.61 / 2.81 W | 61 C | 138 C | 119 C |
| Q201/Q301 Jetson buck high-side | BSC028N06LS3 (SuperSO8) | 0.30 / 0.73 W | 52 C | 69 C | 58 C |
| Q204/Q304 Jetson boost high-side (on) | BSC028N06LS3 (SuperSO8) | 0.08 / 0.31 W | 43 C | 53 C | 48 C |
| Q501 12 V sensor high-side | BSC028N06LS3 (SuperSO8) | 0.60 / 1.14 W | 64 C | 86 C | 69 C |
| Q502 12 V sensor low-side | BSC028N06LS3 (SuperSO8) | 0.14 / 0.38 W | 45 C | 55 C | 50 C |
| Q401 12 V display high-side | BSC028N06LS3 (SuperSO8) | 0.41 / 0.91 W | 56 C | 77 C | 63 C |

All of them stay far below their 150-175 C rating at typical load, even without the fan. The two input MOSFETs, Q101 and Q102, are the only ones that get warm, and only if the board draws the full 30 A for minutes at a time. The motors don't run through this board, so the realistic draw is 12-15 A, and at that current they stay around 60 C. If you ever run near 30 A for long periods, point a little airflow at the top-left corner (the input area). The INA238 next to the input shunt reads that corner's temperature, and fan_control.py warns at 85 C.

![Estimated losses on the board (orange = typical, red = peak) and the 120 mm fan footprint.](img/thermal_map.png)

*Estimated losses on the board (orange = typical, red = peak) and the 120 mm fan footprint.*

**Fan bracket (new part).** A 120 mm, 12 V fan sits on a bracket over the converter area, blowing down onto the board. The bracket bolts to the four corner mounting holes through M3 x 20 mm hex standoffs, which clears the tallest part (the 10.5 mm electrolytic capacitors) by about 8 mm. The fan's top is 50 mm above the board. A finger guard is built into the bracket under the fan. Files are in **mechanical/**:

- fan_bracket_120mm.stl: for 3D printing in PETG or ABS, 3 mm thick. It's 199 x 159 mm, so print it on a bed of 230 mm or more, or have it laser-cut.
- fan_bracket_120mm_outline.dxf: for laser cutting from 3 mm acrylic or 2 mm aluminium. If you use aluminium, bolt it through nylon standoffs, since the board's corner holes are GND.
- fan_bracket_120mm.step and fan_bracket_assembly.step: CAD files. The assembly (bracket, 120 mm fan, 4 standoffs) uses the same coordinates as manriix-power_3D.step, so the two line up when you open them together.
- Hardware: 4 x M3 x 20 mm male-female hex standoffs (they thread through H1-H4 into the board's chassis standoffs), 4 x M3 x 6 mm screws, 4 x M4 (or M4.5 self-tapping) fan screws, 1 x 120 x 120 x 25 mm 12 V fan (0.15-0.3 A, 2-wire, ball bearing for a vibrating robot).

![Exploded view: one circuit board, four brass standoffs, the grey fan bracket (a 3 mm plastic or aluminium frame with a built-in finger guard, not a second circuit board) and the fan.](img/fanx_side.png)

*Exploded view: one circuit board, four brass standoffs, the grey fan bracket (a 3 mm plastic or aluminium frame with a built-in finger guard, not a second circuit board) and the fan.*

![Board with the fan bracket, fan and standoffs (3D model).](img/cool_iso.png)

*Board with the fan bracket, fan and standoffs (3D model).*

![Side view: the standoffs keep the bracket 20 mm above the board, clear of every part, so every XT30 connector stays reachable.](img/cool_side.png)

*Side view: the standoffs keep the bracket 20 mm above the board, clear of every part, so every XT30 connector stays reachable.*

**Powering and controlling the fan.** Plug the fan into the **FAN** XT30 port (J721, bottom edge). That port has its own 1 A eFuse, switched by SW_FAN (I/O expander 0x20, port 0 bit 2) and reporting faults on FLT_FAN (expander 0x22, port 0 bit 2). It is **on by default** at power-up, so the fan runs even if no software is running. The six INA238 current monitors also measure their own die temperature (+/-1 C), and they sit next to the input path, both Jetson rails, both 12 V rails and the 5 V rail, so they double as six board temperature sensors. tools/fan_control.py runs on the Jetson: it reads all six over USB and turns the fan on at 45 C and off at 38 C. It fails safe (fan on if any sensor stops answering), warns at 85 C, and reports a fan fault.

**If the robot body is sealed** (no airflow at all), add a second path: mount the board on a 2-3 mm aluminium plate with a 1 mm silicone thermal pad under the converter area (x 44-182 mm). Trim the connector and lug leads underneath to 1.5 mm and cut the pad around them. This roughly doubles the heat the board can shed without a fan.

## 8c. Battery input: connector and wiring

**On the board:** J101 (VBAT+) and J102 (VBAT-) are M5 plated through-holes. The battery cable is crimped to M5 ring lugs and bolted through the board. A bolted lug carries the full 30 A with almost no loss, it can't vibrate loose (spring washer), and it costs nothing extra. Within 7 mm of J101 the copper on both sides is VBAT+ only, so a lug, washer or nut can't bridge to GND even if the solder mask gets scratched. The silkscreen shows the torque (M5 2.5 Nm).

![Bolt stack for each battery lug.](img/lug_stack.png)

*Bolt stack for each battery lug.*

**Quick disconnect:** fit an **XT90** pair in the battery cable, not on the board. AMASS rates the XT90 at 40-45 A continuous and the XT60 at 30 A continuous. XT60 is right at this board's 30 A fuse limit, so XT90 gives margin. Put the female (shrouded) half on the battery side so the live pins can't be touched. The XT90 is keyed, so it also prevents reverse connection; the board's reverse-polarity FET is only a backup.

![Recommended battery harness and fan wiring.](img/harness.png)

*Recommended battery harness and fan wiring.*

| Item | Recommended part | Why |
|---|---|---|
| Main fuse | 30 A MIDI or ANL fuse in a holder, within 150 mm of the BMS | Protects the cable; the board's 32 A hot-swap breaker protects the board |
| Switch | DC-rated isolator or E-stop, 40 A or more | Cuts power for service and in an emergency |
| Connector | XT90 pair (female on the battery side) | Keyed, quick-disconnect, 40-45 A continuous |
| Cable | 6 mm2 / 10 AWG silicone, red + black, 1 m or less, twisted | About 5 C rise at 30 A; flexible for a moving robot |
| Lugs | M5 ring lugs for 6 mm2, crimped (not soldered), heat-shrink sleeve | Crimped lugs survive vibration |
| Hardware | M5 x 12 bolt, 2 flat washers, 1 spring washer, nut; 2.0-2.5 N m | Clamps the lug to the pad without crushing the board |

- Order: crimp the lugs, fit the heat-shrink, bolt the lugs on, check polarity with a meter, then plug in the XT90 with the main switch off.
- Tie the cable to the chassis within 50 mm of the board so its weight and vibration don't load the lugs.
- Keep the + and - wires side by side (twisted) all the way from the BMS to the board.
- First power-on: use a bench supply at 24 V with a 2 A limit before connecting the battery. Check that BUS_PG reads good and the input INA238 reads about 24 V.
- The full cooling and harness shopping list is in mechanical/cooling_and_harness_parts.csv.
- In the robot, leave at least 10 mm under the board (the through-hole pins stick out 3.3 mm) and mount it on all five M3 holes (H1-H5).

## 8d. Assembly, step by step

How everything goes together in the robot. The pictures come from the 3D models in mechanical/. Open manriix-power_3D.step, fan_bracket_assembly.step and the assembly_*.step files together in FreeCAD or Fusion 360; they share one coordinate system, so they line up. The grey plate stands in for the robot's chassis.

![Finished assembly: battery cable on the M5 lugs (left), XT30 output cables (Jetsons top, 24 V / AUX bottom), 12V-A / 12V-B / 5V into three blade-fuse boxes (right), and the fan wired to the FAN port.](img/full_iso.png)

*Finished assembly: battery cable on the M5 lugs (left), XT30 output cables (Jetsons top, 24 V / AUX bottom), 12V-A / 12V-B / 5V into three blade-fuse boxes (right), and the fan wired to the FAN port.*

| Step | What to do | Hardware |
|---|---|---|
| 1 | Fit five M3 x 10 mm standoffs to the chassis at the board's H1-H5 hole positions (drill template: the board outline DXF or the STEP). | 5 x M3 x 10 mm hex standoffs (nylon if the chassis must stay isolated), 5 x M3 screws under the chassis |
| 2 | Lay the board on the standoffs and screw it down at the centre hole H5 only. H1-H4 get screwed in step 5 through the fan standoffs. | 1 x M3 x 6 mm screw (H5) |
| 3 | Battery: crimp M5 ring lugs on the 6 mm2 red/black pair, fit heat-shrink, bolt them through J101 (+, red) and J102 (-, black), torque to 2.0-2.5 N m. Fit the XT90 (male on this cable). Check polarity with a meter before you plug in. | 2 x M5 x 12 bolts, washers, spring washers, nuts; XT90 pair |
| 4 | Outputs: plug the XT30 cables in. 12V-A, 12V-B and 5V go to their fuse boxes (one per voltage, with a GND bus bar); 19V-1 / 19V-2 go to the Jetsons through a 10 A inline fuse each; 24V-1 / 24V-2 and AUX-1 / AUX-2 go to their devices. | 10 x XT30 male plugs, 1.5 mm2 wire (12 V), 1.0 mm2 (5 V, 24 V, AUX), 3 x blade-fuse boxes |
| 5 | Fan: screw four M3 x 20 mm male-female standoffs down through H1-H4 into the 10 mm standoffs underneath (this also clamps the board), screw the bracket on top, then fix the 120 mm fan to the bracket so it blows down. | 4 x M3 x 20 mm male-female standoffs, 4 x M3 x 6 mm screws, 4 fan screws |
| 6 | Plug the fan's XT30 lead into FAN (bottom edge, right-most). Connect USB-C to Jetson-1 and run tools/fan_control.py. | XT30 male on the fan lead, USB-C cable |

![Step 1 - standoffs on the chassis.](img/asm1_iso.png)

*Step 1 - standoffs on the chassis.*

![Step 2 - board on the standoffs.](img/asm2_iso.png)

*Step 2 - board on the standoffs.*

![Step 3 - battery cable bolted to J101 / J102, XT90 quick-disconnect at the end.](img/asm3_iso.png)

*Step 3 - battery cable bolted to J101 / J102, XT90 quick-disconnect at the end.*

![Step 4 - output cables and the three fuse boxes.](img/asm4_iso.png)

*Step 4 - output cables and the three fuse boxes.*

![Step 5 - fan standoffs, bracket and fan (shown lifted).](img/asm5_iso.png)

*Step 5 - fan standoffs, bracket and fan (shown lifted).*

![Step 6 - fan in place and wired to the FAN port.](img/asm6_iso.png)

*Step 6 - fan in place and wired to the FAN port.*

- Power-up order: main switch off, plug in the XT90, switch on. The board starts its 3.3 V, then the rails, with the eFuse ports in their power-up state (24 V and FAN on, AUX off).
- Leave at least 30 mm of open space at the board's sides so the fan's air can escape.
- Keep cables away from the fan bracket opening, and tie them down so vibration can't pull on the XT30 plugs.

## 9. Bill of materials

343 parts in 137 lines. Same data as manriix-power_BOM_draft.csv. The JLCPCB version (fab/manriix-power_BOM_JLCPCB.csv) groups the same parts into 114 lines with manufacturer part numbers; JLCPCB's BOM tool fills in the LCSC numbers when you upload it, and you confirm each match (check stock of the LM51772, LM5177 and TPS16630 first).

| Refs | Qty | Value / part | Footprint | Notes |
|---|---|---|---|---|
| C101, C103 | 2 | 100nF 100V X7R | C_0805_2012Metric |  |
| C102, C104 | 2 | 100nF 25V X7R | C_0603_1608Metric |  |
| C105, C106 | 2 | 220uF 50V alu | CP_Elec_10x10.5 |  |
| C107, C108, C207, C208, C209, C210, C307, C308, C309, C310, C408, C409, C410, C411, C508, C509, C510, C511, C910, C911, C960, C961 | 22 | 4.7uF 100V X7R | C_1210_3225Metric |  |
| C201, C301 | 2 | 47nF 25V C0G | C_0603_1608Metric |  |
| C202, C302 | 2 | 47nF (prelim) | C_0603_1608Metric | Bench-verify loop |
| C203, C303 | 2 | 1nF (prelim) | C_0603_1608Metric | Bench-verify loop |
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
| C601 | 1 | 4.7nF C0G (C5) | C_0603_1608Metric |  |
| C602 | 1 | 47pF C0G (C8) | C_0603_1608Metric |  |
| C603 | 1 | 100nF 25V X7R (BOOT) | C_0603_1608Metric |  |
| C604, C605, C606, C607, C801 | 5 | 2.2uF 100V X7R | C_1210_3225Metric |  |
| C608, C609, C610 | 3 | 47uF 10V X7R | C_1210_3225Metric |  |
| C701, C711, C721, C731, C741 | 5 | 22nF 50V (dVdT) | C_0603_1608Metric |  |
| C702, C712, C722, C732, C742 | 5 | 100nF 50V | C_0805_2012Metric |  |
| C802 | 1 | 100nF 100V | C_0805_2012Metric |  |
| C803 | 1 | 2.2nF 50V X7R (BST, exact) | C_0603_1608Metric | Must be 2.2 nF (TI) |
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
| D102, D602 | 2 | B560C 60V 5A | D_SMC |  |
| D201, D301 | 2 | SMBJ20A | D_SMB |  |
| D401, D501 | 2 | SMBJ14A | D_SMB |  |
| D601 | 1 | SMBJ6.0A | D_SMB |  |
| J101 | 1 | VBAT+ M5 lug | MountingHole_5.3mm_M5_Pad_Via |  |
| J102 | 1 | VBAT- M5 lug | MountingHole_5.3mm_M5_Pad_Via |  |
| J201, J301, J701, J711, J721, J731, J741, J791, J792, J793 | 10 | XT30PW-F | AMASS_XT30PW-F_1x02_P2.50mm_Horizontal | AMASS XT30PW-F, female board-mount, 15 A continuous; check + mark matches the silkscreen |
| J801 | 1 | USB-C to Jetson-1 (USB 2.0) | USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A |  |
| J802 | 1 | I2C ext (3V3 SDA SCL GND) | JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal |  |
| L201, L301, L401, L501 | 4 | 6.8uH Isat>=20A XAL1510-682 | L_Coilcraft_XAL1510-682 | Or equivalent 6.8 uH, Isat >= 20 A, DCR <= 6 mOhm |
| L601 | 1 | 6.8uH Isat>=8A XAL6060-682 | L_Coilcraft_XAL6060-XXX |  |
| L801 | 1 | 22uH Isat>=1A SRN6045TA | L_Bourns_SRN6045TA |  |
| L901, L951 | 2 | 6.8uH Isat>=15A XAL1010-682 | L_Coilcraft_XAL1010-XXX |  |
| Q101 | 1 | CSD18540Q5B 60V | TDSON-8-1 |  |
| Q102 | 1 | CSD19536KTT (check SOA) | TO-263-2 | SOA checked: OK |
| Q201, Q202, Q203, Q204, Q301, Q302, Q303, Q304, Q901, Q902, Q903, Q904, Q951, Q952, Q953, Q954 | 16 | BSC028N06LS3 60V LL | TDSON-8-1 |  |
| Q401, Q402, Q501, Q502 | 4 | BSC028N06LS3 60V | TDSON-8-1 |  |
| R101, R102 | 2 | 3m 1% 2512 >=1W | R_2512_6332Metric |  |
| R103, R907, R908, R957, R958 | 5 | 10R | R_0603_1608Metric |  |
| R104 | 1 | 95.3k 1% | R_0603_1608Metric |  |
| R105 | 1 | 14.3k 1% | R_0603_1608Metric |  |
| R106 | 1 | 47.5k 1% | R_0603_1608Metric |  |
| R107, R722 | 2 | 4.02k 1% | R_0603_1608Metric |  |
| R108, R802 | 2 | 15.0k 1% | R_0603_1608Metric |  |
| R109 | 1 | 100k | R_0603_1608Metric |  |
| R201, R301, R401, R501, R801, R805, R901, R951 | 8 | 100k 1% | R_0603_1608Metric |  |
| R202, R302 | 2 | 9.31k 1% | R_0603_1608Metric |  |
| R203, R303 | 2 | 121k 1% | R_0603_1608Metric |  |
| R204, R304 | 2 | 113k 1% | R_0603_1608Metric |  |
| R205, R305 | 2 | 16.2k 1% | R_0603_1608Metric |  |
| R206, R306 | 2 | 4.7k (prelim) | R_0603_1608Metric | Bench-verify loop |
| R207, R307 | 2 | 84.5k 1% | R_0603_1608Metric |  |
| R208, R308 | 2 | 4.70k 1% | R_0603_1608Metric |  |
| R209, R309, R408, R508, R807, R810, R813, R814, R815, R816, R830, R905, R955 | 13 | 10k | R_0603_1608Metric |  |
| R210, R310 | 2 | 3m 1% 2512 (RCS) | R_2512_6332Metric |  |
| R211, R311, R410, R510 | 4 | 2m 1% 2512 (INA238 shunt) | R_2512_6332Metric |  |
| R402, R502 | 2 | 7.50k 1% | R_0603_1608Metric |  |
| R403, R503 | 2 | 33.2k 1% | R_0603_1608Metric |  |
| R404, R504 | 2 | 33.2k 1% (RFB1) | R_0603_1608Metric |  |
| R405, R505 | 2 | 2.37k 1% (RFB2) | R_0603_1608Metric |  |
| R406, R506 | 2 | 23.7k (RC1) | R_0603_1608Metric |  |
| R407, R507 | 2 | 1.82k (RC2) | R_0603_1608Metric |  |
| R409 | 1 | 154R 1% (RILIM) | R_0603_1608Metric |  |
| R509 | 1 | 182R 1% (RILIM) | R_0603_1608Metric |  |
| R601 | 1 | 442k 1% (R1) | R_0603_1608Metric |  |
| R602 | 1 | 33.2k 1% (R2) | R_0603_1608Metric |  |
| R603 | 1 | 243k 1% (RT) | R_0603_1608Metric |  |
| R604 | 1 | 54.9k 1% (R5) | R_0603_1608Metric |  |
| R605 | 1 | 10.2k 1% (R6) | R_0603_1608Metric |  |
| R606 | 1 | 16.9k (R4) | R_0603_1608Metric |  |
| R607 | 1 | 5m 1% 2512 (INA238 shunt) | R_2512_6332Metric |  |
| R608 | 1 | 100k (PG_5V from INA/EN) | R_0603_1608Metric |  |
| R701, R711 | 2 | 243k 1% | R_0603_1608Metric |  |
| R702, R712 | 2 | 7.15k 1% | R_0603_1608Metric |  |
| R703, R713, R723, R733, R743, R902, R952 | 7 | 10.0k 1% | R_0603_1608Metric |  |
| R704, R714 | 2 | 3.01k 1% (ILIM) | R_0603_1608Metric |  |
| R705, R715, R725 | 3 | 100k (default ON) | R_0603_1608Metric |  |
| R721 | 1 | 102k 1% | R_0603_1608Metric |  |
| R724 | 1 | 17.8k 1% (ILIM) | R_0603_1608Metric |  |
| R731, R741 | 2 | 158k 1% | R_0603_1608Metric |  |
| R732, R742 | 2 | 45.3k 1% | R_0603_1608Metric |  |
| R734, R744 | 2 | 3.57k 1% (ILIM) | R_0603_1608Metric |  |
| R735, R745 | 2 | 100k (default OFF) | R_0603_1608Metric |  |
| R803 | 1 | 20.5k 1% (RON) | R_0603_1608Metric |  |
| R804 | 1 | 0.2R (ripple ESR) | R_0603_1608Metric |  |
| R806 | 1 | 57.6k 1% | R_0603_1608Metric |  |
| R808 | 1 | 5.1k (CC1) | R_0603_1608Metric |  |
| R809 | 1 | 5.1k (CC2) | R_0603_1608Metric |  |
| R811 | 1 | 2.2k (SDA pull-up) | R_0603_1608Metric |  |
| R812 | 1 | 2.2k (SCL pull-up) | R_0603_1608Metric |  |
| R903, R953 | 2 | 78.7k 1% (RT) | R_0603_1608Metric |  |
| R904, R954 | 2 | 7.32k (RCOMP) | R_0603_1608Metric | Bench-verify loop |
| R906, R956 | 2 | 4m 1% 2512 (RCS) | R_2512_6332Metric |  |
| R909, R959 | 2 | 10m 1% 2512 (RISNS) | R_2512_6332Metric |  |
| R910, R960 | 2 | 0R (ISNS sense to VOUT) | R_0603_1608Metric |  |
| RN801 | 1 | 4x10k | R_Array_Convex_4x0603 |  |
| U101 | 1 | LM74700-Q1 (DBV) |  |  |
| U102 | 1 | LM5069MM-2 |  |  |
| U201, U301 | 2 | LM5177DCPR |  |  |
| U401, U501 | 2 | LM5145RGYR |  |  |
| U601 | 1 | TPS54560BDDAR | Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias |  |
| U701, U711, U721, U731, U741 | 5 | TPS16630RGER |  |  |
| U801 | 1 | LM5164DDAR |  |  |
| U802 | 1 | USBLC6-2SC6 |  |  |
| U803 | 1 | MCP2221A-I/SL |  |  |
| U804 | 1 | TCA9535PWR (0x20) |  |  |
| U805 | 1 | TCA9535PWR (0x21) |  |  |
| U806 | 1 | TCA9535PWR (0x22) |  |  |
| U810 | 1 | INA238AIDGSR 0x40 |  |  |
| U811 | 1 | INA238AIDGSR 0x41 |  |  |
| U812 | 1 | INA238AIDGSR 0x42 |  |  |
| U813 | 1 | INA238AIDGSR 0x43 |  |  |
| U814 | 1 | INA238AIDGSR 0x44 |  |  |
| U815 | 1 | INA238AIDGSR 0x45 |  |  |
| U901, U951 | 2 | LM51772RHAR |  |  |

## 10. Design verification (done without a bench)

Everything here was checked in software from the KiCad files and TI datasheets. KiCad's own ERC is not available in this workspace (KiCad 7 command line), so an equivalent rule check was scripted against the exported netlist and the symbol pin types.

| Electrical rule | Violations |
|---|---|
| duplicate references | 0 |
| pin left unconnected without a no-connect flag | 0 |
| net with a single pin | 0 |
| power input not driven (needs power output or PWR_FLAG) | 0 |
| two outputs driving one net | 0 |
| no footprint | 0 |
| footprint not found in library | 0 |
| symbol pin has no footprint pad | 0 |

| Chip | Footprint | Source |
|---|---|---|
| LM5177 (DCP0038A) | manriix:TI_DCP0038A_HTSSOP-38-1EP...EP2.9x4.7mm_ThermalVias | Built from TI land pattern: 38 x 0.3 x 1.5 mm pads, 5.8 mm row span, 2.9 x 4.7 mm thermal pad |
| LM51772 (RHA0040P) | manriix:Texas_RHA0040P_VQFN-40...EP3.3x3.3mm_ThermalVias | KiCad RHA0040D outline with the 3.3 mm exposed pad from TI drawing 4226761 |
| TPS16630 (RGE0024H) | Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm_ThermalVias | Official KiCad footprint, matches TI 2.7 mm land pattern |
| 5 V regulator | TPS54560B on Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm | Official KiCad footprint (replaces LM76005) |
| All 343 parts | every symbol pin has a pad on its footprint | scripted check, 0 errors |

| Open item | Check | Result |
|---|---|---|
| Q102 hot-swap SOA | CSD19536KTT: 100 V, 2.4 mOhm max, D2PAK, RthJC 0.4 C/W; TI lists hot swap as an application. Start-up needs 100 W for ~5 ms: even using the full DC RthJC the junction rises only ~40 C above the case | PASS with large margin |
| LM5145 compensation (pages 5-6) | Python model of the type-III loop with the 15x line feed-forward: nominal fc 32 kHz, phase margin 70 deg, gain margin 28 dB; worst case over cap tolerance / ESR 4-20 mOhm / load 0.5-12 A: 47 deg | PASS |
| TPS54560B compensation (page 7) | Same VOUT, output caps and compensation as TI's lab-verified example | PASS |
| LM5164 support parts (page 9) | CBST must be exactly 2.2 nF 50 V X7R (TI); Type-1 ripple 66 mV >= 55 mV needed; EN 100k / 15k -> 3.3 V starts first | PASS (values fixed) |
| LM5177 / LM51772 compensation | Current-mode buck-boost loops need TI's calculator (login) or a bench Bode plot | OPEN - measure at bring-up |

## 10b. Open items and risks

| # | Item | Action |
|---|---|---|
| 1 | LM5177 / LM51772 compensation | Bench Bode plot (or TI calculator) at bring-up; values are TI-example based |
| 2 | LCSC / JLCPCB stock | Confirm the matched LCSC parts and stock at upload; pre-order scarce TI parts |
| 3 | BMS charge-FET opening during regen | Input TVS kept; consider more bus bulk capacitance |
| 4 | 5 V catch diode heat (~2 W at 3.5 A) | Copper pour in layout; or swap to a synchronous part later |

## 11. Next steps

- Route the 39 remaining connections in KiCad (section 8 lists them by net), re-run DRC, then File > Fabrication Outputs to regenerate the Gerbers.
- Review the autorouted layout in KiCad against the checklist in section 8 (hot loops, Kelvin sense lines, switch nodes). Fix anything by hand, then re-run DRC.
- Order from JLCPCB: upload fab/manriix-power_gerbers_JLCPCB.zip (4 layers, 1.6 mm, 2 oz outer / 1 oz inner, ENIG), then the BOM and CPL files for assembly. Confirm each LCSC match and the part rotations in the preview.
- Buy the off-board parts locally: M5 ring lugs, 30 A inline fuse, battery and output cable, USB-C cable.
- Bring-up: power each rail from a current-limited bench supply before connecting any load; Bode-check the LM5177 and LM51772 loops.
- Then the separate signal-distribution PCB.

## 12. Version control

The project lives at github.com/naseef139/Power-Distribution-PCB. Run **git pull** in ~/Documents/Manriix-AMR-docs/Power-PCB to get the latest commit. The scripts that generate the schematic, layout, BOM and this guide are in the tools/ folder.

## Summary

The old board copied four SZBK07 bench modules, including their disabled current sensing, so it was replaced rather than patched. The new board takes the 30 A logic trunk through a TVS, reverse-polarity protection and a 32 A hot-swap breaker. From there it feeds two 19 V buck-boost rails for the Jetsons, two 12 V rails, a 5.1 V rail, two programmable AUX outputs and battery-bus outputs, all on XT30 sockets with per-rail telemetry the Jetson reads over USB. The 12 V and 5 V rails come out as common ports that feed external fuse boxes; the 24 V, AUX and fan ports keep electronic fuses. The schematic is complete and rule-checked. The 196 x 156 mm, 4-layer board is placed and routed with 0 clearance errors; 39 connections are left to route by hand. The JLCPCB Gerber, BOM and pick-and-place files are in fab/. Before ordering, finish those connections and review the layout in KiCad against section 8. Then order from JLCPCB, do the bring-up, and check the two buck-boost loops on the bench.

## Git commands (run in a terminal once GitHub is set up)
```bash
cd ~/Documents/Manriix-AMR-docs/Power-PCB
git init -b main
git add .
git commit -m "Power PCB rev A draft: input protection and Jetson 19 V rails"
git remote add origin https://github.com/<your-account>/<repo>.git
git push -u origin main
```
