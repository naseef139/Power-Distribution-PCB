# Manriix AMR Power PCB – design review error register

This is the working list of every problem found on the board, kept until the board is ready to order. Each item gets an ID, a severity, the evidence for it, the fix (without redesigning the board) and a status. Change the status when an item is fixed, then re-run the check listed under **Verify** for it.

| | |
|---|---|
| Board | `manriix-power.kicad_pcb`, branch `v4-power-rework` (commit 6d3cbe9), 196 x 156 mm, 6 layers |
| Review date | 2026-12-04, review 1 of the v4 layout |
| Method | Project skill `/kicad` (`.claude/skills/kicad/SKILL.md`), workflow and contract. See "Verification basis" below for what could and could not be run. |
| Verdict | **NOT READY FOR FABRICATION.** 14 connections are still unrouted (E-01), several decoupling and bootstrap capacitors are too far from their ICs (E-02 to E-05), and the fab files are out of date (E-08). |

Severity: **Blocker** = the board won't work or can't be ordered. **Major** = it will probably work but is out of spec or risky; fix before ordering. **Minor** = worth fixing if it's cheap. **Info** = checked and acceptable.

---

## 1. Error register

| ID | Sev. | Area | Problem | Evidence | Fix (no redesign) | Status |
|---|---|---|---|---|---|---|
| E-01 | Blocker | Routing | 14 connections are still unrouted (list in section 2). | KiCad DRC: `unconnected_items` = 14, 0 clearance or short errors | Route by hand in KiCad with the interactive router (X), then press B and run DRC | Open |
| E-02 | Major | Placement | The decoupling capacitors for the USB-I2C bridge and the three I/O expanders sit in a cluster near (35-42, 94-98) mm, far from their chips: **C805 / C806 → U803 (MCP2221A) VDD pin 1: 24 / 21 mm**, **C807 → U804 pin 24: 33 mm**, **C808 → U805: 27 mm**, **C809 → U806: 24 mm**. They should be about 2 mm away. | Pad-to-pin distance from the board (section 3) | Move each 0603 next to its chip's VDD/GND pins and reroute the two short tracks | Open |
| E-03 | Major | Gate drive | The high-side bootstrap capacitors are too far from their controllers' HB/SW pins: **C907, C957 (LM51772 HB1): 17.8 mm**, **C205, C305 (LM5177 HB1): 13.8 mm**, **C206, C306 (HB2): 11.4 mm**. A long bootstrap loop adds inductance in the gate-drive path and can cause ringing and HB-SW overshoot. Target: under 3 mm. | Pad-to-pin distance (section 3) | Move each bootstrap capacitor next to the HB/SW pin pair and route HB and SW as a short pair | Open |
| E-04 | Major | Gate drive | The LM5177 VCC capacitor (C204 / C304, 47 µF) is 8.5 mm from VCC pin 31. VCC supplies the gate drivers, so the capacitor belongs right at pins 31/30 (PGND). On U201, pin 31 is also one of the open connections. | Pad-to-pin distance; E-01 list | Move C204 / C304 next to pins 30/31 | Open |
| E-05 | Minor | Gate drive | LM51772 VCC1 capacitor C905 is 9.5 mm from pin 1 on U901 (on U951, C955 is 4.6 mm). | Pad-to-pin distance | Move C905 closer, as on U951 | Open |
| E-06 | Major (check) | Decoupling | Controller VIN / VBUS pins have no local ceramic: the nearest VBUS capacitor is **26.5 mm** from U201/U301 pin 3, **19 mm** from U401/U501 pin 20, **20-22 mm** from U951 pins 36/40, **19 mm** from INA238 U810 pin 8 and **16 mm** from LM5069 U102 pin 9. | Pad-to-pin distance | Check each datasheet's VIN-pin bypass requirement. If a 0.1 µF is required, this is a schematic addition: ask before changing. | Open, needs decision |
| E-07 | Minor | Gate drive | Gate traces are up to **36 mm** long (A1/A2_LO1); the median is 23 mm. Target is 25 mm or less. | Track length per net | Shorten when re-routing around E-01 / E-03. Optional. | Open |
| E-08 | Blocker | Fab | Gerber, drill, BOM and CPL files in `fab/` and on the JLCPCB draft come from the old v3 board. | Generated before the v4 rework | Regenerate after E-01 to E-05 are closed, then re-upload to JLCPCB | Open |
| E-09 | Major | Verification | There is no `datasheets/` folder, so pin-to-pin checks compare against the project's own symbols and can't prove the parts are right (skill DS-001). | — | Put the TI/Infineon/Microchip PDFs in `datasheets/` (list in section 5) and redo the pin-table check | Open |
| E-10 | Minor | Silkscreen | 119 silkscreen overlap or edge warnings (61 overlap, 38 over copper, 20 past the edge). | DRC | Cosmetic; JLCPCB clips them. Tidy the reference designators if time allows. | Open |
| E-11 | Info | DRC | 4 hole-clearance warnings inside the USB-C footprint J801. | DRC | Library footprint; allowed by `manriix-power.kicad_dru`. No action. | Accepted |
| E-12 | Info | DRC | 4 isolated-copper slivers. | DRC | Removed automatically at the final zone fill; check after E-01 | Open |
| E-13 | Info | Fab | 323 vias in pads (C 248, Q 62, U 7, R 4, D 1, J 1) for the hot-loop and plane connections. | Via-in-pad scan | Order with **Via Covering: Epoxy Filled & Capped** (free on 6 layers at JLCPCB) | Note for order |
| E-14 | Info | Thermal | LM5145 (U401/U501) exposed pad has 4 thermal vias; LM5177 15, LM51772 10, TPS16630 9-10, TPS54560 6. | Exposed-pad via count | Compare with the TI land-pattern recommendation once the datasheets are present (E-09) | Open |

