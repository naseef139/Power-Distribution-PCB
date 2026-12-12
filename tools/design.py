import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import kigen as k

OUT = "/mnt/user-data/outputs/Power-PCB"
os.makedirs(OUT, exist_ok=True)
ROOT = k.U()

TI = "https://www.ti.com/lit/gpn/"
FP = dict(
    r0603="Resistor_SMD:R_0603_1608Metric", r2512="Resistor_SMD:R_2512_6332Metric",
    c0603="Capacitor_SMD:C_0603_1608Metric", c0402="Capacitor_SMD:C_0402_1005Metric", c0805="Capacitor_SMD:C_0805_2012Metric",
    c1210="Capacitor_SMD:C_1210_3225Metric", cp10="Capacitor_SMD:CP_Elec_10x10.5",
    smc="Diode_SMD:D_SMC", smb="Diode_SMD:D_SMB", son="Package_TO_SOT_SMD:TDSON-8-1",
    d2pak="Package_TO_SOT_SMD:TO-263-2", m5="MountingHole:MountingHole_5.3mm_M5_Pad_Via",
    tb2="Connector_AMASS:AMASS_XT30PW-F_1x02_P2.50mm_Horizontal",
)

# ---------- custom symbols (pinouts from TI datasheets) ----------
P = "passive"
LM5069 = k.custom_ic("manriix:LM5069", "U",
    [("2", "VIN", P), ("1", "SENSE", P), ("3", "UVLO", P), ("4", "OVLO", P), ("6", "TIMER", P), ("7", "PWR", P)],
    [("10", "GATE", P), ("9", "OUT", P), ("8", "PGD", P), None, None, ("5", "GND", P)],
    width=17.78, footprint="manriix:VSSOP-10_3x3mm_P0.5mm", datasheet=TI + "LM5069",
    desc="9-80V hot-swap controller with power limiting (LM5069-2 = auto-retry)")
LM5177 = k.custom_ic("manriix:LM5177", "U",
    [("3", "VIN", P), ("1", "BIAS", P), ("4", "EN/UVLO", P), ("12", "MODE", P), ("11", "SYNC", P),
     ("10", "DTRK", P), ("13", "CFG", P), ("14", "SLOPE", P), ("15", "RT", P), ("16", "SS/ATRK", P),
     ("18", "COMP", P), ("19", "FB", P), ("20", "VOUT", P), ("23", "ISNSP", P), ("22", "ISNSN", P),
     ("6", "IMONOUT", P), ("7", "nFLT", P), ("8", "HO1_LL", P), ("9", "HO2_LL", P)],
    [("35", "HB1", P), ("34", "HO1", P), ("36", "SW1", P), ("32", "LO1", P), ("37", "CSA", P), ("38", "CSB", P),
     None, ("26", "HB2", P), ("27", "HO2", P), ("25", "SW2", P), ("29", "LO2", P), None,
     ("31", "VCC", P), ("17", "AGND", P), ("30", "PGND", P), ("39", "PAD", P), None,
     ("2,5,21,24,28,33", "NC", P)],
    width=25.4, footprint="manriix:TI_DCP0038A_HTSSOP-38-1EP_4.4x9.7mm_P0.5mm_EP2.9x4.7mm_ThermalVias", datasheet=TI + "LM5177",
    desc="60V 4-switch buck-boost controller, HTSSOP-38 DCP")
LM5145 = k.custom_ic("manriix:LM5145", "U",
    [("20", "VIN", P), ("1", "EN/UVLO", P), ("2", "RT", P), ("3", "SS/TRK", P), ("4", "COMP", P), ("5", "FB", P),
     ("8", "SYNCIN", P), ("7", "SYNCOUT", P), ("10", "PGOOD", P), ("6", "AGND", P)],
    [("17", "BST", P), ("18", "HO", P), ("19", "SW", P), ("13", "LO", P), ("11", "ILIM", P), ("14", "VCC", P),
     ("12", "PGND", P), ("15,21", "EP", P), ("9,16", "NC", P)],
    width=20.32, footprint="Package_DFN_QFN:Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm_ThermalVias", datasheet=TI + "LM5145",
    desc="75V synchronous buck controller, VQFN-20 RGY")
LM76005 = k.custom_ic("manriix:LM76005", "U",
    [("20,21,22", "PVIN", P), ("18", "EN", P), ("17", "SYNC/MODE", P), ("10", "RT", P), ("11", "SS/TRK", P),
     ("12", "FB", P), ("9", "BIAS", P), ("16", "PGOOD", P)],
    [("1,2,3,4,5", "SW", P), ("6", "BOOT", P), ("8", "VCC", P), None, ("13,14,15", "AGND", P), ("24,25,26", "PGND", P),
     ("31,19,27,28,29,30", "DAP/GND", P), ("7,23", "NC", P)],
    width=20.32, footprint="manriix:TI_RNP0030B_WQFN-30 (import from TI)", datasheet=TI + "LM76005",
    desc="60V 5A synchronous buck converter, WQFN-30 RNP")
LM51772 = k.custom_ic("manriix:LM51772", "U",
    [("36", "VIN", P), ("40", "BIAS", P), ("37", "EN/UVLO", P), ("38", "nRST", P), ("5", "SDA/CFG3", P), ("6", "SCL/CFG4", P),
     ("9", "ADDR/SLOPE", P), ("8", "CFG2", P), ("7", "MODE", P), ("3", "SYNC", P), ("4", "DTRK", P), ("12", "RT", P),
     ("2", "SS/ATRK", P), ("13", "COMP", P), ("14", "FB/SEL_intFB", P), ("18", "VOUT", P), ("15", "VIN-FB", P),
     ("16", "ILIMCOMP/ISET", P), ("10", "CDC", P), ("11", "nFLT/nINT", P), ("35", "DRV1", P)],
    [("25", "HB1", P), ("24", "HO1", P), ("23", "SW1", P), ("27", "LO1", P), ("22", "CSA", P), ("21", "CSB", P), None,
     ("31", "HB2", P), ("32", "HO2", P), ("33", "SW2", P), ("30", "LO2", P), None, ("20", "ISNSP", P), ("19", "ISNSN", P), None,
     ("1", "VCC1", P), ("29", "VCC2", P), ("17", "AGND", P), ("28", "PGND", P), ("41", "PAD", P), ("26,34,39", "NC", P)],
    width=27.94, footprint="manriix:Texas_RHA0040P_VQFN-40-1EP_6x6mm_P0.5mm_EP3.3x3.3mm_ThermalVias", datasheet=TI + "LM51772",
    desc="55V 4-switch buck-boost controller with I2C, VQFN-40 RHA")
TPS16630 = k.custom_ic("manriix:TPS16630", "U",
    [("1,2,3", "IN", P), ("6", "P_IN", P), ("7", "UVLO", P), ("8", "OVP", P), ("10", "dVdT", P), ("11", "ILIM", P),
     ("12", "MODE", P), ("13", "SHDN", P), ("4,5", "NC (tied to IN)", P)],
    [("18,19,20", "OUT", P), ("15", "FLT", P), ("16", "PGOOD", P), ("14", "IMON", P), ("9,21", "GND", P),
     ("17", "NC", P)],
    width=15.24, footprint="Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias", datasheet=TI + "TPS1663",
    desc="60V 6A eFuse with adjustable OVP cut-off, HTSSOP-20 PWP (PWP0020T)")
INA238 = k.custom_ic("manriix:INA238", "U",
    [("10", "IN+", P), ("9", "IN-", P), ("8", "VBUS", P), ("1", "A1", P), ("2", "A0", P)],
    [("6", "VS", P), ("4", "SDA", P), ("5", "SCL", P), ("3", "ALERT", P), ("7", "GND", P)],
    width=12.7, footprint="manriix:VSSOP-10_3x3mm_P0.5mm", datasheet=TI + "INA238", desc="85V 16-bit I2C power monitor")
USBLC6 = k.custom_ic("manriix:USBLC6-2SC6", "U", [("1,6", "IO1", P), ("3,4", "IO2", P)], [("5", "VBUS", P), ("2", "GND", P)],
    width=10.16, footprint="Package_TO_SOT_SMD:SOT-23-6", datasheet="https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
    desc="USB ESD protection, SOT-23-6")
NMOS_SON = k.custom_ic("manriix:NMOS_SON5x6", "Q",
    [("4", "G", P)], [("5", "D", P), None, ("1,2,3", "S", P)], width=7.62,
    footprint=FP["son"], desc="N-MOSFET, 5x6 SON / SuperSO8 / TDSON-8")
NMOS_D2 = k.custom_ic("manriix:NMOS_D2PAK", "Q",
    [("1", "G", P)], [("2", "D", P), None, ("3", "S", P)], width=7.62,
    footprint=FP["d2pak"], desc="N-MOSFET, D2PAK")

