"""Net classes + design rules (written into the .kicad_pro) for JLCPCB 4-layer, 2 oz outer."""
import json, re
PRO = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pro"
POWER = ["VBAT_IN", "VRP", "HS_SNS", "VBUS",
         "VOUT_J1_PRE", "VOUT_J1", "VOUT_J2_PRE", "VOUT_J2",
         "VOUT_12VD_PRE", "VOUT_12VD", "VOUT_12VS_PRE", "VOUT_12VS",
         "VOUT_5V_PRE", "VOUT_5V", "VOUT_AUX1_PRE", "VOUT_AUX2_PRE"]
SHEET = {"J1": "Jetson-1 19 V buck-boost (LM5177)", "J2": "Jetson-2 19 V buck-boost (LM5177)",
         "12VD": "12 V display rail (LM5145)", "12VS": "12 V sensor rail (LM5145)",
         "5V": "5.1 V rail (TPS54560B)", "A": "AUX programmable outputs (2 x LM51772)",
         "LO": "Load outputs (TPS16630 eFuses)", "IN": "Input protection", "T": "Telemetry and control"}
POWER += ["/%s/J%d_%s" % (SHEET["J%d" % i], i, n) for i in (1, 2) for n in ("SW1", "SW2", "LA")]
POWER += ["/%s/%s_SW" % (SHEET[k], k) for k in ("12VD", "12VS", "5V")]
POWER += ["/%s/A%d_%s" % (SHEET["A"], i, n) for i in (1, 2) for n in ("SW1", "SW2", "LA", "ISP", "ISN")]
POWER += ["/%s/OUT_%s" % (SHEET["LO"], c) for c in
          ("ZLAC1", "ZLAC2", "BUMPER", "SPARE24", "MONF", "MONB", "ZEDLQ", "L1", "HUB", "ROUTER", "FANS",
           "OAK", "HCSR", "AUX1", "AUX2")]
DRIVE = ["/%s/J%d_%s" % (SHEET["J%d" % i], i, n) for i in (1, 2) for n in ("HO1", "HO2", "LO1", "LO2", "HB1", "HB2", "VCC")]
DRIVE += ["/%s/%s_%s" % (SHEET[k], k, n) for k in ("12VD", "12VS") for n in ("HO", "LO", "BST", "VCC")]
DRIVE += ["/%s/A%d_%s" % (SHEET["A"], i, n) for i in (1, 2) for n in ("HO1", "HO2", "LO1", "LO2", "HB1", "HB2", "VCC1", "VCC2")]
DRIVE += ["/%s/5V_BOOT" % SHEET["5V"], "/%s/3V3_SW" % SHEET["T"], "/%s/3V3_BST" % SHEET["T"],
          "/%s/RP_GATE" % SHEET["IN"], "/%s/HS_GATE" % SHEET["IN"], "+3V3"]

def cls(name, track, clear, via_d, via_drill, color):
    return {"bus_width": 12, "clearance": clear, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "name": name, "pcb_color": color, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": track, "via_diameter": via_d, "via_drill": via_drill, "wire_width": 6}
d = json.load(open(PRO))
d["net_settings"]["classes"] = [cls("Default", 0.2, 0.2, 0.6, 0.3, "rgba(0, 0, 0, 0.000)"),
                                cls("Drive", 0.3, 0.2, 0.6, 0.3, "rgba(194, 120, 10, 0.800)"),
                                cls("Power", 0.3, 0.2, 0.6, 0.3, "rgba(15, 118, 110, 0.800)")]
d["net_settings"]["netclass_patterns"] = ([{"netclass": "Power", "pattern": n} for n in POWER] +
                                          [{"netclass": "Drive", "pattern": n} for n in DRIVE])
r = d["board"]["design_settings"]["rules"]
r.update({"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.2,
          "min_hole_clearance": 0.25, "min_copper_edge_clearance": 0.4, "min_via_annular_width": 0.1, "min_resolved_spokes": 1})
json.dump(d, open(PRO, "w"), indent=2)
json.dump({"POWER": POWER, "DRIVE": DRIVE}, open("/tmp/classes.json", "w"))
print(len(POWER), "power nets,", len(DRIVE), "drive nets")
