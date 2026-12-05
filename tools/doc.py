import json, os, shutil
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, NextPageTemplate, KeepTogether)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
from PIL import Image as PILImage

IMG = "/tmp/doc/"
OUT = "/mnt/user-data/outputs/Power-PCB/"
DOCS = OUT + "docs/"
os.makedirs(DOCS + "img", exist_ok=True)
for f in ["block.png", "budget.png", "stackup.png", "floorplan.png", "old_board.png", "sch-1.png", "sch-2.png", "sch-3.png", "sch-5.png", "sch-7.png", "sch-8.png", "sch-9.png", "sch-10.png", "pcb_top.png", "pcb_blocks.png", "pcb_layers.png", "pcb_bottom.png", "pcb3d_iso.png", "pcb3d_iso2.png", "thermal_map.png", "cool_iso.png", "cool_side.png", "lug_stack.png", "harness.png"]:
    shutil.copy(IMG + f, DOCS + "img/" + f)
BOM = json.load(open("/tmp/bomrows.json"))
FUSE = json.load(open("/tmp/fuserows.json"))
ERC = json.load(open("/tmp/ercrows.json"))
BOMCOUNT = "%d parts in %d lines" % (sum(r[1] for r in BOM), len(BOM))
PCBS = json.load(open("/tmp/pcbstats.json"))
JLC_LINES = PCBS["jlc_lines"]
TH = json.load(open("/tmp/thermal.json")); FAN = json.load(open("/tmp/fan.json"))

# --------------------------------------------------------------- content (single source for .md and .pdf)
C = []
H1 = lambda t: C.append(("h1", t))
H2 = lambda t: C.append(("h2", t))
P = lambda t: C.append(("p", t))
B = lambda items: C.append(("ul", items))
T = lambda head, rows, widths=None: C.append(("table", head, rows, widths))
I = lambda f, cap, w=170: C.append(("img", f, cap, w))
BR = lambda: C.append(("br",))

H1("Manriix AMR power distribution board: design guide and progress log")
P("Rev A draft, 1 December 2026. This guide records what was reviewed, decided and designed for the robot's power PCB, how to navigate the KiCad project, and what is left to do. It is updated as each block is finished.")
T(["Item", "Status"], [
    ["Old LM25116 board review", "Done"], ["SZBK07 reference comparison", "Done"], ["Load list and power budget", "Done"],
    ["Architecture and part selection", "Done"], ["KiCad project, backup, board stackup", "Done"],
    ["Input protection schematic (page 2)", "Done (draft)"], ["Jetson-1 / Jetson-2 19 V schematics (pages 3-4)", "Done (draft, compensation preliminary)"],
    ["12 V display / 12 V sensor / 5 V rails (pages 5-7)", "Done (draft, compensation first-pass)"],
    ["2 x programmable AUX outputs, LM51772 (page 10)", "Done (draft, first-pass comp)"], ["Outputs (page 8): common ports + 5 eFuse ports, XT30", "Done (revised 2 Dec)"], ["Telemetry: USB-I2C bridge, I/O expanders, INA238s, 3.3 V (page 9)", "Done (draft)"],
    ["Electrical rule check, footprints, design verification", "Done"], ["JLCPCB BOM (MPNs) and pick-and-place file", "Done (LCSC numbers matched at upload)"], ["PCB placement and routing", "Placed; routed except %d connections to finish by hand (section 8)" % sum(n for _, n in PCBS["open"])], ["Fab outputs (Gerbers, drill, BOM, CPL)", "Generated (regenerate after the last connections are routed)"], ["JLCPCB order", "To do"],
    ["Bring-up and test plan", "To do"]], [110, 60])

H2("1. How to navigate the project")
P("Everything lives in <b>~/Documents/Manriix-AMR-docs/Power-PCB/</b>. Open <b>manriix-power.kicad_pro</b> in KiCad; in the Schematic Editor double-click a sheet box on the top page to enter it, and press Alt+Backspace (or the up-arrow in the toolbar) to go back up. Net labels with the same name are connected; global labels (with a flag outline) connect across sheets.")
T(["File", "What it is"], [
    ["manriix-power.kicad_pro", "Project - open this in KiCad"],
    ["manriix-power.kicad_sch", "Page 1 - top level, one box per block"],
    ["input_protection.kicad_sch", "Page 2 - TVS, reverse protection, hot-swap"],
    ["jetson1_19v.kicad_sch / jetson2_19v.kicad_sch", "Pages 3-4 - LM5177 19 V buck-boost rails"],
    ["rail_12v_display / rail_12v_sensor / rail_5v .kicad_sch", "Pages 5-7 - 12 V display, 12 V sensor, 5.1 V rails"],
    ["aux_outputs.kicad_sch", "Page 10 - AUX1 / AUX2 programmable outputs"],
    ["load_outputs.kicad_sch", "Page 8 - outputs: 3 common rail ports + 5 eFuse ports (XT30)"],
    ["telemetry.kicad_sch", "Page 9 - telemetry and control"],
    ["manriix-power.kicad_pcb", "Board - placed and fully routed, 6 layers"],
    ["fab/", "JLCPCB files: Gerber zip, BOM, CPL (pick-and-place)"],
    ["manriix-power_3D.step", "3D CAD model of the assembled board (STEP)"],
    ["mechanical/", "120 mm fan bracket (STL / DXF / STEP), fan and harness assembly STEP files, cooling and harness parts list"],
    ["tools/fan_control.py", "Fan thermostat for the Jetson (reads the INA238 temperatures, switches the fan)"],
    ["mechanical/", "Fan bracket (STEP / STL / DXF), fan assembly STEP, cooling and harness parts list"],
    ["tools/fan_control.py", "Fan thermostat for the Jetson (reads board temperatures over USB)"],
    ["manriix-power_schematic.pdf", "All schematic pages as a PDF"],
    ["manriix-power_BOM_draft.csv", "Draft bill of materials (" + BOMCOUNT + ")"],
    ["docs/Power-PCB_Design_Guide.pdf, docs/DESIGN_LOG.md", "This guide (PDF and Markdown)"],
    ["../Buck Converter_KiCad6_backup/", "Untouched copy of the old LM25116 project"]], [85, 85])