LIBS = {
    "Device:R": k.lib_symbol("Device", "R"), "Device:C": k.lib_symbol("Device", "C"),
    "Device:C_Polarized": k.lib_symbol("Device", "C_Polarized"), "Device:L": k.lib_symbol("Device", "L"),
    "Device:D_TVS": k.lib_symbol("Device", "D_TVS"), "Device:D_Zener": k.lib_symbol("Device", "D_Zener"),
    "Device:D_Schottky": k.lib_symbol("Device", "D_Schottky"),
    "Mechanical:MountingHole_Pad": k.lib_symbol("Mechanical", "MountingHole_Pad"),
    "Connector_Generic:Conn_01x02": k.lib_symbol("Connector_Generic", "Conn_01x02"),
    "Power_Management:LM74700": k.lib_symbol("Power_Management", "LM74700"),
    "power:GND": k.lib_symbol("power", "GND"), "power:PWR_FLAG": k.lib_symbol("power", "PWR_FLAG"),
    "manriix:LM5069": LM5069, "manriix:LM5177": LM5177, "manriix:LM5145": LM5145,
    "Regulator_Switching:TPS54560BDDA": k.lib_symbol("Regulator_Switching", "TPS54560BDDA"), "manriix:LM51772": LM51772, "manriix:TPS16630": TPS16630, "manriix:INA238": INA238, "manriix:USBLC6-2SC6": USBLC6,
    "Regulator_Switching:LM5164DDA": k.lib_symbol("Regulator_Switching", "LM5164DDA"),
    "Interface_USB:MCP2221AxSL": k.lib_symbol("Interface_USB", "MCP2221AxSL"),
    "Interface_Expansion:TCA9535PWR": k.lib_symbol("Interface_Expansion", "TCA9535PWR"),
    "Connector:USB_C_Receptacle_USB2.0_16P": k.lib_symbol("Connector", "USB_C_Receptacle_USB2.0_16P"),
    "Device:R_Pack04": k.lib_symbol("Device", "R_Pack04"), "Device:R_Shunt": k.lib_symbol("Device", "R_Shunt"),
    "Connector_Generic:Conn_01x04": k.lib_symbol("Connector_Generic", "Conn_01x04"),
    "manriix:NMOS_SON5x6": NMOS_SON, "manriix:NMOS_D2PAK": NMOS_D2,
}


def new_sheet(title, fname, page, base):
    s = k.Sheet(title, fname, page, root_uuid=ROOT)
    s.pwr_base = base
    for kk, v in LIBS.items():
        s.add_lib(kk, *v)
    return s


def R(s, ref, val, x, y, a, b, fp=FP["r0603"], **kw):
    s.part("Device:R", ref, val, x, y, {"1": a, "2": b}, fp=fp, **kw)


def RS(s, ref, val, x, y, a, b, ka, kb):
    """4-terminal (Kelvin) shunt: 1/4 = current, 2 = sense at pin-1 end, 3 = sense at pin-4 end."""
    s.part("Device:R_Shunt", ref, val, x, y, {"1": a, "4": b, "2": ka, "3": kb}, fp="manriix:R_2512_Kelvin")


def C(s, ref, val, x, y, a, b, fp=FP["c0603"], pol=False):
    s.part("Device:C_Polarized" if pol else "Device:C", ref, val, x, y, {"1": a, "2": b}, fp=fp)


def Q(s, ref, val, x, y, g, d, src, d2=False):
    if d2:
        s.part("manriix:NMOS_D2PAK", ref, val, x, y, {"1": g, "2": d, "3": src}, fp=FP["d2pak"])
    else:
        s.part("manriix:NMOS_SON5x6", ref, val, x, y, {"4": g, "5": d, "1": src, "2": src, "3": src}, fp=FP["son"])