## 2. Unrouted connections (E-01)

| # | Net | From | To | Note |
|---|---|---|---|---|
| 1 | 12VS_SW | Small piece of SW copper near C506 / U501 | Main SW copper | Join the island; U501 pin 19 must reach SW |
| 2 | A1_ILC | U901 pin 16 | C904 pin 1 | Fine pitch; move C904 next to the pin |
| 3 | A2_ILC | U951 pin 16 | C954 pin 1 | Same as #2 |
| 4 | A2_SW1 | U951 pin 23 (driver return) | A2_SW1 copper | Route alongside A2_HO1 |
| 5 | INA_ALERT | U814 pin 3 | U813 pin 3 | Open-drain bus, 0.2 mm track is fine |
| 6 | I2C_SDA | U814 pin 4 | I2C_SDA track on In2 | |
| 7 | PG_12VS | U501 pin 10 | PG_12VS track on In3 | |
| 8 | VBUS | U951 pin 36 | VBUS copper / plane | Needs a via to In4 |
| 9-12 | GND | U811 pin 7, U815 pin 7, two small GND islands | GND plane | Needs a via to In1 |
| 13-14 | VOUT_12VS | Two pieces of output copper | Each other | Join with a wide track or zone |

## 3. Measured data (review 1)

**Schematic to PCB parity: pass.** 341 parts in both, 0 pad-net mismatches, ERC clean (0 errors; only intentional no-connects).

**Current paths: pass.** DC resistance solved on the actual copper, at the design current:

| Path | R (mΩ) | Drop (mV) | Loss (W) |
|---|---|---|---|
| Battery lug → Q101 (30 A) | 0.11 | 3.5 | 0.10 |
| Q101 → shunts (30 A) | 0.08 | 2.3 | 0.07 |
| Shunts → Q102 (30 A) | 0.15 | 4.6 | 0.14 |
| VBUS → each converter / eFuse | 0.57-2.2 | ≤ 8.4 | ≤ 0.07 |
| Converter power paths (8-12 A) | 0.25-1.1 | ≤ 8.7 | ≤ 0.07 |
| AUX shunt → eFuse (5 A) | 2.4-3.2 | ≤ 16 | ≤ 0.08 |
| eFuse outputs (1-6 A) | 2.9-3.0 | ≤ 17.8 | ≤ 0.11 |

Total copper loss at full load is about 2.5 W.

**Hot loops: pass.** About 12.5 mm on all 10 half-bridges (pad-centre sum). Input ceramics sit directly across the high-side drain and low-side source, with vias in the capacitor pads to the planes.