H2("2. Step log - what was done, in order")
T(["#", "Step", "Result"], [
    ["1", "Read the old Buck Converter project (schematic, PCB, BOM, fab files)", "4 x LM25116 channels on a 281 x 112 mm 2-layer board; critical defects found (section 3)"],
    ["2", "Compared with the SZBK07 module it copied and TI's reference circuit", "Most defects inherited from SZBK07; some added in the copy"],
    ["3", "Reviewed the clip-on heatsinks", "Live heatsinks (drain potential), missing clips, vibration risk"],
    ["4", "Collected the robot's load list from the component sheet and wiring diagram", "Power budget per rail (section 4)"],
    ["5", "Chose the architecture and parts, checked against TI datasheets", "19 V buck-boost x2, 12 V x2, 5 V, protected input, eFuses, telemetry"],
    ["6", "Installed KiCad, backed up the old project, created Power-PCB project", "4-layer 2 oz stackup, 9 hierarchical sheets"],
    ["7", "Calculated and drew input protection and both Jetson rails", "Values from datasheet equations, notes on each sheet"],
    ["8", "Checked connectivity with a netlist export", "286 pins, 0 mismatches, no accidental single-pin nets"],
    ["9", "Produced this guide, BOM, schematic PDF; Git repository initialised", "docs/ folder, first commit"],
    ["10", "Decided on adjustable outputs (section 5a)", "Main rails fixed; 2 programmable AUX outputs (LM51772) + 1 spare 24 V"],
    ["11", "Calculated and drew the 12 V display, 12 V sensor and 5.1 V rails", "Pages 5-7; full netlist re-check: 527 pins, 0 mismatches"],
    ["12", "Connected GitHub; pushed the project", "github.com/naseef139/Power-Distribution-PCB"],
    ["13", "Calculated and drew AUX1 / AUX2 programmable outputs", "Page 10; netlist re-check: 747 pins, 0 mismatches"],
    ["14", "Calculated and drew 15 eFuse load outputs", "Page 8; netlist re-check: 1197 pins, 0 mismatches"],
    ["15", "Drew telemetry and control; fixed an enable-name clash (eFuse switches renamed SW_*)", "Page 9; schematic complete: 1469 pins, 0 mismatches, no single-pin nets"],
    ["16", "Scripted electrical rule check; built/assigned the missing TI footprints; swapped the 5 V regulator to TPS54560B; verified SOA, LM5145 loop and LM5164 parts", "0 rule violations, every pin has a pad; section 10"],
    ["17", "JLCPCB BOM with manufacturer part numbers and a pick-and-place (CPL) file", "fab/ folder; LCSC numbers matched by JLCPCB's BOM tool at upload"],
    ["18", "Board outline, floorplan and placement of all parts (scripted, top side only)", "First 220 x 156 mm with 19 screw terminals; on 2 Dec revised to 196 x 156 mm, 343 parts, 10 XT30 outputs"],
    ["19", "Net classes, GND / VBUS planes, autorouting (Freerouting, about 1.5 h), a local gap-closing router, power pours, trace widening, stitching vias, silkscreen", "Section 8: 0 clearance errors, %d connections left for hand routing" % sum(n for _, n in PCBS["open"])],
    ["20", "Fab outputs and renders", "Gerbers + drill zip, BOM, CPL; board renders in this guide"],
    ["21", "3D STEP model, cooling design (fan bracket, thermal estimate, fan thermostat), battery lug safety copper and harness", "Sections 8b and 8c; mechanical/ folder"],
    ["22", "Outputs redesigned on request: XT30 connectors, common 12V-A / 12V-B / 5V ports for external fuse boxes, 5 eFuse ports; board re-placed and re-routed", "Section 5b; 0 clearance errors"]], [8, 80, 82])

H2("3. Why the old board was replaced")
I("old_board.png", "Old LM25116 board (copper + silkscreen): four copied SZBK07 channels, TO-220 FETs on clip heatsinks, hand-wound toroids.", 170)
T(["Severity", "Finding"], [
    ["Critical", "CS/CSG and the low-side FET source tied to GND: no cycle-by-cycle current limit or hiccup protection (inherited from SZBK07)."],
    ["Critical", "All 36 small capacitors are one 2.2 uF / 10 V part (CRAMP should be ~270 pF, CSS ~10 nF, CCOMP ~nF); C4 is 10 V across the output divider."],
    ["Critical", "DC+ / DC- input lugs had no net - power only entered through the small per-channel connectors."],
    ["Major", "Current sensed in the output negative lead: shared robot ground (USB, chassis) bypasses it."],
    ["Major", "No fuse, reverse-polarity, TVS or inrush protection; trimpot-set voltages drift with vibration."],
    ["Major", "Hand-wound toroid inductors; 2-layer 1 oz copper; no ceramic capacitors in the hot loop."],
    ["Major", "Clip heatsinks sit at drain potential (VIN / switch node), clips missing from the BOM, 38 mm tall."]], [22, 148])

H2("4. Loads and power budget")
T(["Rail", "Loads", "Peak", "Design"], [
    ["Jetson-1 19 V", "Jetson AGX Orin 64 GB dev kit", "7 A", "8 A"],
    ["Jetson-2 19 V", "Jetson AGX Orin 64 GB dev kit (+ ZED Link Quad on its board)", "7 A", "8 A"],
    ["12 V display", "2 x ViewSonic VA3209 (4 A each)", "8 A", "10 A"],
    ["12 V sensor", "ZED Link Quad 3 A, Unitree L1 2 A, USB3 hub 3 A, router 2 A, fans 1 A", "11 A fused / ~7 A real", "12 A (decision)"],
    ["5.1 V", "OAK-D Pro W 3 A, 6 x HC-SR04", "3.5 A", "5 A"],
    ["24 V outputs (24V-1, 24V-2)", "ZLAC AUX x2, bumper loop, future 24 V devices (via fuse box)", "< 0.5 A each today", "6 A eFuse each"],
    ["AUX1, AUX2 (approved)", "2 x LM51772 buck-boost, 5-24 V at the connector, set over I2C, current limit over I2C", "-", "up to 5 A each"]], [28, 90, 30, 22])
I("budget.png", "Planned peak load against converter design current per rail.", 160)
P("Worst case input is about 540 W: 23 A from a 25.6 V pack, 29 A from a nearly empty 20 V pack - just under the 30 A logic fuse. Realistic running load is 12-15 A. Motor current (ZLAC8030D, AK70) stays on the busbars and never crosses this PCB.")

H2("5. Architecture")
I("block.png", "Power chain: busbar -> input protection -> protected VBUS -> five converters -> switchable per-load outputs, all monitored.", 170)
T(["Block", "Part", "Why (datasheet limits)"], [
    ["Surge clamp", "SMDJ33CA (bidirectional TVS)", "33 V standoff above 29.2 V full charge; clamps ~53 V, below the 60 V ICs"],
    ["Reverse polarity", "LM74700-Q1 + 60 V N-FET", "3.2-65 V ideal-diode controller, 20 mV drop"],
    ["Hot-swap / breaker", "LM5069-2", "9-80 V, adjustable current limit, power limit, UV/OV, auto-retry"],
    ["Jetson 19 V x2", "LM5177", "4-switch buck-boost, 3.5-60 V in (85 V abs max): holds 19 V below 20 V pack"],
    ["12 V x2", "LM5145", "75 V sync buck controller, hiccup over-current protection"],
    ["5 V", "TPS54560B", "60 V, 5 A current-mode buck, standard HSOP-8 PowerPAD; built from TI's own 5 V / 5 A example (replaced the LM76005, whose WQFN footprint could not be verified)"],
    ["Outputs", "XT30 connectors; TPS1663 eFuse on the 24 V, fan and AUX ports", "Common rail ports feed external fuse boxes; battery-bus and AUX ports keep a 6 A eFuse, software on/off"],
    ["Telemetry", "INA238 x6 + TCA9535 x3 + MCP2221A", "85 V common mode, high-side sensing; Jetson reads/controls everything over USB-I2C, no board firmware"],
    ["Always-on 3.3 V", "LM5164", "100 V, 1 A COT buck straight from VBUS"]], [30, 45, 95])