# ================= Sheet 2: input protection =================
def input_protection():
    s = new_sheet("Input protection", "input_protection.kicad_sch", "2", 100)
    s.globals |= {"VBUS", "BUS_PG", "VRP", "HS_SNS", "+3V3", "IN_SNSP", "IN_SNSN"}
    X = [40, 80, 120, 160, 200, 240, 280, 320, 360]
    s.part("Mechanical:MountingHole_Pad", "J101", "VBAT+ M5 lug", X[0], 50, {"1": "VBAT_IN"}, fp=FP["m5"])
    s.part("Mechanical:MountingHole_Pad", "J102", "VBAT- M5 lug", X[0], 80, {"1": "GND"}, fp=FP["m5"])
    s.flag("VBAT_IN", X[0] + 15, 45)
    s.flag("GND", X[0] + 15, 75)
    s.flag("VBUS", X[7] + 40, 45)
    s.part("Device:D_TVS", "D101", "SMDJ33CA", X[1], 50, {"1": "VBAT_IN", "2": "GND"}, fp=FP["smc"])
    C(s, "C101", "100nF 100V X7R", X[1], 80, "VBAT_IN", "GND", fp=FP["c0805"])
    s.part("Power_Management:LM74700", "U101", "LM74700-Q1 (DBV)", X[2] + 10, 60,
           {"1": "RP_VCAP", "2": "GND", "3": "VBAT_IN", "4": "VRP", "5": "RP_GATE", "6": "VBAT_IN"},
           ds=TI + "LM74700-Q1")
    C(s, "C102", "100nF 25V X7R", X[2] - 5, 95, "RP_VCAP", "VBAT_IN")
    Q(s, "Q101", "CSD18540Q5B 60V", X[3] + 5, 55, "RP_GATE", "VRP", "VBAT_IN")
    RS(s, "R101", "3m 1% 2512 >=2W", X[4], 45, "VRP", "HS_SNS", "IN_SNSP", "IN_SNSN")
    R(s, "R102", "3m 1% 2512 >=2W", X[4] + 15, 45, "VRP", "HS_SNS", fp=FP["r2512"])
    C(s, "C103", "100nF 100V X7R", X[4], 75, "IN_SNSP", "GND", fp=FP["c0805"])
    s.part("manriix:LM5069", "U102", "LM5069MM-2", X[5] + 10, 70,
           {"2": "IN_SNSP", "1": "IN_SNSN", "3": "UV", "4": "OV", "6": "TMR", "7": "PWR_SET",
            "10": "HS_GDRV", "9": "VBUS", "8": "BUS_PG", "5": "GND"})
    R(s, "R103", "10R", X[7] - 10, 40, "HS_GDRV", "HS_GATE")
    Q(s, "Q102", "CSD19536KTT (check SOA)", X[7] + 15, 50, "HS_GATE", "HS_SNS", "VBUS", d2=True)
    R(s, "R104", "95.3k 1%", X[0], 130, "VRP", "UV")
    R(s, "R105", "14.3k 1%", X[0] + 15, 130, "UV", "GND")
    R(s, "R106", "47.5k 1%", X[0] + 30, 130, "VRP", "OV")
    R(s, "R107", "4.02k 1%", X[0] + 45, 130, "OV", "GND")
    C(s, "C104", "470nF 25V X7R", X[1] + 30, 130, "TMR", "GND")
    R(s, "R108", "15.0k 1%", X[1] + 45, 130, "PWR_SET", "GND")
    R(s, "R109", "100k", X[2] + 40, 130, "+3V3", "BUS_PG")
    s.part("Device:D_Schottky", "D102", "B560C 60V 5A", X[3] + 40, 130, {"1": "VBUS", "2": "GND"}, fp=FP["smc"])
    C(s, "C105", "220uF 50V alu", X[5], 130, "VBUS", "GND", fp=FP["cp10"], pol=True)
    C(s, "C106", "220uF 50V alu", X[5] + 15, 130, "VBUS", "GND", fp=FP["cp10"], pol=True)
    C(s, "C107", "4.7uF 100V X7R", X[5] + 30, 130, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C108", "4.7uF 100V X7R", X[5] + 45, 130, "VBUS", "GND", fp=FP["c1210"])
    s.text(NOTES_IN, 20, 160)
    return s


NOTES_IN = """DESIGN NOTES - input protection (pack 20-29.2 V, logic trunk fused 30 A upstream)
D101 SMDJ33CA bidirectional TVS: 33 V standoff (> 29.2 V full charge); clamp ~53 V < 60 V rating of downstream ICs. Bidirectional so a reversed battery does not dump through it before the 30 A fuse.
U101/Q101 LM74700-Q1 ideal diode = reverse-polarity + reverse-current block. EN tied to ANODE (always on). VCAP 100 nF >= 10 x Ciss(Q101). RDS(on) target 20-50 mV / I_nom (1.3-3.3 mOhm at 15 A).
U102 LM5069-2 hot-swap (auto-retry): RSNS = R101||R102 = 1.5 mOhm. I_LIM = VCL/RSNS = 48.5/55/61.5 mV -> 32/37/41 A (min/typ/max). Circuit breaker 105 mV -> ~70 A.
 Power limit: RPWR = 1.3e5 x RSNS x (P_LIM - VDS x 1.18 mV / RSNS) = 195 x (100 - 23.0) = 15.0 k (P_LIM = 100 W; min VSNS 5 mV forces P_LIM >= 97 W at RSNS 1.5 mOhm).
 Start into ~700 uF bus: t ~ C V^2 / (2 P) = 3.0 ms. TIMER (E-26): start-up into ~1.1 mF takes 3-8.5 ms (simulated, PLIM 75-100 W); C = 470 nF -> fault time 14.7 min / 22 typ ms (>= 1.5 x t_start).
 Q102 must survive 100 W for ~5 ms at 29 V (3.4 A): CHECK the SOA curve before ordering; D2PAK chosen for SOA. VGS rating > 12 V gate drive.
 UVLO/OVLO option B: R104 95.3k / R105 14.3k -> ON 21.2 V, OFF 19.2 V. R106 47.5k / R107 4.02k -> OFF 32.0 V, back ON 31.0 V.
D102 freewheel Schottky clamps the bus when the FET opens under inductive load. BUS_PG (open drain) is pulled up to +3V3 and read by the I/O expander on page 9. VRP / HS_SNS also feed the input INA238 (Kelvin).
LAYOUT (v4): straight 30 A chain J101 -> Q101 -> R101||R102 -> Q102 -> VBUS on solid copper, top AND bottom layer, stitched.
R101 is a 4-terminal Kelvin footprint: IN_SNSP / IN_SNSN leave from net-tie taps at the inner pad edges (LM5069 VIN/SENSE, INA238 IN+/IN-).
R101 and R102 carry equal current (symmetric copper), so sensing across R101 alone reads I/2 x 3 mOhm = I x 1.5 mOhm."""


# ================= Sheets 3/4: Jetson 19 V buck-boost =================
def jetson(n, page, base):
    p = "J%d" % n
    s = new_sheet("Jetson-%d 19 V buck-boost (LM5177)" % n, "jetson%d_19v.kicad_sch" % n, page, base)
    pre, out = "VOUT_%s_PRE" % p, "VOUT_%s" % p
    en, pg = "EN_%s" % p, "PG_%s" % p
    s.globals |= {"VBUS", pre, out, en, pg, "+3V3", p + "_SNSP", p + "_SNSN"}
    L = lambda x: "%s_%s" % (p, x)
    r = base
    s.part("manriix:LM5177", "U%d" % (base + 1), "LM5177DCPR", 150, 110, {
        "3": "VBUS", "1": pre, "4": en, "12": L("VCC"), "11": L("VCC"), "10": L("VCC"), "13": L("CFG"),
        "14": L("SLOPE"), "15": L("RT"), "16": L("SS"), "18": L("COMP"), "19": L("FB"), "20": pre,
        "23": "GND", "22": "GND", "6": L("VCC"), "7": pg, "8": "NC", "9": "NC",
        "35": L("HB1"), "34": L("HO1"), "36": L("SW1"), "32": L("LO1"), "37": L("CSA"), "38": L("CSB"),
        "26": L("HB2"), "27": L("HO2"), "25": L("SW2"), "29": L("LO2"), "31": L("VCC"), "17": "GND",
        "30": "GND", "39": "GND", "2": "NC", "5": "NC", "21": "NC", "24": "NC", "28": "NC", "33": "NC"},
        ds=TI + "LM5177")
    b = base
    # control passives column (left)
    R(s, "R%d" % (b + 1), "100k 1%", 40, 60, "VBUS", en)
    R(s, "R%d" % (b + 2), "9.31k 1%", 55, 60, en, "GND")
    R(s, "R%d" % (b + 3), "121k 1%", 40, 85, L("RT"), "GND")
    R(s, "R%d" % (b + 4), "113k 1%", 55, 85, L("SLOPE"), "GND")
    R(s, "R%d" % (b + 5), "16.2k 1%", 70, 85, L("CFG"), "GND")
    C(s, "C%d" % (b + 1), "47nF 25V C0G", 40, 110, L("SS"), "GND")
    R(s, "R%d" % (b + 6), "10k (RCOMP)", 55, 110, L("COMP"), L("CZ"))
    C(s, "C%d" % (b + 2), "18nF C0G (CCOMP)", 70, 110, L("CZ"), "GND")
    C(s, "C%d" % (b + 3), "150pF C0G (CPCOMP)", 85, 110, L("COMP"), "GND")
    R(s, "R%d" % (b + 7), "84.5k 1%", 40, 135, pre, L("FB"))
    R(s, "R%d" % (b + 8), "4.70k 1%", 55, 135, L("FB"), "GND")
    C(s, "C%d" % (b + 4), "47uF 6.3V X5R", 70, 135, L("VCC"), "GND", fp=FP["c0805"])
    R(s, "R%d" % (b + 9), "10k", 85, 135, pg, "+3V3")
    # power stage (right)
    C(s, "C%d" % (b + 5), "100nF 50V X7R", 215, 45, L("HB1"), L("SW1"))
    C(s, "C%d" % (b + 6), "100nF 50V X7R", 215, 135, L("HB2"), L("SW2"))
    Q(s, "Q%d" % (b + 1), "CSD18540Q5B 60V LL", 250, 55, L("HO1"), "VBUS", L("SW1"))
    Q(s, "Q%d" % (b + 2), "CSD18540Q5B 60V LL", 250, 85, L("LO1"), L("SW1"), "GND")
    Q(s, "Q%d" % (b + 3), "CSD18540Q5B 60V LL", 250, 125, L("LO2"), L("SW2"), "GND")
    Q(s, "Q%d" % (b + 4), "CSD18540Q5B 60V LL", 250, 155, L("HO2"), pre, L("SW2"))
    RS(s, "R%d" % (b + 10), "3m 1% 2512 (RCS)", 290, 70, L("SW1"), L("LA"), L("CSA"), L("CSB"))
    s.part("Device:L", "L%d" % (b + 1), "6.8uH Isat>=20A XAL1510-682", 290, 110, {"1": L("LA"), "2": L("SW2")},
           fp="Inductor_SMD:L_Coilcraft_XAL1510-682")
    for i in range(4):
        C(s, "C%d" % (b + 7 + i), "4.7uF 100V X7R", 322 + 16 * i, 50, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 11), "100uF 63V alu", 390, 50, "VBUS", "GND", fp=FP["cp10"], pol=True)
    C(s, "C%d" % (b + 20), "100nF 100V X7R (VIN)", 120, 60, "VBUS", "GND")  # E-06 local VIN bypass
    for i in range(4):
        C(s, "C%d" % (b + 12 + i), "10uF 50V X7R", 322 + 16 * i, 90, pre, "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 16), "220uF 35V polymer", 390, 90, pre, "GND", fp=FP["cp10"], pol=True)
    RS(s, "R%d" % (b + 11), "2m 1% 2512 (INA238 shunt)", 325, 130, pre, out, p + "_SNSP", p + "_SNSN")
    s.part("Device:D_Zener", "D%d" % (b + 1), "SMBJ20A", 345, 130, {"1": out, "2": "GND"}, fp=FP["smb"])
    s.part("Connector_Generic:Conn_01x02", "J%d" % (b + 1), "Jetson-%d 19 V out" % n, 375, 130,
           {"1": "GND", "2": out}, fp=FP["tb2"])   # XT30PW-F: pin 1 = (-), pin 2 = (+)
    s.text(NOTES_J.replace("@", p), 20, 185)
    return s


NOTES_J = """DESIGN NOTES - Jetson 19.0 V rail (@): VIN 19.2-29.2 V (boost-capable down to 16 V), 19.0 V / 8 A design (CC was 7 A), fsw 250 kHz
RT = (1/fsw - 20 ns) x 30.3 GOhm/s = 120.6k -> 121k.  FB: VOUT = 1.0 V x (1 + 84.5k/4.70k) = 18.98 V.
L: buck ripple at 29.2 V = (29.2-19)x19/(29.2 x 250k x 6.8u) = 3.9 A pp (49 %); boost ripple at 16 V = 1.5 A pp.  6.8 uH, Isat >= 20 A, DCR <= 6 mOhm.
RCS (in series with L, CSA = SW1 side, CSB = inductor side, Kelvin): boost worst case I_in = 19 x 8 / (0.95 x 16) = 10.0 A + 0.74 A ripple/2;
 RCS = 38.5 mV / (10.74 A x 1.2) = 2.99 mOhm -> 3 mOhm. Peak limit 12.8 / 16.7 / 19.5 A (min/typ/max) -> inductor Isat >= 20 A.
SLOPE: RCS/L = 441 Hz (limits 100-8000 Hz and < fsw/(10 x VOUT) = 1316 Hz OK); RSLOPE = L/RCS x 50e6 = 113k.
CFG 16.2k = DRSS on, hiccup short-circuit protection on, PSM 15 %, average current limiter off (IMONOUT tied to VCC).
MODE/SYNC/DTRK tied to VCC = forced PWM, no sync, full reference. BIAS from VOUT (VCC from 19 V instead of VIN, less loss).
EN/UVLO: 100k / 9.31k -> on at 15.2 V; also EN_@ for MCU (open-drain pull-down = rail off, default on).
SS: 47 nF x 1 V / 10 uA = 4.7 ms soft start.  nFLT -> PG_@ (10k to +3V3 on the telemetry rail).
FETs: CSD18540Q5B 60 V logic-level (Qg 41 nC; VCC = 5 V gate drive), rated above the 53 V TVS clamp.  Output TVS SMBJ20A.
COMP (E-27): RCOMP 10k, CCOMP 18 nF, CPCOMP 150 pF (gm 600 uS, ACS x RCS = 30 mOhm): fc ~7 kHz, PM > 80 deg, GM >= 10 dB from 17 to 29.2 V (tools/calc/bode5177.py). Verify with a load step at bring-up.
FOOTPRINT: U is the DCP (HTSSOP-38 with PowerPAD) - import TI's footprint before layout."""


# ================= Sheets 5/6: 12 V LM5145 rails =================
def rail12(tag, title, fname, page, base, iout, rilim, loads):
    s = new_sheet(title, fname, page, base)
    pre, out, en, pg = "VOUT_%s_PRE" % tag, "VOUT_%s" % tag, "EN_%s" % tag, "PG_%s" % tag
    s.globals |= {"VBUS", pre, out, en, pg, "+3V3", tag + "_SNSP", tag + "_SNSN"}
    L = lambda x: "%s_%s" % (tag, x)
    b = base
    s.part("manriix:LM5145", "U%d" % (b + 1), "LM5145RGYR", 150, 100, {
        "20": "VBUS", "1": en, "2": L("RT"), "3": L("SS"), "4": L("COMP"), "5": L("FB"), "8": L("VCC"), "7": "NC",
        "10": pg, "6": "GND", "17": L("BST"), "18": L("HO"), "19": L("SW"), "13": L("LO"), "11": L("ILIM"),
        "14": L("VCC"), "12": "GND", "15": "GND", "21": "GND", "9": "NC", "16": "NC"}, ds=TI + "LM5145")
    R(s, "R%d" % (b + 1), "100k 1%", 40, 55, "VBUS", en)
    R(s, "R%d" % (b + 2), "7.50k 1%", 55, 55, en, "GND")
    R(s, "R%d" % (b + 3), "33.2k 1%", 70, 55, L("RT"), "GND")
    C(s, "C%d" % (b + 1), "68nF 25V X7R", 85, 55, L("SS"), "GND")
    R(s, "R%d" % (b + 4), "33.2k 1% (RFB1)", 40, 85, pre, L("FB"))
    R(s, "R%d" % (b + 5), "2.37k 1% (RFB2)", 55, 85, L("FB"), "GND")
    R(s, "R%d" % (b + 6), "23.7k (RC1)", 70, 85, L("COMP"), L("C1"))
    C(s, "C%d" % (b + 2), "10nF C0G (CC1)", 85, 85, L("C1"), L("FB"))
    C(s, "C%d" % (b + 3), "47pF C0G (CC2)", 40, 115, L("COMP"), L("FB"))
    C(s, "C%d" % (b + 4), "1.8nF C0G (CC3)", 55, 115, pre, L("C3"))
    R(s, "R%d" % (b + 7), "1.82k (RC2)", 70, 115, L("C3"), L("FB"))
    R(s, "R%d" % (b + 8), "10k", 85, 115, pg, "+3V3")
    C(s, "C%d" % (b + 5), "2.2uF 16V X7R", 40, 145, L("VCC"), "GND", fp=FP["c0805"])
    C(s, "C%d" % (b + 6), "100nF 50V X7R", 215, 50, L("BST"), L("SW"))
    R(s, "R%d" % (b + 9), "%s 1%% (RILIM)" % rilim, 215, 120, L("ILIM"), L("SW"))
    C(s, "C%d" % (b + 7), "33pF C0G (CILIM)", 230, 120, L("ILIM"), "GND")
    Q(s, "Q%d" % (b + 1), "CSD18540Q5B 60V", 250, 60, L("HO"), "VBUS", L("SW"))
    Q(s, "Q%d" % (b + 2), "CSD18540Q5B 60V", 250, 100, L("LO"), L("SW"), "GND")
    s.part("Device:L", "L%d" % (b + 1), "6.8uH Isat>=20A XAL1510-682", 290, 80, {"1": L("SW"), "2": pre},
           fp="Inductor_SMD:L_Coilcraft_XAL1510-682")
    for i in range(4):
        C(s, "C%d" % (b + 8 + i), "4.7uF 100V X7R", 322 + 16 * i, 45, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 12), "100uF 63V alu", 390, 45, "VBUS", "GND", fp=FP["cp10"], pol=True)
    C(s, "C%d" % (b + 20), "100nF 100V X7R (VIN)", 120, 55, "VBUS", "GND", fp=FP["c0402"] if b == 500 else FP["c0603"])  # E-06 local VIN bypass (0402 on U501: no 0603 room)
    for i in range(4):
        C(s, "C%d" % (b + 13 + i), "22uF 25V X7R", 322 + 16 * i, 85, pre, "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 17), "220uF 16V polymer", 390, 85, pre, "GND", fp=FP["cp10"], pol=True)
    C(s, "C%d" % (b + 18), "220uF 16V polymer", 405, 85, pre, "GND", fp=FP["cp10"], pol=True)
    RS(s, "R%d" % (b + 10), "2m 1% 2512 (INA238 shunt)", 325, 125, pre, out, tag + "_SNSP", tag + "_SNSN")
    s.part("Device:D_Zener", "D%d" % (b + 1), "SMBJ14A", 345, 125, {"1": out, "2": "GND"}, fp=FP["smb"])
    s.text(NOTES_12.replace("@T", tag).replace("@I", str(iout)).replace("@R", rilim).replace("@LOADS", loads), 20, 175)
    return s


NOTES_12 = """DESIGN NOTES - @T 12.0 V rail, LM5145 voltage-mode sync buck. VIN 19.2-29.2 V, 12.0 V / @I A. Loads: @LOADS
fsw = 300 kHz: RT = 1e4 / fsw(kHz) = 33.3k -> 33.2k.  VOUT = 0.8 V x (1 + 33.2k/2.37k) = 12.01 V (TI design example 2 divider).
L 6.8 uH (same part as the Jetson rails): ripple = (29.2-12) x 12 / (29.2 x 300k x 6.8u) = 3.5 A pp at max VIN. Isat >= 20 A.
Current limit, RDS(on) sensing of Q2 (200 uA ILIM source, +4500 ppm/C tracks RDS(on)): RILIM = (I_LIM - dI/2) x RDS(on) / 200 uA, CSD18540Q5B RDS(on) ~2.0 mOhm at 7.5 V -> @R (E-26).
 Hiccup after 128 cycles. RDS(on) spread makes this a +/-30 % limit: per-load eFuses (page 8) do the precise limiting. CILIM: RILIM x C ~ 6 ns.
EN/UVLO: RUV1 = dV / 10 uA = 100k, RUV2 = 100k x 1.2 / (17 - 1.2) = 7.5k -> on 17.2 V, off ~16.2 V. EN_@T: MCU open-drain pull-down = rail off.
SS: 12.5 nF per ms -> 68 nF = 5.4 ms.  SYNCIN tied to VCC = forced PWM; SYNCOUT unused.
Type-III compensation (first pass, verify in TI calculator): Co ~480 uF eff. -> f0 = 2.8 kHz; fc = 30 kHz = kFF(15) x Kmid x f0 -> Kmid 0.72;
 RC1 = Kmid x RFB1 = 23.7k; CC1 = 2/(RC1 x 0.5 w0) = 10 nF; CC2 = 1/(RC1 x wsw/2) = 47 pF; CC3 = 1/(RFB1 x w0) = 1.8 nF; RC2 = 1/(CC3 x wESR 48 kHz) = 1.82k.
Output: INA238 shunt 2 mOhm, TVS SMBJ14A, then the eFuse outputs on page 8."""


# ================= Sheet 7: 5.1 V TPS54560B =================
def rail5():
    s = new_sheet("5.1 V rail (TPS54560B)", "rail_5v.kicad_sch", "7", 600)
    pre, out, en, pg = "VOUT_5V_PRE", "VOUT_5V", "EN_5V", "PG_5V"
    s.globals |= {"VBUS", pre, out, en, pg, "+3V3", "5V_SNSP", "5V_SNSN"}
    s.part("Regulator_Switching:TPS54560BDDA", "U601", "TPS54560BDDAR", 150, 100, {
        "1": "5V_BOOT", "2": "VBUS", "3": en, "4": "5V_RT", "5": "5V_FB", "6": "5V_COMP", "7": "GND", "9": "GND",
        "8": "5V_SW"}, fp="Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias", ds=TI + "TPS54560B")
    R(s, "R601", "442k 1% (R1)", 40, 60, "VBUS", en)
    R(s, "R602", "33.2k 1% (R2)", 55, 60, en, "GND")
    R(s, "R603", "243k 1% (RT)", 70, 60, "5V_RT", "GND")
    R(s, "R604", "54.9k 1% (R5)", 40, 95, pre, "5V_FB")
    R(s, "R605", "10.2k 1% (R6)", 55, 95, "5V_FB", "GND")
    R(s, "R606", "16.9k (R4)", 70, 95, "5V_COMP", "5V_CZ")
    C(s, "C601", "4.7nF C0G (C5)", 85, 95, "5V_CZ", "GND")
    C(s, "C602", "47pF C0G (C8)", 100, 95, "5V_COMP", "GND")
    C(s, "C603", "100nF 25V X7R (BOOT)", 215, 70, "5V_BOOT", "5V_SW")
    s.part("Device:D_Schottky", "D602", "B560C 60V 5A", 215, 115, {"1": "5V_SW", "2": "GND"}, fp=FP["smc"])
    s.part("Device:L", "L601", "6.8uH Isat>=8A XAL6060-682", 250, 90, {"1": "5V_SW", "2": pre},
           fp="Inductor_SMD:L_Coilcraft_XAL6060-XXX")
    for i in range(4):
        C(s, "C%d" % (604 + i), "2.2uF 100V X7R", 280 + 14 * i, 45, "VBUS", "GND", fp=FP["c1210"])
    for i in range(3):
        C(s, "C%d" % (608 + i), "47uF 10V X7R", 280 + 14 * i, 90, pre, "GND", fp=FP["c1210"])
    RS(s, "R607", "5m 1% 2512 (INA238 shunt)", 290, 125, pre, out, "5V_SNSP", "5V_SNSN")
    s.part("Device:D_Zener", "D601", "SMBJ6.0A", 310, 125, {"1": out, "2": "GND"}, fp=FP["smb"])
    R(s, "R608", "100k (PG_5V from INA/EN)", 85, 60, pg, "+3V3")
    s.text(NOTES_5V, 20, 175)
    return s


NOTES_5V = """DESIGN NOTES - 5.1 V rail, TPS54560B (60 V, 5 A, current mode, standard HSOP-8 PowerPAD) - values follow TI's own 5 V / 5 A / 400 kHz design example.
Replaces the LM76005: its RNP0030B mixed-pitch WQFN has no verified KiCad footprint, the TPS54560B uses a standard footprint and is common at LCSC.
VREF 0.8 V: R5 = R6 x (VOUT / 0.8 - 1) = 10.2k x 5.375 = 54.8k -> 54.9k, VOUT = 5.11 V (OAK-D max 5.25 V).
RT = 101756 x fsw(kHz)^-1.008 -> 243k = 400 kHz (as TI example).  L 6.8 uH Isat >= 8 A (TI example uses 7.2 uH): ripple (29.2 - 5.1) x 5.1 / (29.2 x 400k x 6.8u) = 1.55 A pp.
Compensation R4 16.9k, C5 4.7 nF, C8 47 pF and 3 x 47 uF 10 V output: identical to TI's example (same VOUT and output caps; current-mode loop gain is set by VOUT, COUT and load).
Non-synchronous: catch diode B560C (60 V 5 A, as TI example) - at 3.5 A peak load it dissipates ~2 W: give it a 2 oz copper pour.
EN UVLO (1.2 V, 1.2 uA pull-up, 3.4 uA hysteresis): R1 = dV / 3.4 uA = 442k, R2 = 1.2 / ((16.6 - 1.2)/442k + 1.2u) = 33.2k -> on 16.6 V, off 15.1 V. EN_5V: expander pulls low = off.
PG_5V: the TPS54560B has no power-good pin - PG_5V is a pull-up placeholder so the expander input reads high; rail health comes from the INA238 (0x45)."""


# ================= Sheet 10: AUX programmable outputs (2 x LM51772) =================
def aux_block(s, n, b, x0, y0, addr_net):
    p = "A%d" % n
    L = lambda x: "%s_%s" % (p, x)
    pre, en, pg = "VOUT_AUX%d_PRE" % n, "EN_AUX%d" % n, "PG_AUX%d" % n
    s.globals |= {pre, en, pg}
    s.part("manriix:LM51772", "U%d" % (b + 1), "LM51772RHAR", x0 + 120, y0 + 45, {
        "36": "VBUS", "40": "VBUS", "37": en, "38": "+3V3", "5": "I2C_SDA", "6": "I2C_SCL", "9": addr_net, "8": "GND",
        "7": L("VCC2"), "3": "GND", "4": L("VCC2"), "12": L("RT"), "2": L("SS"), "13": L("COMP"), "14": L("VCC2"),
        "18": pre, "15": "GND", "16": L("ILC"), "10": "GND", "11": pg, "35": "NC",
        "25": L("HB1"), "24": L("HO1"), "23": L("SW1"), "27": L("LO1"), "22": L("CSA"), "21": L("CSB"),
        "31": L("HB2"), "32": L("HO2"), "33": L("SW2"), "30": L("LO2"), "20": L("ISPK"), "19": L("ISNK"),
        "1": L("VCC1"), "29": L("VCC2"), "17": "GND", "28": "GND", "41": "GND", "26": "NC", "34": "NC", "39": "NC"},
        ds=TI + "LM51772")
    R(s, "R%d" % (b + 1), "100k 1%", x0, y0, "VBUS", en)
    R(s, "R%d" % (b + 2), "10.0k 1%", x0 + 14, y0, en, "GND")
    R(s, "R%d" % (b + 3), "78.7k 1% (RT)", x0 + 28, y0, L("RT"), "GND")
    C(s, "C%d" % (b + 1), "47nF 25V (SS)", x0 + 42, y0, L("SS"), "GND")
    R(s, "R%d" % (b + 4), "7.32k (RCOMP)", x0, y0 + 28, L("COMP"), L("CZ"))
    C(s, "C%d" % (b + 2), "15nF C0G (CC1)", x0 + 14, y0 + 28, L("CZ"), "GND")
    C(s, "C%d" % (b + 3), "270pF C0G (CC2)", x0 + 28, y0 + 28, L("COMP"), "GND")
    C(s, "C%d" % (b + 4), "100nF (ILIMCOMP, check)", x0 + 42, y0 + 28, L("ILC"), "GND")
    C(s, "C%d" % (b + 5), "4.7uF 10V (VCC1)", x0, y0 + 56, L("VCC1"), "GND", fp=FP["c0805"])
    C(s, "C%d" % (b + 6), "22uF 10V (VCC2)", x0 + 14, y0 + 56, L("VCC2"), "GND", fp=FP["c1206"] if "c1206" in FP else FP["c0805"])
    R(s, "R%d" % (b + 5), "10k", x0 + 28, y0 + 56, pg, "+3V3")
    C(s, "C%d" % (b + 7), "100nF 50V", x0 + 190, y0, L("HB1"), L("SW1"), fp=FP["c0402"])  # E-03: 0402 to fit at the HB1/SW1 pins
    C(s, "C%d" % (b + 8), "100nF 50V", x0 + 204, y0, L("HB2"), L("SW2"))
    Q(s, "Q%d" % (b + 1), "CSD18540Q5B 60V LL", x0 + 190, y0 + 30, L("HO1"), "VBUS", L("SW1"))
    Q(s, "Q%d" % (b + 2), "CSD18540Q5B 60V LL", x0 + 190, y0 + 55, L("LO1"), L("SW1"), "GND")
    Q(s, "Q%d" % (b + 3), "CSD18540Q5B 60V LL", x0 + 225, y0 + 55, L("LO2"), L("SW2"), "GND")
    Q(s, "Q%d" % (b + 4), "CSD18540Q5B 60V LL", x0 + 225, y0 + 30, L("HO2"), L("ISP"), L("SW2"))
    RS(s, "R%d" % (b + 6), "4m 1% 2512 (RCS)", x0 + 255, y0 + 5, L("SW1"), L("LA"), L("CSAK"), L("CSBK"))
    R(s, "R%d" % (b + 7), "10R", x0 + 268, y0 + 5, L("CSAK"), L("CSA"))
    R(s, "R%d" % (b + 8), "10R", x0 + 281, y0 + 5, L("CSBK"), L("CSB"))
    C(s, "C%d" % (b + 9), "82pF C0G (CDIFF)", x0 + 294, y0 + 5, L("CSA"), L("CSB"))
    s.part("Device:L", "L%d" % (b + 1), "6.8uH Isat>=15A XAL1010-682", x0 + 255, y0 + 35, {"1": L("LA"), "2": L("SW2")},
           fp="Inductor_SMD:L_Coilcraft_XAL1010-XXX")
    RS(s, "R%d" % (b + 9), "10m 1% 2512 (RISNS)", x0 + 268, y0 + 35, L("ISP"), pre, L("ISPK"), L("ISNK"))
    C(s, "C%d" % (b + 10), "4.7uF 100V X7R", x0 + 255, y0 + 62, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 11), "4.7uF 100V X7R", x0 + 268, y0 + 62, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 12), "100uF 63V alu", x0 + 281, y0 + 62, "VBUS", "GND", fp=FP["cp10"], pol=True)
    C(s, "C%d" % (b + 20), "100nF 100V X7R (VIN)", x0 + 100, y0, "VBUS", "GND")  # E-06 local VIN bypass
    for i in range(3):
        C(s, "C%d" % (b + 13 + i), "10uF 50V X7R", x0 + 310 + 13 * i, y0 + 35, L("ISP") if i < 2 else pre, "GND", fp=FP["c1210"])
    C(s, "C%d" % (b + 16), "100uF 35V polymer", x0 + 349, y0 + 35, pre, "GND", fp=FP["cp10"], pol=True)


