"""JLCPCB assembly BOM (Comment, Designator, Footprint, LCSC Part #, Manufacturer, MPN, Notes)
and CPL (Designator, Mid X, Mid Y, Layer, Rotation) from the placed board."""
import csv, re, pcbnew, collections
OUT = "/mnt/user-data/outputs/Power-PCB"
src = list(csv.reader(open(OUT + "/manriix-power_BOM_draft.csv")))[1:]

MPN = {  # value prefix -> (manufacturer, MPN, note)
    "SMDJ33CA": ("Littelfuse", "SMDJ33CA", ""),
    "B560C": ("Diodes Inc", "B560C-13-F", ""),
    "SMBJ20A": ("Littelfuse", "SMBJ20A", ""), "SMBJ14A": ("Littelfuse", "SMBJ14A", ""),
    "SMBJ6.0A": ("Littelfuse", "SMBJ6.0A", ""),
    "CSD18540Q5B": ("Texas Instruments", "CSD18540Q5B", ""),
    "CSD19536KTT": ("Texas Instruments", "CSD19536KTT", "D2PAK, SOA checked"),
    "BSC028N06LS3": ("Infineon", "BSC028N06LS3 G", "Logic-level, 60 V, 2.8 mOhm"),
    "6.8uH Isat>=20A": ("Coilcraft", "XAL1510-682MEB", "Alt: any 6.8 uH, Isat >= 20 A, DCR <= 6 mOhm, 15x15 mm"),
    "6.8uH Isat>=8A": ("Coilcraft", "XAL6060-682MEB", ""),
    "6.8uH Isat>=15A": ("Coilcraft", "XAL1010-682MEB", ""),
    "22uH": ("Bourns", "SRN6045TA-220M", ""),
    "LM74700-Q1": ("Texas Instruments", "LM74700QDBVRQ1", ""),
    "LM5069MM-2": ("Texas Instruments", "LM5069MM-2/NOPB", ""),
    "LM5177": ("Texas Instruments", "LM5177DCPR", ""),
    "LM5145": ("Texas Instruments", "LM5145RGYR", ""),
    "TPS54560B": ("Texas Instruments", "TPS54560BDDAR", ""),
    "TPS16630": ("Texas Instruments", "TPS16630RGER", ""),
    "LM5164": ("Texas Instruments", "LM5164DDAR", ""),
    "USBLC6": ("STMicroelectronics", "USBLC6-2SC6", ""),
    "MCP2221A": ("Microchip", "MCP2221A-I/SL", ""),
    "TCA9535": ("Texas Instruments", "TCA9535PWR", ""),
    "INA238": ("Texas Instruments", "INA238AIDGSR", ""),
    "LM51772": ("Texas Instruments", "LM51772RHAR", "Check JLC stock early: newer part"),
    "220uF 50V alu": ("Panasonic", "EEE-FK1H221P", "or equivalent 10x10.5 SMD"),
    "100uF 63V alu": ("Panasonic", "EEE-FK1J101P", "or equivalent 10x10.5 SMD"),
}
CONN = {"MKDS-1,5": ("Phoenix Contact", "MKDS 1,5/2-5,08 (1715721)", "JLC clone OK: 2P 5.08 mm screw terminal, >= 10 A"),
        "MKDS-3": ("Phoenix Contact", "MKDS 3/2-5,08 (1711026)", "JLC clone OK: 2P 5.08 mm screw terminal, >= 16 A"),
        "USB_C": ("HCTL", "HC-TYPE-C-16P-01A", ""),
        "XT30PW-F": ("AMASS", "XT30PW-F", "Female board-mount XT30, 15 A continuous"),
        "JST_GH": ("JST", "SM04B-GHS-TB(LF)(SN)", "")}

board = pcbnew.LoadBoard(OUT + "/manriix-power.kicad_pcb")
fps = {f.GetReference(): f for f in board.GetFootprints()}
rows = []
for refs, qty, val, fp, lcsc, note in src:
    reflist = [r.strip() for r in refs.split(",")]
    man = mpn = ""; extra = note
    for k, v in sorted(MPN.items(), key=lambda kv: -len(kv[0])):
        if val.startswith(k) or k in val:
            man, mpn, n2 = v; extra = "; ".join(x for x in (note, n2) if x); break
    for k, v in CONN.items():
        if k in fp:
            man, mpn, n2 = v; extra = "; ".join(x for x in (note, n2) if x)
    if "MountingHole" in fp:
        continue  # M5 lugs are bare plated holes: nothing to assemble
    pkg = fps[reflist[0]].GetFPID().GetLibItemName().wx_str() if reflist[0] in fps else fp.split(":")[-1]
    m = re.match(r"(R|C)_(\d{4})_", pkg)
    if m and not mpn:
        size = m.group(2)
        clean = re.sub(r"\s*\(.*?\)", "", val)
        if m.group(1) == "R":
            if not re.search(r"%", clean): clean += " 1%" if re.search(r"\d", clean) else ""
            comment = "%s %s resistor" % (clean, size)
        else:
            comment = "%s %s capacitor" % (clean, size)
            if "V" not in clean: extra = "; ".join(x for x in (extra, ">= 25 V X7R/C0G") if x)
    else:
        comment = "%s %s" % (mpn or val, "")
    rows.append([comment.strip(), ",".join(reflist), pkg, lcsc, man, mpn, extra])

grp = collections.OrderedDict()
for c, refs, pkg, lc, man, mpn, ex in rows:
    k = (c, pkg, mpn)
    if k in grp: grp[k][1] += "," + refs
    else: grp[k] = [c, refs, pkg, lc, man, mpn, ex]
rows = list(grp.values())
with open(OUT + "/fab/manriix-power_BOM_JLCPCB.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer", "MPN", "Notes"])
    w.writerows(rows)
# CPL: KiCad origin at board top-left corner, Y up for JLC
OX, OY = 30.0, 30.0
with open(OUT + "/fab/manriix-power_CPL_JLCPCB.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for ref in sorted(fps, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        fpo = fps[ref]
        if ref.startswith("H") or ref in ("J101", "J102"): continue
        p = fpo.GetPosition()
        w.writerow([ref, "%.3fmm" % (p.x / 1e6 - OX), "%.3fmm" % (156.0 - (p.y / 1e6 - OY)), "Top" if fpo.GetLayer() == pcbnew.F_Cu else "Bottom",
                    "%.0f" % (fpo.GetOrientationDegrees() % 360)])
print(len(rows), "BOM lines;", sum(len(r[1].split(",")) for r in rows), "placements")