H2("5a. Decision: adjustable outputs")
P("Question raised: should every output be adjustable in voltage and current, like the SZBK07 modules? Decision (1 Dec 2026): main loads stay fixed; two programmable AUX outputs and one spare switched 24 V output are added for future, unpredictable sensors.")
B(["<b>Main outputs stay fixed.</b> The Jetsons, cameras, monitors and LiDAR each accept one voltage. A fixed 0.1 % resistor divider cannot drift or be knocked; a trimpot or a software setting that goes wrong can put 24 V into a Jetson. Fixed rails are also simpler, more efficient and easier to protect with an output TVS sized just above the rail.",
   "<b>Current limits are already adjustable where it matters.</b> Every load output gets a TPS1663 eFuse (0.6-6 A limit set by one resistor) that the Jetson can switch off and on; the converters have their own hiccup limits; INA238s report every rail.",
   "<b>Spare output (approved):</b> one switched 24 V output with its own eFuse. Fixed 12 V / 5 V spares are not needed because the AUX outputs cover any voltage.",
   "<b>Two programmable AUX outputs (approved, page 10):</b> range 5-24 V at the connector (the eFuse needs at least 4.5 V; a 3.3 V device uses 5 V plus its own regulator). Each is an LM51772 four-switch buck-boost. TI specifies dynamic Vo programming via I2C from 3.3 V up to 48 V in 20 mV steps and an average current limit programmable from 0.5 A to 7 A in 50 mA steps. On this board it would default OFF at power-up, be limited to 3.3-24 V in firmware, and sit behind an eFuse whose over-voltage cut-off is set at about 25 V. Its 55 V input rating is close to the input TVS clamp, so this is checked during the page-10 design. Budget: the AUX outputs share the 30 A input limit, so firmware caps their combined power."])

H2("5b. Decision: common output ports, external fuse boxes and XT30 connectors")
P("Revised on 2 December 2026 at your request. Instead of one labelled port per device, the board now has <b>common ports per voltage</b>, and each port feeds an <b>external blade-fuse box</b> that spreads power to the devices. Every output connector is an <b>AMASS XT30</b>: it is keyed so it can't go in backwards, it holds better than a screw terminal on a vibrating robot, and it is rated <b>15 A continuous / 30 A momentary</b> (AMASS). That covers every port on the board, the 12 A 12V-B rail included.")
T(["Port", "Edge", "From", "Max current", "Protection on the board"], [
    ["19V-1, 19V-2", "top", "Jetson LM5177 rails", "8 A", "converter current limit + INA238; add a 10 A inline fuse in each Jetson cable"],
    ["12V-A", "right", "12 V display rail", "10 A", "LM5145 hiccup limit + INA238; feeds fuse box A"],
    ["12V-B", "right", "12 V sensor rail", "12 A", "LM5145 hiccup limit + INA238; feeds fuse box B"],
    ["5V", "right", "5.1 V rail", "5 A", "TPS54560B current limit + INA238; feeds fuse box C (or one fuse)"],
    ["24V-1, 24V-2", "bottom", "battery bus (VBUS)", "6 A each", "TPS16630 eFuse, switchable; the bus itself is limited only at 32 A, so these keep an eFuse"],
    ["AUX-1, AUX-2", "bottom", "LM51772, 5-24 V", "5 A each", "TPS16630 eFuse, OFF at power-up"],
    ["FAN", "bottom", "12 V sensor rail", "1 A", "TPS16630 eFuse, ON at power-up, switched by fan_control.py"]], [24, 14, 32, 20, 80])
B(["<b>Why the 24 V, AUX and FAN ports keep their eFuse.</b> The battery bus can deliver 32 A before the hot-swap trips, which would overheat an XT30 and the cable to a fuse box. The AUX ports are programmable, so an eFuse with over-voltage cut-off protects against a wrong setting. The fan port must be switchable.",
   "<b>No fuse slots on the board.</b> The fuses live in the external boxes, where you can change them and size each one for its device. The board protects the cable up to each box. The rail converters limit current and report it per rail through the INA238s. There's also a 30 A main fuse in the battery harness (section 8c).",
   "<b>Fuse boxes:</b> standard automotive ATO/ATC blade-fuse blocks with a negative (GND) bus bar, one per voltage. Feed each from its XT30 port with 1.5 mm2 (16 AWG) wire for 12V-A / 12V-B and 1.0 mm2 for 5V. Fit one fuse per device, rated at about 1.5 x the device's running current.",
   "<b>What you give up:</b> the board can no longer switch or fault-report individual 12 V / 5 V devices. A shorted device blows its own fuse in the box, and the rail keeps running. Rail-level current, voltage and power are still reported per rail."])

H2("6. Design calculations")
P("<b>Input protection (page 2)</b>")
T(["Parameter", "Equation / choice", "Result"], [
    ["Sense resistor", "R101 || R102 = 2 x 3 mOhm 2512", "1.5 mOhm"],
    ["Current limit", "VCL / RSNS = 48.5 / 55 / 61.5 mV", "32 / 37 / 41 A (min/typ/max)"],
    ["Circuit breaker", "105 mV / 1.5 mOhm", "~70 A"],
    ["Power limit", "RPWR = 1.3e5 x RSNS x (P - VDS x 1.18 mV / RSNS), P = 100 W", "15.0 k"],
    ["Start-up time", "C V^2 / 2P with ~700 uF bus", "3.0 ms"],
    ["Fault timer", "C = 1.5 x t x 85 uA / 4 V -> 100 nF", "4.7 ms"],
    ["UVLO", "R104 95.3k / R105 14.3k", "on 21.2 V, off 19.2 V"],
    ["OVLO", "R106 47.5k / R107 4.02k", "off 32.0 V, on 31.0 V"]], [32, 92, 46])
P("<b>Jetson 19 V buck-boost (pages 3 and 4)</b> - VIN 19.2-29.2 V (designed down to 16 V), 19.0 V at 8 A, 250 kHz.")
T(["Parameter", "Equation / choice", "Result"], [
    ["Frequency", "RT = (1/fsw - 20 ns) x 30.3 GOhm/s", "121 k -> 250 kHz"],
    ["Output voltage", "1.0 V x (1 + 84.5k / 4.70k)", "18.98 V"],
    ["Inductor", "buck ripple 3.9 A pp at 29.2 V, boost 1.5 A pp at 16 V", "6.8 uH, Isat >= 20 A"],
    ["Current sense", "38.5 mV / (10.74 A x 1.2)", "3 mOhm -> 12.8-19.5 A peak limit"],
    ["Slope comp.", "RSLOPE = L / RCS x 50e6 (RCS/L = 441 Hz, inside 100-1316 Hz)", "113 k"],
    ["CFG", "16.2 k", "spread spectrum on, hiccup on, PSM 15 %"],
    ["Soft start", "47 nF x 1 V / 10 uA", "4.7 ms"],
    ["Enable", "100k / 9.31k + MCU pull-down EN_Jx", "on above 15.2 V"],
    ["Compensation", "R206/C202/C203", "PRELIMINARY - TI calculator"]], [32, 92, 46])

P("<b>12 V display and 12 V sensor rails (pages 5 and 6)</b> - LM5145 voltage-mode sync buck, 300 kHz, same 6.8 uH inductor and 60 V FETs as the Jetson rails.")
T(["Parameter", "Equation / choice", "Result"], [
    ["Frequency", "RT = 1e4 / fsw(kHz)", "33.2 k -> 300 kHz"],
    ["Output voltage", "0.8 V x (1 + 33.2k / 2.37k)", "12.01 V"],
    ["Ripple", "(29.2 - 12) x 12 / (29.2 x 300k x 6.8u)", "3.5 A pp"],
    ["Current limit", "RILIM = (I_LIM - dI/2) x RDS(on) / 200 uA", "154 R -> 12 A (display), 182 R -> 13.9 A (sensor), +/-30 %"],
    ["UVLO / enable", "100k / 7.5k; MCU line EN_12VD / EN_12VS", "on 17.2 V"],
    ["Soft start", "12.5 nF per ms, 68 nF", "5.4 ms"],
    ["Type-III comp.", "f0 2.8 kHz, fc 30 kHz: RC1 23.7k, CC1 10n, CC2 47p, CC3 1.8n, RC2 1.82k", "first pass - verify"]], [32, 92, 46])