def aux():
    s = new_sheet("AUX programmable outputs (2 x LM51772)", "aux_outputs.kicad_sch", "10", 900)
    s.globals |= {"VBUS", "+3V3", "I2C_SDA", "I2C_SCL"}
    aux_block(s, 1, 900, 25, 30, "GND")
    aux_block(s, 2, 950, 25, 125, "A2_VCC2")
    s.text(NOTES_AUX, 20, 225)
    return s


NOTES_AUX = """DESIGN NOTES - AUX1 / AUX2 programmable outputs (LM51772 4-switch buck-boost, I2C). VIN 19.2-29.2 V, VOUT 3.3-24 V, up to 5 A, for future sensors/devices.
I2C: ADDR/SLOPE to GND = 0x6A (AUX1), to VCC2 = 0x6B (AUX2); SDA/SCL shared with the INA238s (0x40-0x4F, no clash). nRST from +3V3 so I2C works whenever the MCU rail is up.
FB tied to VCC2 = internal feedback: VOUT = VOUT_TARGET1 x 10 mV (1-24 V range with SEL_DIV20 = 0) -> the 24 V ceiling is native to the register setting.
Safety: power-up target/enable defaults are not trusted - each AUX output goes through an eFuse on page 8 that is OFF at power-up (OVP ~25 V); firmware sets voltage and limit, then enables.
fsw 400 kHz: RT = 1 / (32 pF x fsw) = 78.1k -> 78.7k.  L 6.8 uH: buck ripple 2.7 A pp worst case (29.2 -> 14.6 V), boost ripple 2.0 A pp (16 -> 24 V).
Peak limit 50 mV / RCS: worst boost input current 24 x 5 / (0.95 x 16) = 7.9 A + 1 A ripple/2 -> RCS = 45 mV / (8.9 A x 1.2) = 4.2 -> 4 mOhm (11.3/12.5/13.8 A). Inductor Isat >= 15 A.
Slope m = RCS / (fsw x L) x 625 = 0.92 ~ NVM default 0.875.  RISNS 10 mOhm: average current limit 0.5-7 A in 50 mA steps over I2C (set 5 A max in firmware).
CS filter RDIFF 2 x 10R, CDIFF = t_on,min / (2 pi x 20R x 10) = 85 pF -> 82 pF.  VCC1 >= 2 uF, VCC2 >= 6 uF (22 uF).  MODE to VCC2 = forced PWM.
FIRST PASS from TI's 20 V / 100 W example: RCOMP 7.32k, CC1 15 nF, CC2 270 pF, ILIMCOMP network, BIAS from VIN, DTRK tied high - all to be checked against the full datasheet / TI calculator.
FETs 60 V logic-level (TI requires >= 58 V).  Bulk: 2 x 4.7 uF 100 V + 100 uF 63 V in; out: 2 x 10 uF at the boost FET drain (hot loop, before RISNS) + 10 uF and 100 uF 35 V polymer after it."""


