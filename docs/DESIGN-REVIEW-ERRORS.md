# Manriix AMR Power PCB – design review error register

This is the working list of every problem found on the board, kept until the board is ready to order. Each item has an ID, a severity, the evidence for it, the fix (without redesigning the board) and a status. When an item is fixed, change its status and re-run the check listed for it.

| | |
|---|---|
| Board | `manriix-power.kicad_pcb`, branch `v4-power-rework`, 196 x 156 mm, 6 layers |
| Review date | Review 1: 2026-12-04. Fix pass 1: 2026-12-04 |
| Method | Project skill `/kicad` (`.claude/skills/kicad/SKILL.md`), workflow and contract. "Verification basis" below lists what could and could not be run. |
| Verdict | E-15 (XT30 polarity) fixed. Routing complete, DRC 0 unconnected / 0 clearance. **Remaining pre-fab checks:** KiCad 10 DRC/ERC (2), datasheet pinouts (3), Gerber review (4), BOM/CPL (5), open decisions (6), mechanical fit (7). |

Severity: **Critical** = could damage connected equipment. **Blocker** = the board won't work or can't be ordered. **Major** = it will probably work but is out of spec or risky; fix before ordering. **Minor** = worth fixing if it's cheap. **Info** = checked and acceptable.

---

## 1. Error register