P("<b>5.1 V rail (page 7)</b> - TPS54560B, values from TI's 5 V / 5 A / 400 kHz design example.")
T(["Parameter", "Equation / choice", "Result"], [
    ["Output voltage", "0.8 V x (1 + 54.9k / 10.2k)", "5.11 V"],
    ["Frequency", "RT = 101756 x fsw^-1.008", "243 k -> 400 kHz"],
    ["Ripple", "(29.2 - 5.1) x 5.1 / (29.2 x 400k x 6.8u)", "1.55 A pp"],
    ["Compensation", "R4 16.9k, C5 4.7 nF, C8 47 pF with 3 x 47 uF (as TI example)", "TI lab-verified values"],
    ["UVLO / enable", "442k / 33.2k, EN 1.2 V, 3.4 uA hysteresis", "on 16.6 V, off 15.1 V"],
    ["Catch diode", "B560C 60 V 5 A (as TI example)", "~2 W at 3.5 A: copper pour"]], [32, 92, 46])

P("<b>AUX1 / AUX2 programmable outputs (page 10)</b> - LM51772 four-switch buck-boost, 3.3-24 V, up to 5 A, set over I2C.")
T(["Parameter", "Equation / choice", "Result"], [
    ["I2C address", "ADDR/SLOPE to GND / to VCC2", "0x6A (AUX1), 0x6B (AUX2)"],
    ["Output voltage", "internal FB (FB to VCC2): VOUT_TARGET1 x 10 mV", "1-24 V range, set 3.3-24 V"],
    ["Frequency", "RT = 1 / (32 pF x fsw)", "78.7 k -> 400 kHz"],
    ["Inductor", "buck 2.7 A pp worst case, boost 2.0 A pp (16 -> 24 V)", "6.8 uH, Isat >= 15 A"],
    ["Peak current sense", "45 mV / (8.9 A x 1.2)", "4 mOhm -> 11.3-13.8 A"],
    ["Average current limit", "RISNS 10 mOhm, 5-70 mV over I2C", "0.5-7 A (firmware max 5 A)"],
    ["Slope comp.", "RCS / (fsw x L) x 625", "0.92 (NVM default 0.875)"],
    ["Safety", "power-up defaults not trusted", "eFuse on page 8, OFF at power-up, OVP ~25 V"],
    ["Compensation", "from TI 20 V / 100 W example: 7.32k, 15 nF, 270 pF", "first pass - verify"]], [32, 92, 46])

P("<b>Outputs (page 8)</b> - common ports 12V-A, 12V-B and 5V come straight from their rails (each rail has its converter current limit and an INA238). The eFuse ports use one TPS16630 each: I_OL = 18 / R_ILIM(kOhm), UV and OV cut-off from a 3-resistor divider (R3 = 10.0k), dVdT 22 nF, auto-retry. Jetson outputs stay on the LM5177 limit (7-8 A is above the eFuse's 6 A).")
T(["Channel", "Load", "From", "Limit", "R_ILIM", "UV / OV", "R1 / R2 / R3", "Power-up"], FUSE, [17, 32, 22, 13, 15, 22, 34, 15])

P("<b>Telemetry and control (page 9)</b> - no firmware on the board: Jetson-1 drives the I2C bus through an MCP2221A USB-I2C bridge (Linux hid-mcp2221 driver).")
T(["I2C address", "Device", "Function"], [
    ["0x20", "TCA9535", "SW_* eFuse switches: 24V1, 24V2, FAN, AUX1, AUX2 = port 0 bits 0-4 (outputs)"],
    ["0x21", "TCA9535", "EN_* for J1, J2, 12VD, 12VS, 5V, AUX1, AUX2 (outputs, drive low only) + PG_* and BUS_PG (inputs)"],
    ["0x22", "TCA9535", "FLT_* for the 5 eFuse ports (port 0 bits 0-4) + PG_3V3 (inputs)"],
    ["0x40-0x45", "INA238 x6", "input, Jetson-1, Jetson-2, 12 V display, 12 V sensor, 5.1 V: current, voltage, power, die temperature"],
    ["0x6A / 0x6B", "LM51772", "AUX1 / AUX2 voltage, current limit and monitoring"]], [28, 28, 114])
T(["Parameter", "Equation / choice", "Result"], [
    ["3.3 V frequency", "RRON = VOUT x 2500 / fsw(kHz)", "20.5 k -> 400 kHz"],
    ["3.3 V output", "1.2 V x (1 + 100k / 57.6k)", "3.28 V"],
    ["3.3 V ripple", "(29.2 - 3.3) x 3.3 / (29.2 x 400k x 22u); 0.2 R ripple resistor", "0.33 A pp, ~65 mV"],
    ["Power-up state", "expander pins start as inputs", "hardware pull-ups / pull-downs decide"],
    ["USB", "USB-C (USB 2.0 device), 5.1 k CC, USBLC6 ESD", "to Jetson-1"]], [32, 92, 46])

H2("7. Schematics")
P("Pages 1, 2, 3, 5, 7, 8, 9 and 10 are shown here; every page is attached at full size at the end of this PDF and in manriix-power_schematic.pdf.")
I("sch-1.png", "Page 1 - top level.", 170)
I("sch-2.png", "Page 2 - input protection.", 170)
I("sch-3.png", "Page 3 - Jetson-1 19 V buck-boost (page 4 is identical with J2 nets).", 170)
I("sch-5.png", "Page 5 - 12 V display rail (page 6, 12 V sensor, is identical with 12VS nets and RILIM 182 R).", 170)
I("sch-7.png", "Page 7 - 5.1 V rail.", 170)
I("sch-8.png", "Page 8 - outputs: three common rail ports (12V-A, 12V-B, 5V) and five TPS16630 eFuse ports (24V-1, 24V-2, FAN, AUX-1, AUX-2), all on XT30 connectors.", 170)
I("sch-9.png", "Page 9 - telemetry and control.", 170)
I("sch-10.png", "Page 10 - AUX1 (top) and AUX2 (bottom) programmable outputs.", 170)

H2("8. PCB layout")
P("The layout was generated by script from the schematic, so it can be rebuilt after any schematic change. Footprints and nets come straight from the netlist. Large parts were anchored by hand in a floorplan, and an affinity placer put each small part next to the parts it connects to. Freerouting routed the board, and a post-processing step added the copper pours, stitching vias and silkscreen. Open it in KiCad (PCB Editor) to inspect or adjust anything.")
T(["Property", "Value"], [
    ["Size", "196 x 156 mm, 4 mm corner radius, 5 x M3 mounting holes (GND)"],
    ["Stackup", "6 layers, 1.6 mm, 2 oz outer / 1 oz inner (select at JLCPCB), ENIG"],
    ["Layer use", "F.Cu parts + power pours; In1 solid GND; In2 + In3 inner signal layers; In4 solid VBUS (24 V bus); B.Cu signals + GND pour"],
    ["Vias", "0.5 / 0.25 mm and 0.6 / 0.3 mm; some sit in SMD pads -> order epoxy-filled & capped vias"],
    ["eFuse pins 3-4", "TPS16630 NC pins 3-4 tied to the input (TI: NC to P_IN has no effect) so IN pins 1-5 form one bar"],
    ["Assembly", "All parts on the top side (single-sided SMT + 10 XT30 connectors)"],
    ["Net classes", "Power (%d nets): routed at 0.3 mm so they can reach fine-pitch pins, then widened up to 2 mm wherever clearance allows and covered by copper pours; Drive 0.3 mm (%d nets); Default 0.2 mm; 0.2 mm clearance" % (PCBS["n_power"], PCBS["n_drive"])],
    ["Routed", "%s tracks, %s vias (%s stitching), %s copper pour zones" % (PCBS["tracks"], PCBS["vias"], PCBS["stitch"], PCBS["zones"])],
    ["DRC", PCBS["drc_summary"]]], [35, 135])