# ================= Sheet 8: load outputs (TPS16630 eFuses) =================
E96 = [1.00,1.02,1.05,1.07,1.10,1.13,1.15,1.18,1.21,1.24,1.27,1.30,1.33,1.37,1.40,1.43,1.47,1.50,1.54,1.58,1.62,1.65,1.69,1.74,1.78,1.82,
       1.87,1.91,1.96,2.00,2.05,2.10,2.15,2.21,2.26,2.32,2.37,2.43,2.49,2.55,2.61,2.67,2.74,2.80,2.87,2.94,3.01,3.09,3.16,3.24,3.32,3.40,
       3.48,3.57,3.65,3.74,3.83,3.92,4.02,4.12,4.22,4.32,4.42,4.53,4.64,4.75,4.87,4.99,5.11,5.23,5.36,5.49,5.62,5.76,5.90,6.04,6.19,6.34,
       6.49,6.65,6.81,6.98,7.15,7.32,7.50,7.68,7.87,8.06,8.25,8.45,8.66,8.87,9.09,9.31,9.53,9.76]
import math
def e96(v):
    d = 10 ** math.floor(math.log10(v)); m = v / d
    return min(E96, key=lambda x: abs(x - m)) * d
def fmtk(v):
    return ("%.3g" % (v / 1e3)).rstrip("0").rstrip(".") + "k" if v >= 1e3 else "%gR" % v