**Kelvin sensing: pass.** All 24 sense nets go only from a shunt's sense tap (pads 2/3 of `R_2512_Kelvin`) to IC sense pins or the AUX 10 Ω filter resistors. None touches a power pad.

**Decoupling and bootstrap distances (capacitor pad to IC pin):**

| IC pin | Capacitor | mm | | IC pin | Capacitor | mm |
|---|---|---|---|---|---|---|
| U803 1 (VDD) | C805 / C806 | 23.9 / 20.5 | | U201/U301 35 (HB1) | C205 / C305 | 13.8 |
| U804 24 (VCC) | C807 | 32.6 | | U201/U301 26 (HB2) | C206 / C306 | 11.4 |
| U805 24 | C808 | 26.5 | | U901/U951 25 (HB1) | C907 / C957 | 17.8 |
| U806 24 | C809 | 24.2 | | U901/U951 31 (HB2) | C908 / C958 | 6.5 |
| U201/U301 31 (VCC) | C204 / C304 | 8.5 | | U401/U501 17 (BST) | C406 / C506 | 3.7 |
| U901 1 (VCC1) | C905 | 9.5 | | U601 1 (BOOT) | C603 | 6.9 |
| INA238 6 (VS) | C811-C816 | 2.9-5.1 | | U601 2 (VIN) | C604 | 4.0 |

**Tracks and vias:** 0.15-2.0 mm tracks; vias 0.6/0.3 mm (2433) and 0.5/0.25 mm (48), both within JLCPCB 6-layer limits. The narrow tracks found on power nets (0.15-0.45 mm) are sense or control connections to IC pins (VBAT_IN to the LM74700, SW to the controller SW pins), not current paths. The current-path solve above confirms this, so they are not errors.

## 4. Likely false positives (triaged)

* DRC hole clearance inside J801 USB-C: this is the library footprint (see E-11).
* "Power net track under 0.5 mm": these are pin taps, not current paths (section 3).
* Courtyard overlaps: none on this layout (the earlier ones from the capacitor stacks were fixed by spacing them 3.3 mm apart).

## 5. Verification basis and what was not done

| Check in the skill's contract | Done? | Notes |
|---|---|---|
| `datasheets/` present | **No** | E-09. Needed: LM5177, LM51772, LM5145, TPS54560B, LM5069, LM74700-Q1, TPS16630, INA238, LM5164, TCA9535, MCP2221A, USBLC6-2, BSC028N06LS3, CSD18540Q5B, CSD19536KTT. |
| `analyze_schematic.py`, `analyze_pcb.py --full`, `cross_analysis.py`, `analyze_thermal.py`, `analyze_gerbers.py` | **Not run** | Only `SKILL.md` was supplied; the skill's `scripts/` folder (kicad-happy analyzers) is not in the project. The same checks were done with the project's own pcbnew scripts: `review_checks.py`, `irbatch.py`, the hot-loop script and the DRC/ERC scripts. |
| KiCad DRC / ERC | Done | pcbnew `WriteDRCReport` (KiCad 7 python) and project ERC (`erc.py`, `check.py`) |
| Schematic ↔ PCB parity | Done | 341/341 parts, 0 mismatches |
| Raw-file spot check of IC pinouts | Consistency only | Pins match the project symbols. Checking against the datasheet pin tables needs E-09. LM5177 pin functions (CSA/CSB/SW1/ISNS) were checked against TI's online pin table. |
| Thermal | Estimate only | Copper loss about 2.5 W; FET estimates in `thermal.py` / docs section 8b |
| EMC, SPICE | Not performed | Those skills are not installed |
| Lifecycle audit | Not performed | Inactive by default (needs network/API keys) |
| Gerbers | Not run | `fab/` is out of date (E-08) |
| Previous review delta | Done | Against the v3 four-test review: input path 13 mΩ / 47 mΩ → 0.11 / 0.15 mΩ, hot loops 30-75 mm → 12.5 mm, Kelvin errors up to 430 mV → separate sense nets, AUX 5 A through an 0603 0 Ω → removed |

## 6. Change log

| Date | Change |
|---|---|
| 2026-12-04 | Review 1 of the v4 layout: register created, E-01 to E-14 logged |