if PCBS["open"]:
    P("<b>Connections still open.</b> The autorouter left %d connections unrouted. They show as ratsnest lines in KiCad: route them by hand (press X on a pad), then re-run DRC. Almost all of them sit at the fine-pitch pins of the six regulator controllers (U201/U301 LM5177, U401/U501 LM5145, U901/U951 LM51772): gate-drive (HO/LO/HB/SW), soft-start, compensation and their GND pads. Route these by hand with short, direct tracks; gate-drive loops should be kept as short as possible anyway." % sum(n for _, n in PCBS["open"]))
    T(["Net", "Open connections"], [[n, str(c)] for n, c in PCBS["open"][:25]] + ([["(others)", str(sum(c for _, c in PCBS["open"][25:]))]] if len(PCBS["open"]) > 25 else []), [120, 50])
I("pcb_top.png", "Top side (rendered from the Gerber layers: ENIG pads, green mask, white silkscreen).", 170)
I("pcb3d_iso.png", "3D model of the assembled board (manriix-power_3D.step), seen from the battery-input corner.", 170)
I("pcb3d_iso2.png", "3D model from the output side: 12V-A, 12V-B and 5V on the right edge; 24V-1, AUX-1, 24V-2, AUX-2 and FAN on the bottom edge; 19V-1 and 19V-2 on the top edge. All outputs are yellow XT30 sockets.", 170)
P("<b>3D CAD model.</b> manriix-power_3D.step is the fully assembled board as a STEP solid model, with all 343 parts on it. Open it in FreeCAD, Fusion 360, SolidWorks or Onshape to place the board in the robot's frame and check heights and connector clearances. Most parts use KiCad's library models. The XAL inductors, the USB-C socket and three TI QFN packages use simple body blocks at the datasheet size, so their outlines are correct but not their detail. The tallest parts are the 10 mm power inductors and the 10.5 mm electrolytic capacitors. KiCad's own 3D viewer (View > 3D Viewer) shows the same board.")
I("pcb_blocks.png", "Floorplan: power flows from the battery lugs (left) through input protection into the converters, then out to the labelled XT30 outputs on the top, bottom and right edges.", 170)
I("pcb_layers.png", "Signal layers: F.Cu (top), In2.Cu and In3.Cu (inner signals), B.Cu (bottom). In1.Cu is a solid GND plane and In4.Cu a solid VBUS plane (not shown).", 170)
I("pcb_bottom.png", "Bottom side (seen from below).", 170)
P("<b>Outputs.</b> Every output is an AMASS XT30 socket (female on the board, so no live pins are exposed). Pin 1 is + (marked + on the silkscreen) and pin 2 is GND. Top edge: 19V-1 and 19V-2 (Jetsons, 8 A). Right edge: 12V-A (display rail, 10 A), 12V-B (sensor rail, 12 A) and 5V (5 A): these are common ports that feed external fuse boxes. Bottom edge: 24V-1 and 24V-2 (battery bus, 6 A eFuse each), AUX-1 and AUX-2 (5-24 V, set over I2C) and FAN (12 V, 1 A, switched). The battery lugs (M5) are at the top left, with USB-C and the I2C header below them on the left edge.")
P("<b>Review before ordering.</b> An autorouted power board is a strong first draft. It is not a hand-optimised layout, so a person should check these points in KiCad before paying for boards:")
B(["Hot loops: input ceramics to high-side and low-side FETs of each converter should be as short as possible on F.Cu. Move the 1210 input capacitors closer to the FETs if they ended up across the inductor.",
   "Kelvin sensing: the INA238, LM5069 and LM5177/LM51772 sense lines should leave from the inner ends of the shunt pads, not from the middle of a pour.",
   "Switch nodes (SW1/SW2/LA, 12V*_SW, 5V_SW) should stay compact and away from the feedback and compensation parts.",
   "Thermal: the bottom of the board under the FETs and inductors is solid GND; it can sit on an aluminium plate with a 1 mm thermal pad.",
   "The 3D view in KiCad (View > 3D Viewer) shows connector orientation and clearances."])



H2("8b. Cooling")
P("<b>Where the heat comes from.</b> The board itself does not need heatsink fins: every hot part is a surface-mount package that sheds heat into the copper, and the bottom-cooled FET and QFN packages cannot take a clip-on heatsink. What it needs is air moving across the top. The table is an estimate from typical TI efficiency curves and the planned loads (section 4). Measure the real numbers at bring-up with the INA238s.")
T(["Block", "Output typ / peak", "Loss typical", "Loss peak"], TH["rows"] + [["Whole board", "%.0f / %.0f W out" % (TH["pout_typ"], TH["pout_pk"]), "%.0f W" % TH["tot_typ"], "%.0f W" % TH["tot_pk"]]], [62, 46, 31, 31])
T(["Cooling", "Board average rise, typical", "Board average rise, peak", "Verdict"], [
    ["None (still air, open frame)", "%.0f C" % TH["temp"]["nat_typ"], "%.0f C" % TH["temp"]["nat_pk"], "OK for light loads only; hot spots run 20-30 C above the average"],
    ["One 120 mm fan blowing down", "%.0f C" % TH["temp"]["fan_typ"], "%.0f C" % TH["temp"]["fan_pk"], "Recommended: keeps every part well inside its rating at full load"]], [50, 32, 32, 56])