GROUPS = {  # source net: (UV V, OV V)
    "VBUS": (18.0, 31.0), "VOUT_12VD": (10.0, 14.0), "VOUT_12VS": (10.0, 14.0), "VOUT_5V": (4.6, 5.6),
    "VOUT_AUX1_PRE": (4.6, 25.5), "VOUT_AUX2_PRE": (4.6, 25.5)}
CHANNELS = [  # name, source, current limit A, default on?, load   (eFuse-protected ports only)
    ("24V1", "VBUS", 6.0, True, "24V-1 out (battery bus)"), ("24V2", "VBUS", 6.0, True, "24V-2 out (battery bus)"),
    ("FAN", "VOUT_12VS", 1.0, True, "Cooling fan 12 V"),
    ("AUX1", "VOUT_AUX1_PRE", 5.0, False, "AUX1 5-24 V"), ("AUX2", "VOUT_AUX2_PRE", 5.0, False, "AUX2 5-24 V")]
COMMON = [  # common (rail-direct) ports: ref, net, label   -> external fuse box per voltage
    ("J791", "VOUT_12VD", "12V-A out (12 V display rail, 10 A)"), ("J792", "VOUT_12VS", "12V-B out (12 V sensor rail, 12 A)"),
    ("J793", "VOUT_5V", "5V out (5.1 V rail, 5 A)")]
FUSE_ROWS = []


def divider(uv, ov, r3=10e3):
    rt = r3 * ov / 1.2
    r2 = e96(1.2 * rt / uv - r3)
    r1 = e96(rt - r2 - r3)
    tot = r1 + r2 + r3
    return r1, r2, r3, 1.2 * tot / (r2 + r3), 1.2 * tot / r3


def load_outputs():
    s = new_sheet("Outputs (common ports + eFuses)", "load_outputs.kicad_sch", "8", 700)
    s.size = "A2"
    s.globals |= {"+3V3"} | set(GROUPS)
    for k, (ref, net, lab) in enumerate(COMMON):
        s.part("Connector_Generic:Conn_01x02", ref, lab, 70 + k * 70, 260, {"1": "GND", "2": net},
               fp="Connector_AMASS:AMASS_XT30PW-F_1x02_P2.50mm_Horizontal")
    for i, (name, src, ilim, on, load) in enumerate(CHANNELS):
        b = 700 + i * 10
        col, row = i % 5, i // 5
        x, y = 25 + col * 112, 35 + row * 112
        en, flt, out = "SW_" + name, "FLT_" + name, "OUT_" + name
        s.globals |= {en, flt}
        uv, ov = GROUPS[src]
        r1, r2, r3, uva, ova = divider(uv, ov)
        rilim = e96(18e3 / ilim)
        n = lambda t: "%s_%s" % (name, t)
        s.part("manriix:TPS16630", "U%d" % (b + 1), "TPS16630PWPR", x + 55, y + 35, {
            "1": src, "2": src, "3": src, "6": src, "7": n("UV"), "8": n("OV"), "10": n("DVDT"), "11": n("ILIM"), "12": "GND",
            "13": en, "18": out, "19": out, "20": out, "15": flt, "16": "NC", "14": "NC", "9": "GND", "21": "GND",
            "4": src, "5": src, "17": "NC"},
            ds=TI + "TPS1663")
        R(s, "R%d" % (b + 1), fmtk(r1) + " 1%", x, y, src, n("UV"))
        R(s, "R%d" % (b + 2), fmtk(r2) + " 1%", x + 12, y, n("UV"), n("OV"))
        R(s, "R%d" % (b + 3), "10.0k 1%", x + 24, y, n("OV"), "GND")
        R(s, "R%d" % (b + 4), fmtk(rilim) + " 1% (ILIM)", x, y + 60, n("ILIM"), "GND")
        C(s, "C%d" % (b + 1), "22nF 50V (dVdT)", x + 14, y + 60, n("DVDT"), "GND")
        C(s, "C%d" % (b + 2), "100nF 50V", x + 28, y + 60, src, "GND", fp=FP["c0805"])
        R(s, "R%d" % (b + 5), "100k" + (" (default ON)" if on else " (default OFF)"), x + 42, y + 60, en, "+3V3" if on else "GND")
        s.part("Connector_Generic:Conn_01x02", "J%d" % (b + 1), load, x + 95, y + 30, {"1": "GND", "2": out},
               fp="Connector_AMASS:AMASS_XT30PW-F_1x02_P2.50mm_Horizontal")
        FUSE_ROWS.append([name, load, src, "%.1f A" % (18 / (rilim / 1e3)), fmtk(rilim), "%.1f / %.1f V" % (uva, ova),
                          "%s / %s / 10.0k" % (fmtk(r1), fmtk(r2)), "ON" if on else "OFF"])
    s.text(NOTES_EF, 25, 375, size=1.8)
    return s