| ID | Sev. | Area | Problem | Evidence | Fix (no redesign) | Status |
|---|---|---|---|---|---|---|
| E-15 | **Critical** | Connectors | The 10 XT30PW-F outputs had **reversed polarity**. The KiCad footprint and LCSC's symbol both make pin 1 = −, pin 2 = +, and the general XT30 rule agrees (the square-corner contact is +). Our schematic had + on pin 1. A standard XT30 cable would have put −V into the loads. | Footprint marks vs pad nets (section 2b); hardwarebook/flymod XT30 polarity notes | **Fixed 2026-12-04.** Schematic (`design.py`) now pin 1 = GND, pin 2 = output for all 10. On the board each connector was shifted 5 mm along its pin row, so pin 2 (+) sits exactly on the old power copper and pin 1 (−) lands on ground. Parts moved to make room: U813/U814 (INA238) + C814/C815 (2-6 mm), D201/D301 (TVS, about 3 mm), C211/C311 (1.85 mm). Their nets were re-routed, the Kelvin sense pairs on In2/In3. All XT30 pins now connect **solidly** (no thermal spokes) to their zones. 5 ambiguous board +/− labels removed; the footprint's own marks now agree with the nets. Parity 341/341, 0 mismatches; DRC 0 unconnected / 0 clearance. | **Fixed** (confirm on the first board, see note) |
| E-01 | Blocker | Routing | 14 connections were unrouted. | KiCad DRC: `unconnected_items` = **0**, 0 clearance or short errors | Pass 1 closed 9. Pass 2 closed the last 5 by moving the tracks that boxed the pins in (section 2). The board outline did not need to grow. | **Fixed** |
| E-02 | Major | Placement | USB-I2C bridge and I/O-expander decoupling capacitors were 20-33 mm from their chips. | Pad-to-pin distance | Moved next to each chip's VDD pin: C805 2.1 mm, C806 2.9, C807 1.9, C808 2.6, C809 1.5 mm. An I2C_SCL track was re-routed around C808. | **Fixed** |
| E-03 | Major | Gate drive | Bootstrap capacitors were far from the HB/SW pins (11-18 mm). | Pad-to-pin distance | LM5177: C205 3.6 mm, C305 3.3, C206 4.5, C306 5.1 mm (was 11-14). **LM51772 (2026-12-05):** C907 / C957 changed to 0402 (100 nF 50 V; the cap only sees VCC) and moved to the HB1/SW1 pins: C907 1.4 mm, C957 2.9 mm (was 17.8 mm). The old In2/In3 detours are gone. | **Fixed** |
| E-04 | Major | Gate drive | The LM5177 VCC capacitor C204 / C304 was 8.5 mm from VCC pin 31. | Pad-to-pin distance | Moved: C204 5.1 mm, C304 4.8 mm. Closer than this needs the pin-31 area re-routed. | Improved; acceptable |
| E-05 | Minor | Gate drive | LM51772 VCC1 capacitor C905 was 9.5 mm from U901 pin 1. | Pad-to-pin distance | Moved to 4.5 mm, matching C955 on U951 (4.6 mm) | **Fixed** |
| E-06 | Major | Decoupling | Controller VIN pins had no local ceramic (16-27 mm to the nearest VBUS capacitor). | Pad-to-pin distance | **Fixed 2026-12-05.** Added a 100 nF 100 V X7R at each controller VIN pin, each with its own VBUS and GND vias to the planes: C220 (U201) 4.6 mm, C320 (U301) 3.9 mm, C420 (U401) 5.9 mm, C520 (U501) 5.4 mm, C920 (U901) 8.0 mm, C970 (U951) 4.5 mm. C520 is 0402 (GRM155R72A104 class, 100 V) because no 0603 fits at U501. They stay out of switch-node pours. U102 (LM5069) and U810 (INA238) pins on VBUS are sense inputs, not supplies, so they need none. | **Fixed** |
| E-07 | Minor | Gate drive | Gate traces are up to 36 mm long (A1/A2_LO1); the median is 23 mm. | Track length per net | Optional | Open |
| E-08 | Blocker | Fab | Fab files were from an older board. | — | **Regenerated 2026-12-04** from the fixed board: Gerbers (13 layers + drill + maps), BOM (115 lines), CPL (339 placements). Regenerated again 2026-12-12 from the final board (after E-15 … E-27): 118 BOM lines, 345 placements. | **Fixed** |
| E-09 | Major | Verification | Pin-by-pin check of every IC against the manufacturer pin tables (TI online datasheets, Microchip/ST standard pinouts). | Section 5 table | **Done 2026-12-04.** All ICs match: LM5177, LM51772, LM5145, TPS54560B, LM5069, LM74700-Q1, TPS16630, INA238 ×6, LM5164, TCA9535 ×3, MCP2221A, USBLC6-2. MOSFET orientation correct (Q101 source on battery side; half-bridges; hot-swap drain tab on the sense side). I²C addresses unique: INA238 0x40-0x45, TCA9535 0x20-0x22, LM51772 0x6A/0x6B. One defect found and fixed: E-20. | **Fixed** |
| E-20 | Major | Schematic | LM51772 (U901/U951) pin 10 CDC was left floating. TI: CDC is the cable-drop-compensation / current-monitor output, a resistor to AGND sets the CDC gain, and "if the current monitor is disabled connect CDC to ground". Floating, the gain is undefined and could shift the output voltage. | TI SNVSC22D Table 4-1 | Pin 10 tied to GND in schematic and board (0.4 mm via to the In1 plane) on both. Current monitoring still available via the INA238s. | **Fixed** |
| E-10 | Minor | Silkscreen | 118 silkscreen overlap or edge warnings. | DRC | 78 reference designators moved clear of pads and silk, 1 hidden; 33 connector outline segments past the board edge deleted; 6 board labels nudged. All "+"/"−" board labels checked: each is nearest the correct pad. **DRC silk warnings: 0.** | **Fixed** |
| E-11 | Info | DRC | 4 hole-clearance warnings inside the USB-C footprint J801. | DRC | Library footprint; allowed by `manriix-power.kicad_dru`. | Accepted |
| E-12 | Info | DRC | Isolated copper slivers. | DRC | Removed a dead A1_SW2 zone fragment near U901 that touched nothing. **DRC isolated copper: 0.** | **Fixed** |
| E-21 | Info | Fab | Gerber review (independent parser, gerbonara): outline 196 × 156 mm closed; 6 copper layers in order; min track 0.15 mm; 2,752 PTH + 2 NPTH; no bottom parts (B.Paste empty). Bottom silk said "4L 2oz" → corrected to "6L 2oz outer". | Renders + layer stats | **JLCPCB order settings:** 6 layers · 1.6 mm · 196 × 156 mm · **outer 2 oz, inner 1 oz** (the current-path figures assume 1 oz inner; JLCPCB's 6-layer default is 0.5 oz) · ENIG · **Via covering: Epoxy Filled & Capped** · min via hole 0.2 mm (209 holes after E-22) · board-edge XT30 overhang is fine (connectors are flush with the edge). | Fixed / note for order |
| E-22 | **Major** | Sourcing | **TPS16630RGER (VQFN-24) eFuse, 5 per board, had no stock anywhere** (LCSC 0, TI out of stock). The same die in HTSSOP-20, **TPS16630PWPR, is stocked (LCSC C1849461)**. TPS26633RGER is not a drop-in (different pins 3-5, 7, 15). | LCSC / TI stock pages; TI pin tables for RGE and PWP | **Fixed 2026-12-04.** All 5 eFuses changed to TPS16630PWPR on KiCad's PWP0020T land (3.4 × 6.5 mm pad, 2.96 mm mask window, 15 thermal vias). Schematic symbol re-pinned to the PWP pinout; all resistor and capacitor values are unchanged. Each eFuse now has the same local layout: UV/OV divider stacked to the left, dVdT and ILIM parts below, IN from the left pour with 2 VBUS vias, OUT to the right pour, and an enable line under the IC on In2. The fault, enable and EN_5V lines were re-routed and straightened. DRC 0 unconnected / 0 clearance; parity 1,161 pins, 0 mismatches. | **Fixed** |
| E-23 | Major | BOM | The JLC BOM had no LCSC numbers (115 lines). | LCSC / JLCPCB part pages | 26 lines now carry LCSC numbers (every IC, MOSFET, diode, connector, inductor that LCSC stocks, and the bulk caps). **Stock to watch:** CSD19536KTT (one listing shows 0), MCP2221A-I/SL (0 at LCSC at times), SM04B-GHS-TB (0 or 915 depending on warehouse), EEE-FK1J101P (0: use any 100 µF 63 V 10 × 10.5 mm FK/FT). **Not at LCSC:** XAL1010-682MED, SRN6045TA-220M (consign or JLC global sourcing); XAL6060 is discontinued, replaced by XGL6060-682MEC. Generic resistors, MLCCs, polymer caps and 2512 shunts are left for JLC's BOM tool to match from the Comment and footprint. | Done; check stock at order |
| E-24 | Major | Mechanical | Only 5 M3 holes for a 196 × 156 mm board carrying 10 XT30s, two M5 battery lugs and 15 tall parts; some points were 90 mm from the nearest support. The M5 lug nuts stick out about 8 mm under the board, but the planned standoffs were only 10 mm. | Support-distance map; lug stack | **Fixed 2026-12-05.** Added H6-H11 (GND-plated like H1-H5; 20 edge-stitching vias removed under them, each hole's own 8-via ring replaces them). Max distance to a support 90 → 70 mm; two plastic edge ribs carry the XT30 rows. Standoffs now **M3 × 15 mm nylon**, board floats, chassis bonded to battery − only at the battery. No metal within R11 under J101/J102. Drawing, DXF drill template and 3D keep-out STEP in `mechanical/`. | **Fixed** |
| E-25 | Minor | KiCad 10 check | KiCad 10 DRC/ERC (stricter than 7): 40 overlapping + 4 touching same-net, same-priority zones; 24 Kelvin sense tracks 0.075 mm from the current pads; mounting holes not board-only; NC pads without 'unconnected' nets; 0.6 mm reference text; D501 label on J792 '+'; VSSOP-10 footprint no longer in KiCad 10 `Package_SO`. | KiCad 10 DRC (drc_k10 → k10d) and ERC | **Fixed 2026-12-05.** Zones merged (zonemerge.py, zonepair.py); sense tracks moved 0.15 mm off the current pads (kelvinfix.py, min 0.20 mm); H1-H11 board-only, datasheet fields, NC nets (k10hk.py); refs 0.8 mm, D501 label moved, VSSOP-10 copied into `manriix.pretty` and U102/U810-U815 pointed there (k10fix2.py). KiCad 10 final: **0 DRC violations, 0 unconnected, 0 ERC errors.** Left as is: 16 net_conflict on stacked NC pads, ERC off-grid and lib-symbol-mismatch warnings (cosmetic). | **Fixed** |
| E-26 | Major | Function check | (a) LM5069 TIMER 100 nF gives a 3.1-8.2 ms fault time, but start-up into the ~1.1 mF VBUS capacitance takes 3-8.5 ms (simulated, PLIM 75-100 W): first power-up on a full pack can time out and only start on the auto-retry. (b) LM5145 VCC regulator current limit is 40 mA min; two BSC028N06LS3 (Qg 132 nC @10 V, ~100 nC @7.5 V) at 300 kHz need ~60 mA, so gate drive sags. BSC028N06LS3 is also Last Time Buy. | LM5069 / LM5145 datasheets, start-up simulation (tools/calc) | **Fixed 2026-12-12.** C104 -> 470 nF (fault time 14.7 ms min, >= 1.5 x start). All 20 BSC028N06LS3 -> CSD18540Q5B (same TDSON-8 land as Q101; Qg 41 nC @10 V, 2.6 mOhm @4.5 V; LCSC C86513). LM5145 RDS(on) current limit rescaled for ~2.0 mOhm: R409 154 -> 102 R, R509 182 -> 121 R (same limits as before). Value changes only, no routing change. | **Fixed** |
| E-27 | Minor | Loop simulation | LM5177 first-pass compensation (4.7k / 47 nF / 1 nF) is stable but slow: ~3.2 kHz crossover, ~1.0 V dip on the 19 V rail for a 2 -> 7 A Jetson load step. | Small-signal model, tools/calc/bode5177.py (gm 600 uS, ACS x RCS 30 mOhm) | **Fixed 2026-12-12.** R206/R306 10k, C202/C302 18 nF, C203/C303 150 pF: ~7 kHz crossover, PM > 80 deg, GM >= 10 dB for 17-29.2 V, 1-8 A and capacitor tolerances; dip ~0.47 V. Verify by load step at bring-up. LM5145 loops simulated OK (36 kHz, 73 deg). | **Fixed** |
| E-13 | Info | Fab | Vias in pads for the hot-loop and plane connections (now 326, including 3 new 0.4/0.2 mm ones). | Via-in-pad scan | Order with **Via Covering: Epoxy Filled & Capped** (free on 6 layers at JLCPCB) | Note for order |
| E-14 | Info | Thermal | Exposed-pad thermal vias: LM5145 4, LM5177 15, LM51772 10, TPS16630 15 (HTSSOP footprint, E-22), TPS54560 6. | Exposed-pad via count | Compare with TI's land pattern once the datasheets are present (E-09) | Open |
| E-16 | Minor | Protection | Output TVS D501 (12V-B) and D401 (12V-A) sat about 40 mm from their connectors J792 / J791. | Placement | **Fixed 2026-12-05.** Both moved beside their connectors: D501 7.5 mm from J792 pin 2, D401 7.1 mm from J791 pin 2, each fed by a 1 mm track straight from the connector pin, cathode on the GND pour with a via. | **Fixed** |
| E-17 | Info | Fab | 10 vias of 0.4 mm / 0.2 mm drill at fine-pitch pins (U811/U815 pin 7, U814 pin 4, U901/U951 pin 16, U201/U301 pins 26-29 area) and 2 of 0.8 / 0.4 mm (VOUT_12VS link). Two (U901 / U951 pin 16) are vias in QFN pads. | Via scan | Within the board rule (min via 0.4 mm) and JLCPCB 6-layer limits. Order with Epoxy Filled & Capped (E-13) so the in-pad vias don't wick solder. | Accepted |
| E-18 | Minor | Gate drive | Routing pass 2 lengths: J2_HO2 is 31.1 mm (was 28.0); A1/A2_VCC2 are 25-27 mm (were 18-19 mm) because they were moved aside to free U901/U951 pins. J1/J2_HB2 bootstrap traces got shorter (7.4 / 5.9 mm, were 13.6 / 14.8). | Track length per net | Acceptable. If gate ringing shows up on the bench, shorten VCC2 first. | Open (watch) |
| E-19 | Minor | Routing quality | Autorouter output left jagged tracks: 1,139 stair-step segments under 0.25 mm, 83 segments at odd angles, 117 bends sharper than 45°. | `tools/trackaudit.py` | Track clean-up pass (2026-12-04): every track run between pads, vias and junctions rebuilt as the fewest 0/45/90° segments that clear all other copper. Each new path had to touch exactly the same pads, vias and zone islands as the old one. Pad entries now come in straight or at 45°. Result: segments 4,127 → 3,218. Floating jogs 1,139 → 50. Odd angles 83 → 39 (37 of them are short entries into fixed fan-out vias). Mid-route sharp bends 12. The remaining sharp "bends" sit inside pad copper where a track passes through a pad. Total track length 8,995 → 8,966 mm. DRC 0 unconnected / 0 clearance; current paths unchanged (2.30 W). | **Fixed** (small residue at tight fan-outs) |

## 2. Unrouted connections (E-01)

**Closed in fix pass 1:** 12VS_SW island, A2_SW1 (U951 pin 23), INA_ALERT U814↔U813 (routed on In2/In3), I2C_SDA U814 pin 4 (via in pad to the In2 track), PG_12VS, GND U811 / U815 pin 7 (via in pad to In1), VOUT_12VS (TVS island, fan eFuse and output joined).

**Closed in routing pass 2 (2026-12-04):**

| Net | How |
|---|---|
| U201 / U301 pins 22-23 (ISNSN/ISNSP → GND) | LO2 (and on U301 also the HB2 trace) moved off the strip under the IC body. A 0.25 mm F.Cu link now runs from pin 22 into the exposed pad (GND). LO2 re-routed from a via at pin 29 on In3 / In2. U301 HO2 re-routed from a 0.4 mm via at pin 27 (In3) to the Q304 gate. U301 HB2 now runs on F.Cu from a via above pin 26 to C306. |
| A1_ILC | A1_VCC2 B.Cu segment under pin 16 moved; 0.4 mm via at pin 16; routed to C904 (B.Cu) |
| A2_ILC | 0.4 mm via at pin 16; routed to C954 (In2) |
| VBUS U951 pin 36 | Rip-up router moved A2_VCC2 and dropped a via to the In4 VBUS plane |

For reference, the five that were open after pass 1:

| # | Net | From | To | What blocks it |
|---|---|---|---|---|
| 1 | A1_ILC | U901 pin 16 | C904 pin 1 (12 mm) | Pin 16 is enclosed on F.Cu by the escape tracks of pins 15 and 17, with a B.Cu track under the pin end. Moving C904 next to the pin does not help. Re-route the pin-15/17 escapes so a via can sit at pin 16. |
| 2 | A2_ILC | U951 pin 16 | C954 pin 1 (9 mm) | Same as #1 |
| 3 | VBUS | U951 pin 36 | VBUS copper / In4 plane | No room for a via at the pin (green/red tracks over the top row). Needs one track moved. |
| 4-5 | GND | U201 / U301 pins 22-23 | GND | These are **ISNSN / ISNSP**. The TI datasheet says to tie them to ground when the current monitor is unused; our design leaves it unused, so tying to GND is correct. They are enclosed by the J1/J2_SW2 driver trace above and the LO2 gate trace under the IC body. Re-route LO2 so pins 22-23 can reach the exposed pad (GND). In review 1 these were listed as "two small GND islands", because DRC reports them at the GND zone anchor (225.5, 30.5). |

## 2b. XT30 polarity check (E-15) - before the fix

**Note:** AMASS's own drawing was found (LCSC C2913282), but the copy here was too low-resolution to read its + mark. On the first assembled board, check with a meter that the contact under the moulded "+" on the housing reads the rail voltage, before plugging in a Jetson.

| Connector | Footprint "+" mark at | Our + net on |
|---|---|---|
| J201, J301 (Jetson 19 V) | pad 2 (GND) | pad 1 |
| J701, J711 (24 V) | pad 2 (GND) | pad 1 |
| J721 (FAN), J731, J741 (AUX) | pad 2 (GND) | pad 1 |
| J791, J792 (12 V), J793 (5 V) | pad 2 (GND) | pad 1 |

The board's own "+"/"−" labels follow our netlist, so the board labels and the footprint's built-in marks now disagree on every output connector.

## 3. Measured data

**Schematic to PCB parity: pass.** 341 parts in both, 0 pad-net mismatches.

**Current paths: unchanged after fix pass 1.** All 46 solved paths are within 0.02 mΩ of review 1; total copper loss is still 2.30 W.

| Path | R (mΩ) | Drop (mV) | Loss (W) |
|---|---|---|---|
| Battery lug → Q101 (30 A) | 0.11 | 3.5 | 0.10 |
| Q101 → shunts (30 A) | 0.08 | 2.3 | 0.07 |
| Shunts → Q102 (30 A) | 0.15 | 4.6 | 0.14 |
| VBUS → each converter / eFuse | 0.57-2.2 | ≤ 8.4 | ≤ 0.07 |
| Converter power paths (8-12 A) | 0.25-1.1 | ≤ 8.7 | ≤ 0.07 |
| AUX shunt → eFuse (5 A) | 2.4-3.2 | ≤ 16 | ≤ 0.08 |
| eFuse outputs (1-6 A) | 2.9-3.0 | ≤ 17.8 | ≤ 0.11 |

**Hot loops: pass** (about 12.5 mm on all 10 half-bridges). **Kelvin sensing: pass** (24 sense nets, none touches a power pad).

**Capacitor pad to IC pin, before → after fix pass 1:**

| Capacitor | IC pin | Before (mm) | After (mm) |
|---|---|---|---|
| C805 / C806 | U803 1 (VDD) | 23.9 / 20.5 | 2.1 / 2.9 |
| C807 | U804 24 | 32.6 | 1.9 |
| C808 | U805 24 | 26.5 | 2.6 |
| C809 | U806 24 | 24.2 | 1.5 |
| C204 / C304 | U201 / U301 31 (VCC) | 8.5 | 5.1 / 4.8 |
| C205 / C305 | U201 / U301 35 (HB1) | 13.8 | 3.6 / 3.3 |
| C206 / C306 | U201 / U301 26 (HB2) | 11.4 | 4.5 / 5.1 |
| C905 | U901 1 (VCC1) | 9.5 | 4.5 |
| C802 | U801 2 (VIN) | 8.7 | 2.2 |
| C907 / C957 | U901 / U951 25 (HB1) | 17.8 | 17.8 (no room) |

**Ground returns after the XT30 fix** (local solve, − pin to the nearest output-cap grounds, old → new): J201 0.36 → 0.25 mΩ, J301 0.39 → 0.27, J791 0.23 → 0.15, J792 0.24 → 0.15, J793 0.28 → 0.24, J701 0.56 → 0.47, J731 0.48 → 0.52. J711/J741 have no cap within 22 mm for the local method; they have the same layout as J701/J731. + paths unchanged within 0.2 mΩ; total copper loss 2.32 W.

**DRC after routing pass 2:** 0 clearance/short errors, **0 unconnected**, 0 dangling vias or tracks, 4 accepted hole flags (E-11), 0 silkscreen, 0 isolated copper. Current paths unchanged (46 paths, 2.30 W).

## 4. Likely false positives (triaged)

* DRC hole clearance inside J801 USB-C: library footprint (E-11).
* "Power net track under 0.5 mm": these are pin taps, not current paths (section 3).
* The GND zone-to-zone "unconnected" items at (225.5, 30.5) are the anchor point of the GND pour; the real gaps were U201/U301 pins 22-23 (section 2).

## 5. Verification basis and what was not done

| Check in the skill's contract | Done? | Notes |
|---|---|---|
| `datasheets/` present | **No** | E-09. Needed: LM5177, LM51772, LM5145, TPS54560B, LM5069, LM74700-Q1, TPS16630, INA238, LM5164, TCA9535, MCP2221A, USBLC6-2, BSC028N06LS3, CSD18540Q5B, CSD19536KTT, AMASS XT30PW-F. |
| kicad-happy analyzers | **Not run** | Only `SKILL.md` was supplied. The same checks were done with the project's own pcbnew scripts (`review_checks.py`, `irbatch.py`, hot-loop, DRC/ERC). |
| KiCad DRC / ERC | Done | pcbnew `WriteDRCReport` (KiCad 7 python) |
| Schematic ↔ PCB parity | Done | 341/341 parts, 0 mismatches |
| IC pinouts against datasheets | LM5177 done | **All 38 LM5177 pins match TI's pin table** (SNVSBU4): BIAS from VOUT, IMONOUT/DTRK/SYNC/MODE to VCC, ISNSP/ISNSN to GND (monitor unused), PowerPAD to GND. Others need E-09. |
| Thermal | Estimate only | Copper loss 2.30 W |
| EMC, SPICE, lifecycle audit | Not performed | Not installed / needs network |
| Gerbers | Regenerated | 18 files; regenerate again before ordering (E-08) |

## 6. Change log

| Date | Change |
|---|---|
| 2026-12-04 | Review 1 of the v4 layout: register created, E-01 to E-14 logged |
| 2026-12-04 | Fix pass 1: E-02, E-05, E-10, E-12 fixed; E-03, E-04 improved; E-01 cut from 14 to 5; fab files regenerated; LM5177 pinout verified against TI; new E-15 (XT30 polarity, critical), E-16, E-17 |
| 2026-12-04 | Routing pass 2: last 5 connections routed, E-01 fixed (0 unconnected); fab files regenerated; E-17 updated, E-18 added. Board outline unchanged. |
| 2026-12-04 | Track clean-up: jagged autorouter tracks rebuilt as 0/45/90° routes (E-19); fab files regenerated |
| 2026-12-04 | Gerber review (E-21); bottom silk layer count corrected |
| 2026-12-05 | E-24 mechanical: 6 more M3 holes, 15 mm nylon standoffs, edge ribs; chassis drawing / DXF / envelope STEP |
| 2026-12-05 | E-25 KiCad 10 DRC/ERC clean-up; Gerbers/BOM/CPL regenerated |
| 2026-12-12 | E-26 hot-swap timer and FET swap (function/safety review); thermal and start-up calcs in tools/calc |
| 2026-12-12 | E-27 LM5177 compensation from loop simulation |
| 2026-12-05 | E-06 VIN bypass caps added (6), E-03 LM51772 bootstrap caps moved to the pins, E-16 TVS diodes moved to the connectors; DRC clean, parity 1,173 pins 0 mismatches; fab files regenerated (118 BOM lines, 345 placements) |
| 2026-12-04 | eFuses changed to HTSSOP-20 for stock (E-22); LCSC numbers added to the JLC BOM (E-23); fab files regenerated |
| 2026-12-04 | Datasheet pin check of all ICs (E-09 done); E-20 LM51772 CDC tied to GND |
| 2026-12-04 | E-15 fixed: XT30 pin swap in schematic, connectors shifted 5 mm, neighbours moved and re-routed, solid zone connection on XT30 pins; ground returns measured (section 3) |