P("A 10 C air temperature rise at peak load needs only about %.0f CFM, and a 120 mm fan moves 40-70 CFM, so one fan is plenty even when it's partly blocked. Inside a closed robot body, give the warm air a way out: vents on the side opposite the fan, or the robot's own fan pulling air through." % TH["cfm"])
P("<b>Do the MOSFETs need heatsinks? No.</b> Every MOSFET on this board is a surface-mount power package (SuperSO8 / SON 5x6, and one D2PAK) that cools through its <b>bottom</b> metal pad into the 2 oz copper pours, the thermal vias and the inner planes. A heatsink stuck on top touches only the plastic, which barely conducts heat, so it does almost nothing. The copper area and the air flowing over the board do the cooling. Estimated junction temperatures with the board in %.0f C air (worst case inside the robot):" % TH["t_amb"])
T(["MOSFET", "Part (package)", "Loss typical / peak", "Tj typical, no fan", "Tj peak, no fan", "Tj peak, with fan"], TH["fets"], [40, 38, 26, 22, 22, 22])
P("All of them stay far below their 150-175 C rating at typical load, even without the fan. The two input MOSFETs, Q101 and Q102, are the only ones that get warm, and only if the board draws the full 30 A for minutes at a time. The motors don't run through this board, so the realistic draw is 12-15 A, and at that current they stay around 60 C. If you ever run near 30 A for long periods, point a little airflow at the top-left corner (the input area). The INA238 next to the input shunt reads that corner's temperature, and fan_control.py warns at 85 C.")
I("thermal_map.png", "Estimated losses on the board (orange = typical, red = peak) and the 120 mm fan footprint.", 170)
P("<b>Fan bracket (new part).</b> A 120 mm, 12 V fan sits on a bracket over the converter area, blowing down onto the board. The bracket bolts to the four corner mounting holes through M3 x %.0f mm hex standoffs, which clears the tallest part (the 10.5 mm electrolytic capacitors) by about 8 mm. The fan's top is %.0f mm above the board. A finger guard is built into the bracket under the fan. Files are in <b>mechanical/</b>:" % (FAN["standoff"], FAN["fan_top"]))
B(["fan_bracket_120mm.stl: for 3D printing in PETG or ABS, 3 mm thick. It's %.0f x %.0f mm, so print it on a bed of 230 mm or more, or have it laser-cut." % (FAN["bracket_size"][0], FAN["bracket_size"][1]),
   "fan_bracket_120mm_outline.dxf: for laser cutting from 3 mm acrylic or 2 mm aluminium. If you use aluminium, bolt it through nylon standoffs, since the board's corner holes are GND.",
   "fan_bracket_120mm.step and fan_bracket_assembly.step: CAD files. The assembly (bracket, 120 mm fan, 4 standoffs) uses the same coordinates as manriix-power_3D.step, so the two line up when you open them together.",
   "Hardware: 4 x M3 x 20 mm male-female hex standoffs (they thread through H1-H4 into the board's chassis standoffs), 4 x M3 x 6 mm screws, 4 x M4 (or M4.5 self-tapping) fan screws, 1 x 120 x 120 x 25 mm 12 V fan (0.15-0.3 A, 2-wire, ball bearing for a vibrating robot)."])
I("fanx_side.png", "Exploded view: one circuit board, four brass standoffs, the grey fan bracket (a 3 mm plastic or aluminium frame with a built-in finger guard, not a second circuit board) and the fan.", 165)
I("cool_iso.png", "Board with the fan bracket, fan and standoffs (3D model).", 170)
I("cool_side.png", "Side view: the standoffs keep the bracket 20 mm above the board, clear of every part, so every XT30 connector stays reachable.", 170)
P("<b>Powering and controlling the fan.</b> Plug the fan into the <b>FAN</b> XT30 port (J721, bottom edge). That port has its own 1 A eFuse, switched by SW_FAN (I/O expander 0x20, port 0 bit 2) and reporting faults on FLT_FAN (expander 0x22, port 0 bit 2). It is <b>on by default</b> at power-up, so the fan runs even if no software is running. The six INA238 current monitors also measure their own die temperature (+/-1 C), and they sit next to the input path, both Jetson rails, both 12 V rails and the 5 V rail, so they double as six board temperature sensors. tools/fan_control.py runs on the Jetson: it reads all six over USB and turns the fan on at 45 C and off at 38 C. It fails safe (fan on if any sensor stops answering), warns at 85 C, and reports a fan fault.")
P("<b>If the robot body is sealed</b> (no airflow at all), add a second path: mount the board on a 2-3 mm aluminium plate with a 1 mm silicone thermal pad under the converter area (x 44-182 mm). Trim the connector and lug leads underneath to 1.5 mm and cut the pad around them. This roughly doubles the heat the board can shed without a fan.")

H2("8c. Battery input: connector and wiring")
P("<b>On the board:</b> J101 (VBAT+) and J102 (VBAT-) are M5 plated through-holes. The battery cable is crimped to M5 ring lugs and bolted through the board. A bolted lug carries the full 30 A with almost no loss, it can't vibrate loose (spring washer), and it costs nothing extra. Within 7 mm of J101 the copper on both sides is VBAT+ only, so a lug, washer or nut can't bridge to GND even if the solder mask gets scratched. The silkscreen shows the torque (M5 2.5 Nm).")
I("lug_stack.png", "Bolt stack for each battery lug.", 150)
P("<b>Quick disconnect:</b> fit an <b>XT90</b> pair in the battery cable, not on the board. AMASS rates the XT90 at 40-45 A continuous and the XT60 at 30 A continuous. XT60 is right at this board's 30 A fuse limit, so XT90 gives margin. Put the female (shrouded) half on the battery side so the live pins can't be touched. The XT90 is keyed, so it also prevents reverse connection; the board's reverse-polarity FET is only a backup.")
I("harness.png", "Recommended battery harness and fan wiring.", 170)
T(["Item", "Recommended part", "Why"], [
    ["Main fuse", "30 A MIDI or ANL fuse in a holder, within 150 mm of the BMS", "Protects the cable; the board's 32 A hot-swap breaker protects the board"],
    ["Switch", "DC-rated isolator or E-stop, 40 A or more", "Cuts power for service and in an emergency"],
    ["Connector", "XT90 pair (female on the battery side)", "Keyed, quick-disconnect, 40-45 A continuous"],
    ["Cable", "6 mm2 / 10 AWG silicone, red + black, 1 m or less, twisted", "About 5 C rise at 30 A; flexible for a moving robot"],
    ["Lugs", "M5 ring lugs for 6 mm2, crimped (not soldered), heat-shrink sleeve", "Crimped lugs survive vibration"],
    ["Hardware", "M5 x 12 bolt, 2 flat washers, 1 spring washer, nut; 2.0-2.5 N m", "Clamps the lug to the pad without crushing the board"]], [24, 76, 70])
B(["Order: crimp the lugs, fit the heat-shrink, bolt the lugs on, check polarity with a meter, then plug in the XT90 with the main switch off.",
   "Tie the cable to the chassis within 50 mm of the board so its weight and vibration don't load the lugs.",
   "Keep the + and - wires side by side (twisted) all the way from the BMS to the board.",
   "First power-on: use a bench supply at 24 V with a 2 A limit before connecting the battery. Check that BUS_PG reads good and the input INA238 reads about 24 V.",
   "The full cooling and harness shopping list is in mechanical/cooling_and_harness_parts.csv.",
   "In the robot, mount it on all eleven M3 holes (H1-H11) with 15 mm nylon standoffs: the M5 lug nuts stick out 8 mm under the board. Full dimensions: mechanical/chassis_mounting_drawing.pdf."])