NOTES_EF = """DESIGN NOTES - outputs. All output connectors are AMASS XT30PW-F (female, board mount, keyed, 15 A continuous).
COMMON PORTS (no eFuse, straight from the rail): 12V-A = 12 V display rail (10 A), 12V-B = 12 V sensor rail (12 A), 5V = 5.1 V rail (5 A),
plus 19V-1 / 19V-2 on the Jetson sheets (8 A). Each feeds an external blade-fuse box; size each device fuse for that device.
The rail converter's current limit (hiccup) and the INA238 on each rail protect and monitor the cable from the board to the fuse box.
eFuse PORTS (TPS16630, 4.5-60 V, 31 mOhm, I_OL = 18 / R_ILIM(kOhm) +/-7 %): 24V-1 / 24V-2 from the battery bus (6 A each: the bus itself
is only limited by the 32 A hot-swap, so these ports must be eFused), FAN (12 V, 1 A, ON at power-up), AUX1 / AUX2 (5-24 V, OFF until enabled).
dVdT 22 nF. UVLO/OVP divider R1-R2-R3 (R3 = 10k). MODE to GND = auto-retry. SW_<name> 100k pull-up = ON / pull-down = OFF at power-up.
FLT_<name> (open drain, active low) -> I/O expander 0x22 on page 9."""