H2("8d. Assembly, step by step")
P("How everything goes together in the robot. The pictures come from the 3D models in mechanical/. Open manriix-power_3D.step, fan_bracket_assembly.step and the assembly_*.step files together in FreeCAD or Fusion 360; they share one coordinate system, so they line up. The grey plate stands in for the robot's chassis.")
I("full_iso.png", "Finished assembly: battery cable on the M5 lugs (left), XT30 output cables (Jetsons top, 24 V / AUX bottom), 12V-A / 12V-B / 5V into three blade-fuse boxes (right), and the fan wired to the FAN port.", 170)
T(["Step", "What to do", "Hardware"], [
    ["1", "Fit eleven M3 x 15 mm nylon standoffs to the chassis at H1-H11 and the two edge ribs (drill template: mechanical/chassis_mount_template.dxf).", "11 x M3 x 15 mm nylon hex standoffs, 11 x M3 screws under the chassis"],
    ["2", "Lay the board on the standoffs and screw it down at H5-H11. H1-H4 get screwed in step 5 through the fan standoffs.", "7 x M3 x 6 mm screws + nylon washers (H5-H11)"],
    ["3", "Battery: crimp M5 ring lugs on the 6 mm2 red/black pair, fit heat-shrink, bolt them through J101 (+, red) and J102 (-, black), torque to 2.0-2.5 N m. Fit the XT90 (male on this cable). Check polarity with a meter before you plug in.", "2 x M5 x 12 bolts, washers, spring washers, nuts; XT90 pair"],
    ["4", "Outputs: plug the XT30 cables in. 12V-A, 12V-B and 5V go to their fuse boxes (one per voltage, with a GND bus bar); 19V-1 / 19V-2 go to the Jetsons through a 10 A inline fuse each; 24V-1 / 24V-2 and AUX-1 / AUX-2 go to their devices.", "10 x XT30 male plugs, 1.5 mm2 wire (12 V), 1.0 mm2 (5 V, 24 V, AUX), 3 x blade-fuse boxes"],
    ["5", "Fan: screw four M3 x 20 mm male-female standoffs down through H1-H4 into the 10 mm standoffs underneath (this also clamps the board), screw the bracket on top, then fix the 120 mm fan to the bracket so it blows down.", "4 x M3 x 20 mm male-female standoffs, 4 x M3 x 6 mm screws, 4 fan screws"],
    ["6", "Plug the fan's XT30 lead into FAN (bottom edge, right-most). Connect USB-C to Jetson-1 and run tools/fan_control.py.", "XT30 male on the fan lead, USB-C cable"]], [10, 100, 60])
I("asm1_iso.png", "Step 1 - standoffs on the chassis.", 120)
I("asm2_iso.png", "Step 2 - board on the standoffs.", 120)
I("asm3_iso.png", "Step 3 - battery cable bolted to J101 / J102, XT90 quick-disconnect at the end.", 120)
I("asm4_iso.png", "Step 4 - output cables and the three fuse boxes.", 120)
I("asm5_iso.png", "Step 5 - fan standoffs, bracket and fan (shown lifted).", 120)
I("asm6_iso.png", "Step 6 - fan in place and wired to the FAN port.", 120)
B(["Power-up order: main switch off, plug in the XT90, switch on. The board starts its 3.3 V, then the rails, with the eFuse ports in their power-up state (24 V and FAN on, AUX off).",
   "Leave at least 30 mm of open space at the board's sides so the fan's air can escape.",
   "Keep cables away from the fan bracket opening, and tie them down so vibration can't pull on the XT30 plugs."])

H2("9. Bill of materials")
P(BOMCOUNT + ". Same data as manriix-power_BOM_draft.csv. The JLCPCB version (fab/manriix-power_BOM_JLCPCB.csv) groups the same parts into %d lines with manufacturer part numbers; JLCPCB's BOM tool fills in the LCSC numbers when you upload it, and you confirm each match (check stock of the LM51772, LM5177 and TPS16630 first)." % JLC_LINES)
T(["Refs", "Qty", "Value / part", "Footprint", "Notes"], [[r[0], str(r[1]), r[2], r[3], r[5]] for r in BOM], [47, 12, 42, 40, 29])

H2("10. Design verification (done without a bench)")
P("Everything here was checked in software from the KiCad files and TI datasheets. KiCad's own ERC is not available in this workspace (KiCad 7 command line), so an equivalent rule check was scripted against the exported netlist and the symbol pin types.")
T(["Electrical rule", "Violations"], [[k, str(v)] for k, v in ERC], [130, 40])
T(["Chip", "Footprint", "Source"], [
    ["LM5177 (DCP0038A)", "manriix:TI_DCP0038A_HTSSOP-38-1EP...EP2.9x4.7mm_ThermalVias", "Built from TI land pattern: 38 x 0.3 x 1.5 mm pads, 5.8 mm row span, 2.9 x 4.7 mm thermal pad"],
    ["LM51772 (RHA0040P)", "manriix:Texas_RHA0040P_VQFN-40...EP3.3x3.3mm_ThermalVias", "KiCad RHA0040D outline with the 3.3 mm exposed pad from TI drawing 4226761"],
    ["TPS16630 (PWP0020T)", "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias", "Official KiCad footprint, matches TI PWP0020T (2.96 mm mask window); RGE version had no stock"],
    ["5 V regulator", "TPS54560B on Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm", "Official KiCad footprint (replaces LM76005)"],
    ["All 343 parts", "every symbol pin has a pad on its footprint", "scripted check, 0 errors"]], [36, 70, 64])
T(["Open item", "Check", "Result"], [
    ["Q102 hot-swap SOA", "CSD19536KTT: 100 V, 2.4 mOhm max, D2PAK, RthJC 0.4 C/W; TI lists hot swap as an application. Start-up needs 100 W for ~5 ms: even using the full DC RthJC the junction rises only ~40 C above the case", "PASS with large margin"],
    ["LM5145 compensation (pages 5-6)", "Python model of the type-III loop with the 15x line feed-forward: nominal fc 32 kHz, phase margin 70 deg, gain margin 28 dB; worst case over cap tolerance / ESR 4-20 mOhm / load 0.5-12 A: 47 deg", "PASS"],
    ["TPS54560B compensation (page 7)", "Same VOUT, output caps and compensation as TI's lab-verified example", "PASS"],
    ["LM5164 support parts (page 9)", "CBST must be exactly 2.2 nF 50 V X7R (TI); Type-1 ripple 66 mV >= 55 mV needed; EN 100k / 15k -> 3.3 V starts first", "PASS (values fixed)"],
    ["LM5177 / LM51772 compensation", "Current-mode buck-boost loops need TI's calculator (login) or a bench Bode plot", "OPEN - measure at bring-up"]], [36, 100, 34])

H2("10b. Open items and risks")
T(["#", "Item", "Action"], [
    ["1", "LM5177 / LM51772 compensation", "Bench Bode plot (or TI calculator) at bring-up; values are TI-example based"],
    ["2", "LCSC / JLCPCB stock", "Confirm the matched LCSC parts and stock at upload; pre-order scarce TI parts"],
    ["3", "BMS charge-FET opening during regen", "Input TVS kept; consider more bus bulk capacitance"],
    ["4", "5 V catch diode heat (~2 W at 3.5 A)", "Copper pour in layout; or swap to a synchronous part later"]], [8, 75, 87])

H2("11. Next steps")
B(["Route the %d remaining connections in KiCad (section 8 lists them by net), re-run DRC, then File > Fabrication Outputs to regenerate the Gerbers." % sum(n for _, n in PCBS["open"]),
   "Review the autorouted layout in KiCad against the checklist in section 8 (hot loops, Kelvin sense lines, switch nodes). Fix anything by hand, then re-run DRC.",
   "Order from JLCPCB: upload fab/manriix-power_gerbers_JLCPCB.zip (6 layers, 1.6 mm, 2 oz outer / 1 oz inner, ENIG, and set Via Covering to \"Epoxy Filled & Capped\": some vias sit in pads and must be filled; JLCPCB includes this for 6+ layer boards), then the BOM and CPL files for assembly. Confirm each LCSC match and the part rotations in the preview.",
   "Buy the off-board parts locally: M5 ring lugs, 30 A inline fuse, battery and output cable, USB-C cable.",
   "Bring-up: power each rail from a current-limited bench supply before connecting any load; Bode-check the LM5177 and LM51772 loops.",
   "Then the separate signal-distribution PCB."])