# ================= Sheet 9: telemetry and control =================
def telemetry():
    s = new_sheet("Telemetry and control", "telemetry.kicad_sch", "9", 800)
    s.size = "A2"
    chans = [c[0] for c in CHANNELS]
    rails = ["J1", "J2", "12VD", "12VS", "5V", "AUX1", "AUX2"]
    s.globals |= {"VBUS", "+3V3", "I2C_SDA", "I2C_SCL", "BUS_PG", "VRP", "HS_SNS"} | {"SW_" + c for c in chans} | \
        {"FLT_" + c for c in chans} | {"EN_" + r for r in rails} | {"PG_" + r for r in rails} | \
        {"VOUT_%s_PRE" % r for r in ["J1", "J2", "12VD", "12VS", "5V"]} | {"VOUT_%s" % r for r in ["J1", "J2", "12VD", "12VS", "5V"]} | \
        {"%s_SNS%s" % (r, q) for r in ["IN", "J1", "J2", "12VD", "12VS", "5V"] for q in "PN"}
    # --- always-on 3.3 V (LM5164) ---
    s.part("Regulator_Switching:LM5164DDA", "U801", "LM5164DDAR", 70, 50, {"1": "GND", "2": "VBUS", "3": "3V3_EN",
           "4": "3V3_RON", "5": "3V3_FB", "6": "PG_3V3", "7": "3V3_BST", "8": "3V3_SW", "9": "GND"}, ds=TI + "LM5164")
    R(s, "R801", "100k 1%", 25, 40, "VBUS", "3V3_EN")
    R(s, "R802", "15.0k 1%", 25, 60, "3V3_EN", "GND")
    R(s, "R803", "20.5k 1% (RON)", 40, 75, "3V3_RON", "GND")
    C(s, "C801", "2.2uF 100V X7R", 25, 85, "VBUS", "GND", fp=FP["c1210"])
    C(s, "C802", "100nF 100V", 40, 95, "VBUS", "GND", fp=FP["c0805"])
    C(s, "C803", "2.2nF 50V X7R (BST, exact)", 110, 30, "3V3_BST", "3V3_SW")
    s.part("Device:L", "L801", "22uH Isat>=1A SRN6045TA", 110, 55, {"1": "3V3_SW", "2": "+3V3"}, fp="Inductor_SMD:L_Bourns_SRN6045TA")
    C(s, "C804", "22uF 10V X7R", 125, 55, "+3V3", "3V3_ESR", fp=FP["c0805"])
    R(s, "R804", "0.2R (ripple ESR)", 125, 75, "3V3_ESR", "GND")
    R(s, "R805", "100k 1%", 140, 45, "+3V3", "3V3_FB")
    R(s, "R806", "57.6k 1%", 140, 65, "3V3_FB", "GND")
    R(s, "R807", "10k", 155, 45, "PG_3V3", "+3V3")
    s.flag("+3V3", 170, 40)
    # --- USB-C to Jetson-1 + MCP2221A USB-I2C bridge ---
    s.part("Connector:USB_C_Receptacle_USB2.0_16P", "J801", "USB-C to Jetson-1 (USB 2.0)", 45, 160, {
        "A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "S1": "GND", "A4": "USB_VBUS", "B4": "USB_VBUS",
        "A9": "USB_VBUS", "B9": "USB_VBUS", "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP", "B6": "USB_DP",
        "A7": "USB_DN", "B7": "USB_DN", "A8": "NC", "B8": "NC"}, fp="Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A")
    R(s, "R808", "5.1k (CC1)", 95, 150, "USB_CC1", "GND")
    R(s, "R809", "5.1k (CC2)", 108, 150, "USB_CC2", "GND")
    s.part("manriix:USBLC6-2SC6", "U802", "USBLC6-2SC6", 110, 185, {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN",
           "4": "USB_DN", "5": "USB_VBUS", "2": "GND"})
    s.part("Interface_USB:MCP2221AxSL", "U803", "MCP2221A-I/SL", 175, 170, {"1": "+3V3", "11": "+3V3", "13": "USB_DP",
           "12": "USB_DN", "9": "I2C_SDA", "10": "I2C_SCL", "2": "EXP_INT1", "3": "EXP_INT2", "7": "EXP_INT3",
           "8": "INA_ALERT", "4": "MCP_RST", "5": "NC", "6": "NC", "14": "GND"})
    C(s, "C805", "100nF", 140, 140, "+3V3", "GND")
    C(s, "C806", "470nF (VUSB)", 150, 140, "+3V3", "GND")
    R(s, "R810", "10k", 210, 140, "MCP_RST", "+3V3")
    R(s, "R811", "2.2k (SDA pull-up)", 222, 140, "I2C_SDA", "+3V3")
    R(s, "R812", "2.2k (SCL pull-up)", 234, 140, "I2C_SCL", "+3V3")
    for i, n in enumerate(["EXP_INT1", "EXP_INT2", "EXP_INT3", "INA_ALERT"]):
        R(s, "R%d" % (813 + i), "10k", 210 + 12 * i, 205, n, "+3V3")
    s.part("Connector_Generic:Conn_01x04", "J802", "I2C ext (3V3 SDA SCL GND)", 255, 175,
           {"1": "+3V3", "2": "I2C_SDA", "3": "I2C_SCL", "4": "GND"}, fp="Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal")
    # --- TCA9535 I/O expanders ---
    exp1 = ["SW_" + c for c in chans] + ["NC"] * (16 - len(chans))   # 0x20: eFuse switches (outputs)
    exp2 = ["EN_" + r for r in rails] + ["NC"] + ["PG_" + r for r in rails] + ["BUS_PG"]   # 0x21: rail EN out, PG in
    exp3 = ["FLT_" + c for c in chans] + ["PG_3V3"] + ["NC"] * (15 - len(chans))   # 0x22: eFuse faults (inputs)
    ports = ["4", "5", "6", "7", "8", "9", "10", "11", "13", "14", "15", "16", "17", "18", "19", "20"]
    for j, (pins, addr, intn) in enumerate([(exp1, (0, 0, 0), "EXP_INT1"), (exp2, (0, 0, 1), "EXP_INT2"), (exp3, (0, 1, 0), "EXP_INT3")]):
        x = 320 + j * 85
        nets = {"24": "+3V3", "12": "GND", "22": "I2C_SCL", "23": "I2C_SDA", "1": intn,
                "3": "+3V3" if addr[0] else "GND", "2": "+3V3" if addr[1] else "GND", "21": "+3V3" if addr[2] else "GND"}
        nets.update({p: n for p, n in zip(ports, pins)})
        s.part("Interface_Expansion:TCA9535PWR", "U%d" % (804 + j), "TCA9535PWR (0x%02X)" % (0x20 + 4 * addr[0] + 2 * addr[1] + addr[2]),
               x, 70, nets)
        C(s, "C%d" % (807 + j), "100nF", x - 10, 115, "+3V3", "GND")
    # FLT pull-ups: 4 x 4-resistor arrays
    flts = ["FLT_" + c for c in chans] + ["PG_3V3_DUMMY"]
    flts = [f for f in flts if f != "PG_3V3_DUMMY"]
    rest = flts[(len(flts) // 4) * 4:]
    for k, n in enumerate(rest):                      # leftover pull-ups as single resistors (no half-used arrays)
        R(s, "R%d" % (830 + k), "10k", 330 + k * 12, 175, n, "+3V3")
    for a in range(len(flts) // 4):
        grp = flts[a * 4:(a + 1) * 4]
        nets = {}
        for i, n in enumerate(grp):
            nets[str(i + 1)] = n if n != "PG_3V3_DUMMY" else "+3V3"
            nets[str(8 - i)] = "+3V3"
        s.part("Device:R_Pack04", "RN%d" % (801 + a), "4x10k", 330 + a * 22, 150, nets, fp="Resistor_SMD:R_Array_Convex_4x0603")
    # --- INA238 current / voltage monitors ---
    inas = [("IN", "IN_SNSP", "IN_SNSN", "VBUS", ("GND", "GND"), "0x40 input 1.5 mOhm"),
            ("J1", "J1_SNSP", "J1_SNSN", "J1_SNSN", ("GND", "+3V3"), "0x41 Jetson-1 2 mOhm"),
            ("J2", "J2_SNSP", "J2_SNSN", "J2_SNSN", ("GND", "I2C_SDA"), "0x42 Jetson-2 2 mOhm"),
            ("12VD", "12VD_SNSP", "12VD_SNSN", "12VD_SNSN", ("GND", "I2C_SCL"), "0x43 12 V display 2 mOhm"),
            ("12VS", "12VS_SNSP", "12VS_SNSN", "12VS_SNSN", ("+3V3", "GND"), "0x44 12 V sensor 2 mOhm"),
            ("5V", "5V_SNSP", "5V_SNSN", "5V_SNSN", ("+3V3", "+3V3"), "0x45 5.1 V 5 mOhm")]
    for i, (tag, inp, inn, vb, (a1, a0), lab) in enumerate(inas):
        x, y = 40 + i * 62, 255
        s.part("manriix:INA238", "U%d" % (810 + i), "INA238AIDGSR " + lab.split()[0], x, y, {"10": inp, "9": inn, "8": vb,
               "1": a1, "2": a0, "6": "+3V3", "4": "I2C_SDA", "5": "I2C_SCL", "3": "INA_ALERT", "7": "GND"})
        C(s, "C%d" % (811 + i), "100nF", x + 25, y + 15, "+3V3", "GND")
    s.text(NOTES_TEL, 25, 300, size=1.8)
    return s


NOTES_TEL = """DESIGN NOTES - telemetry and control. No firmware needed on the board: Jetson-1 talks I2C directly through the MCP2221A USB-I2C bridge (Linux hid-mcp2221 driver).
Always-on +3V3: LM5164 (100 V, 1 A COT buck) from VBUS, independent of all switchable rails. RRON = VOUT x 2500 / fsw(kHz) = 3.3 x 2500 / 400 = 20.6k -> 20.5k.
 FB: VREF 1.2 V, 100k / 57.6k -> 3.28 V. L 22 uH: ripple (29.2 - 3.3) x 3.3 / (29.2 x 400k x 22u) = 0.33 A pp. Type-1 ripple: 0.2R in series with COUT -> ~65 mV at VOUT (>= 20 mV at FB).
 Load < 100 mA. CBST must be exactly 2.2 nF 50 V X7R (TI: larger damages the internal VCC regulator). Type-1 ripple: 0.33 A x 0.2R = 66 mV >= 20 mV x 3.3/1.2.\n EN 100k / 15.0k: 3.3 V comes up first (~12 V on VBUS), before every other rail.
I2C bus (400 kHz, 2.2k pull-ups): INA238 0x40-0x45 (input, J1, J2, 12VD, 12VS, 5V), TCA9535 0x20 / 0x21 / 0x22, LM51772 0x6A / 0x6B. Spare JST-GH 4-pin header for direct Jetson I2C or expansion.
TCA9535 0x20: SW_<load> eFuse switches (15). 0x21: EN_<rail> (J1, J2, 12VD, 12VS, 5V, AUX1, AUX2) + PG_<rail> + BUS_PG. 0x22: FLT_<load> (15) + PG_3V3.
 Expander pins power up as inputs (hi-Z) so the hardware pull-ups/pull-downs decide the power-up state. Firmware writes the output register first, then sets the pin as output;
 rail EN pins are only ever driven LOW (EN dividers come from VBUS).  INT1-3 and the wired-OR INA238 ALERT go to MCP2221A GP0-GP3.
USB-C (USB 2.0 only, device): CC1/CC2 5.1k to GND, USBLC6-2SC6 ESD on D+/D-. MCP2221A runs from +3V3 with VUSB tied to VDD (3.3 V operation).
INA238 shunts sit on the rail pages: 4-terminal Kelvin footprints, IN+ / IN- are the separate *_SNSP / *_SNSN nets from the shunt's sense taps."""


# ================= placeholder sheets =================
def placeholder(title, fname, page, base, what):
    s = new_sheet(title, fname, page, base)
    s.text("TO BE DESIGNED NEXT\\n" + what, 30, 40, size=2.0)
    return s


sheets = [
    input_protection(),
    jetson(1, "3", 200),
    jetson(2, "4", 300),
    rail12("12VD", "12 V display rail (LM5145)", "rail_12v_display.kicad_sch", "5", 400, 10, "102R",
           "2 x ViewSonic VA3209 (4 A each)"),
    rail12("12VS", "12 V sensor rail (LM5145)", "rail_12v_sensor.kicad_sch", "6", 500, 12, "121R",
           "ZED Link Quad 3 A, Unitree L1 2 A, USB3 hub 3 A, router 2 A, fans 1 A"),
    rail5(),
    load_outputs(),
    telemetry(),
    aux(),
]

# ================= root sheet =================
root = k.Sheet("Manriix AMR power distribution board", "manriix-power.kicad_sch", "1", sheet_uuid=ROOT, root_uuid=ROOT)
x0, y0 = 30, 40
for i, s in enumerate(sheets):
    x = x0 + (i % 4) * 95
    y = y0 + (i // 4) * 70
    root.raw('''(sheet (at %.2f %.2f) (size 80 45) (fields_autoplaced)
    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))
    (uuid %s)
    (property "Sheetname" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
    (property "Sheetfile" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left top)))
    (instances (project "%s" (path "/%s" (page "%s"))))
  )''' % (x, y, s.uuid, s.title, x, y - 0.7, s.fname, x, y + 45.6, k.PROJECT, ROOT, s.page))
root.text("""Manriix AMR power board - rev A draft (2026-12-01)
Input: 30 A logic trunk from the 24 V busbar (8S LiFePO4, 20-29.2 V). Motor current (ZLAC, AK70) stays on busbars, not on this PCB.
Chain: M5 lugs -> TVS -> LM74700 reverse protection -> LM5069 hot-swap (32 A min limit, UV 19.2 V / OV 32 V) -> VBUS
VBUS -> 2 x LM5177 19 V/8 A buck-boost (Jetsons) | LM5145 12 V/10 A (displays) + 12 V/12 A (sensors) | TPS54560B 5.1 V/5 A\nAUX1/AUX2: 2 x LM51772 programmable 5-24 V (I2C), plus one spare switched 24 V output
Every load on a switchable TPS1663 eFuse; INA238 on every rail; MCU reports to Jetson-1 over USB.
Board: 6 layers, 2 oz outer copper, 1.6 mm (JLCPCB assembly).""", 30, 255)
root.raw('(sheet_instances (path "/" (page "1")))')

for s in sheets:
    open(os.path.join(OUT, s.fname), "w").write(s.render())
_syms = [v[0] for kk, v in LIBS.items() if kk.startswith("manriix:")]
open(os.path.join(OUT, "manriix.kicad_sym"), "w").write("(kicad_symbol_lib (version 20220914) (generator manriix_gen)\n  " +
    "\n  ".join(b.replace('(symbol "manriix:', '(symbol "', 1) for b in _syms) + "\n)\n")
open(os.path.join(OUT, "sym-lib-table"), "w").write('(sym_lib_table\n  (version 7)\n  (lib (name "manriix")(type "KiCad")(uri "${KIPRJMOD}/manriix.kicad_sym")(options "")(descr "Manriix power PCB custom symbols"))\n)\n')
open(os.path.join(OUT, root.fname), "w").write(root.render())
print("written", [s.fname for s in sheets])
json.dump(FUSE_ROWS, open("/tmp/fuserows.json", "w"))