H2("12. Version control")
P("The project lives at github.com/naseef139/Power-Distribution-PCB. Run <b>git pull</b> in ~/Documents/Manriix-AMR-docs/Power-PCB to get the latest commit. The scripts that generate the schematic, layout, BOM and this guide are in the tools/ folder.")

H2("Summary")
_nopen = sum(n for _, n in PCBS["open"])
P("The old board copied four SZBK07 bench modules, including their disabled current sensing, so it was replaced rather than patched. The new board takes the 30 A logic trunk through a TVS, reverse-polarity protection and a 32 A hot-swap breaker. From there it feeds two 19 V buck-boost rails for the Jetsons, two 12 V rails, a 5.1 V rail, two programmable AUX outputs and battery-bus outputs, all on XT30 sockets with per-rail telemetry the Jetson reads over USB. The 12 V and 5 V rails come out as common ports that feed external fuse boxes; the 24 V, AUX and fan ports keep electronic fuses. The schematic is complete and rule-checked. The 196 x 156 mm, 6-layer board is placed and routed with 0 clearance errors; open connections: %d. The JLCPCB Gerber, BOM and pick-and-place files are in fab/. Before ordering, %sreview the layout in KiCad against section 8. Then order from JLCPCB, do the bring-up, and check the two buck-boost loops on the bench." % (_nopen, "finish those connections and " if _nopen else ""))

# --------------------------------------------------------------- markdown
def md():
    out = []
    import re
    strip = lambda s: re.sub(r"</?b>", "**", s)
    for c in C:
        if c[0] == "h1": out.append("# " + c[1] + "\n")
        elif c[0] == "h2": out.append("## " + c[1] + "\n")
        elif c[0] == "p": out.append(strip(c[1]) + "\n")
        elif c[0] == "ul": out.append("\n".join("- " + strip(x) for x in c[1]) + "\n")
        elif c[0] == "table":
            out.append("| " + " | ".join(c[1]) + " |\n|" + "---|" * len(c[1]))
            out += ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in c[2]]
            out.append("")
        elif c[0] == "img": out.append("![%s](img/%s)\n\n*%s*\n" % (c[2], c[1], c[2]))
    out.append("""## Git commands (run in a terminal once GitHub is set up)
```bash
cd ~/Documents/Manriix-AMR-docs/Power-PCB
git init -b main
git add .
git commit -m "Power PCB rev A draft: input protection and Jetson 19 V rails"
git remote add origin https://github.com/<your-account>/<repo>.git
git push -u origin main
```
""")
    open(DOCS + "DESIGN_LOG.md", "w").write("\n".join(out))

md()

# --------------------------------------------------------------- pdf
pdfmetrics.registerFont(TTFont("DV", "/tmp/fonts/Barlow-Regular.ttf")); pdfmetrics.registerFont(TTFont("HD", "/tmp/fonts/T-neucha.ttf")); pdfmetrics.registerFont(TTFont("MONO", "/tmp/fonts/IBMPlexMono-Regular.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/tmp/fonts/Barlow-SemiBold.ttf"))
from reportlab.lib.fonts import addMapping
addMapping("DV", 0, 0, "DV"); addMapping("DV", 1, 0, "DVB")
ss = getSampleStyleSheet()
S = dict(
    h1=ParagraphStyle("h1", fontName="HD", fontSize=26, leading=30, spaceAfter=10, textColor=colors.HexColor("#14213d")),
    h2=ParagraphStyle("h2", keepWithNext=1, fontName="HD", fontSize=19, leading=22, spaceBefore=2, spaceAfter=7, textColor=colors.HexColor("#14213d")),
    p=ParagraphStyle("p", fontName="DV", fontSize=10.5, leading=14.5, spaceAfter=6, textColor=colors.HexColor("#2b3448")),
    cell=ParagraphStyle("c", fontName="DV", fontSize=8.8, leading=11, textColor=colors.HexColor("#2b3448")),
    cellb=ParagraphStyle("cb", fontName="DVB", fontSize=8.5, leading=10.5, textColor=colors.white),
    cap=ParagraphStyle("cap", fontName="DV", fontSize=8.5, leading=11, textColor=colors.HexColor("#55607a"), spaceAfter=10),
    eyebrow=ParagraphStyle("eb", fontName="DVB", fontSize=8, leading=10, textColor=colors.HexColor("#0f766e"), spaceBefore=14, keepWithNext=1),
)
story = []
for c in C:
    if c[0] == "p" and c[1].startswith("<b>"):
        story.append(Paragraph(c[1], ParagraphStyle("pk", parent=S["p"], keepWithNext=1)))
    elif c[0] == "h2":
        num = c[1].split(".")[0] if c[1][0].isdigit() else ""
        story.append(Paragraph(("SECTION " + num if num else "WRAP-UP").upper().replace(" ", "&nbsp;&nbsp;"), S["eyebrow"]))
        story.append(Paragraph(c[1].split(". ", 1)[-1] if num else c[1], S["h2"]))
    elif c[0] in ("h1", "p"):
        story.append(Paragraph(c[1], S[c[0]]))
    elif c[0] == "ul":
        for x in c[1]:
            story.append(Paragraph(x, S["p"], bulletText="•"))
    elif c[0] == "table":
        head, rows, widths = c[1], c[2], c[3]
        data = [[Paragraph(h, S["cellb"]) for h in head]] + [[Paragraph(str(x), S["cell"]) for x in r] for r in rows]
        t = Table(data, colWidths=[w * mm for w in widths] if widths else None, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14213d")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#edf3f2")]),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#c7d2d0")), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#14213d")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [t, Spacer(1, 8)]
    elif c[0] == "img":
        path = IMG + c[1]
        w, h = PILImage.open(path).size
        W = c[3] * mm
        fr = Table([[Image(path, width=W - 4, height=(W - 4) * h / w)]])
        fr.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, colors.HexColor("#14213d")), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                                ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        story.append(KeepTogether([fr, Spacer(1, 3), Paragraph(c[2], S["cap"])]))


def footer(canv, doc):
    canv.saveState(); canv.setFillColor(colors.HexColor("#f7f8f5")); canv.rect(0, 0, A4[0], A4[1], stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#0f766e")); canv.rect(0, A4[1] - 5 * mm, A4[0], 5 * mm, stroke=0, fill=1)
    canv.setFont("MONO", 7.5); canv.setFillColor(colors.HexColor("#55607a"))
    canv.drawString(18 * mm, 10 * mm, "Manriix AMR power PCB - design guide, rev A draft")
    canv.drawRightString(A4[0] - 18 * mm, 10 * mm, "Page %d" % doc.page); canv.restoreState()


doc = BaseDocTemplate("/tmp/doc/guide_body.pdf", pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                      topMargin=16 * mm, bottomMargin=18 * mm, title="Manriix AMR power PCB design guide", author="Manriix AMR")
doc.addPageTemplates([PageTemplate(frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=footer)])
doc.build(story)

w = PdfWriter()
for pg in PdfReader("/tmp/doc/guide_body.pdf").pages:
    w.add_page(pg)
for pg in PdfReader(OUT + "manriix-power_schematic.pdf").pages:
    w.add_page(pg)
w.add_metadata({"/Title": "Manriix AMR power PCB design guide"})
w.write(DOCS + "Power-PCB_Design_Guide.pdf")
print("pages", len(w.pages))
