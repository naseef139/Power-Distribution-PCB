"""Loss / temperature estimates + cooling and input-wiring figures for the guide."""
import json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
from PIL import Image
import matplotlib.font_manager as fm
for f in ["Barlow-Regular", "Barlow-Medium", "Barlow-SemiBold", "Barlow-Bold"]: fm.fontManager.addfont("/tmp/fonts/%s.ttf" % f)
INK, INK2, BG = "#14213d", "#55607a", "#f7f8f5"
TEAL, AMBER, INDIGO, SLATE, RED = "#0f766e", "#c2780a", "#4f46e5", "#64748b", "#b91c1c"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "font.family": "Barlow", "font.size": 9,
                     "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
OUT = "/tmp/doc/"
VBAT = 25.6
# ---------------------------------------------------------------- losses
# (name, Vout, I_typ, I_peak, eff_typ, eff_peak, block centre on board (mm), block area mm2)
CONV = [("Jetson-1 19 V (LM5177)", 19.0, 4.0, 7.0, 0.96, 0.955, (69, 36), 50 * 72),
        ("Jetson-2 19 V (LM5177)", 19.0, 4.0, 7.0, 0.96, 0.955, (119, 36), 50 * 72),
        ("12 V display (LM5145)", 12.0, 5.0, 8.0, 0.96, 0.95, (163, 27), 38 * 54),
        ("12 V sensor (LM5145)", 12.0, 7.0, 11.0, 0.955, 0.945, (163, 84), 38 * 60),
        ("5.1 V (TPS54560B)", 5.1, 2.0, 3.5, 0.90, 0.88, (163, 135), 38 * 42),
        ("AUX-1 (LM51772, 12 V)", 12.0, 0.0, 3.0, 0.95, 0.95, (69, 94), 50 * 44),
        ("AUX-2 (LM51772, 12 V)", 12.0, 0.0, 3.0, 0.95, 0.95, (119, 94), 50 * 44)]
EFUSE_RON = 0.031           # TPS1663x integrated FET
EF_TYP = [0.6, 0.3, 0.2, 0, 0]          # 24V1, 24V2, FAN, AUX1, AUX2
EF_PK = [6, 6, 0.5, 3, 3]
DIRECT24_TYP, DIRECT24_PK = 0.9, 12.0     # through the two 24 V eFuse ports
rows = []; tot = {"typ": 0, "pk": 0}; pout = {"typ": 0, "pk": 0}
for n, v, it, ip, et, ep, c, a in CONV:
    lt = v * it * (1 / et - 1); lp = v * ip * (1 / ep - 1)
    rows.append([n, "%.0f / %.0f W" % (v * it, v * ip), "%.1f W" % lt, "%.1f W" % lp, c, lt, lp, a])
    tot["typ"] += lt; tot["pk"] += lp; pout["typ"] += v * it; pout["pk"] += v * ip
pout["typ"] += 24 * DIRECT24_TYP; pout["pk"] += 24 * DIRECT24_PK
ef_t = sum(i * i * EFUSE_RON for i in EF_TYP); ef_p = sum(i * i * EFUSE_RON for i in EF_PK)
rows.append(["5 eFuses (TPS16630, 31 mOhm each)", "-", "%.1f W" % ef_t, "%.1f W" % ef_p, (94, 128), ef_t, ef_p, 100 * 40])
tot["typ"] += ef_t; tot["pk"] += ef_p
iin_t = (pout["typ"] + tot["typ"]) / VBAT; iin_p = min((pout["pk"] + tot["pk"]) / VBAT, 30.0)
R_PATH = 0.0018 * 1.4 + 0.0020 * 1.4 + 0.0015 + 0.0010      # reverse FET + hot-swap FET (hot) + shunt + copper/lugs
in_t = iin_t ** 2 * R_PATH; in_p = iin_p ** 2 * R_PATH
rows.insert(0, ["Input path (2 FETs, shunt, lugs)", "%.0f A / %.0f A in" % (iin_t, iin_p), "%.1f W" % in_t, "%.1f W" % in_p, (24, 36), in_t, in_p, 44 * 80])
tot["typ"] += in_t; tot["pk"] += in_p
A1 = 0.220 * 0.156
def rise(P, h_top, h_bot): return P / (A1 * (h_top + h_bot))
temp = {"nat_typ": rise(tot["typ"], 9, 6), "nat_pk": rise(tot["pk"], 9, 6), "fan_typ": rise(tot["typ"], 35, 8), "fan_pk": rise(tot["pk"], 35, 8)}
cfm = tot["pk"] / (1.2 * 1005 * 10) * 2118.88      # airflow for a 10 C air temperature rise
res = {"rows": [r[:4] for r in rows], "tot_typ": tot["typ"], "tot_pk": tot["pk"], "pout_typ": pout["typ"], "pout_pk": pout["pk"],
       "iin_typ": iin_t, "iin_pk": iin_p, "temp": temp, "cfm": cfm}
json.dump(res, open("/tmp/thermal.json", "w"), indent=1)
print(json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in res.items() if k != "rows"}, indent=1))
for r in rows: print(r[:4])

# ---------------------------------------------------------------- loss map on the board render
im = Image.open(OUT + "pcb_top.png"); w, h = im.size; ppm = 11; off = ppm * 3
fig, ax = plt.subplots(figsize=(10, 7.2)); ax.imshow(im); ax.axis("off")
for n, out_, lt, lp, c, ltv, lpv, a in rows:
    x, y = off + c[0] * ppm, off + c[1] * ppm
    r = math.sqrt(lpv) * 38
    ax.add_patch(Circle((x, y), r, fc=(0.86, 0.15, 0.15, 0.30), ec=RED, lw=1.6))
    ax.add_patch(Circle((x, y), math.sqrt(max(ltv, 0.01)) * 38, fc=(0.95, 0.55, 0.1, 0.45), ec=AMBER, lw=1.0))
    ax.text(x, y, "%s\n%.1f / %.1f W" % (n.split(" (")[0], ltv, lpv), ha="center", va="center", fontsize=8.2, color="white", weight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc=(0.08, 0.13, 0.24, 0.82), ec="none"))
# fan footprint
fx, fy = off + 113 * ppm, off + 63 * ppm
ax.add_patch(Rectangle((fx - 60 * ppm, fy - 60 * ppm), 120 * ppm, 120 * ppm, fc="none", ec=TEAL, lw=2.4, ls=(0, (6, 4))))
ax.text(fx, fy + 60 * ppm - 14, "120 mm fan footprint (fan 28 mm above the board, blowing down)", ha="center", va="bottom", fontsize=9, color=TEAL, weight="bold", bbox=dict(boxstyle="round,pad=0.2", fc=(1, 1, 1, 0.85), ec="none"))
ax.set_title("Estimated losses: typical / peak (circle area ~ loss; orange = typical, red = peak)", fontsize=10, color=INK, loc="left")
fig.savefig(OUT + "thermal_map.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- harness diagram
fig, ax = plt.subplots(figsize=(10.5, 4.2)); ax.set_xlim(0, 105); ax.set_ylim(0, 42); ax.axis("off")
def blk(x, y, w_, h_, t, s, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w_, h_, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec=ec, lw=1))
    ax.text(x + w_ / 2, y + h_ * 0.64, t, ha="center", va="center", fontsize=9.3, weight="bold", color=INK)
    ax.text(x + w_ / 2, y + h_ * 0.30, s, ha="center", va="center", fontsize=7.3, color=INK2)
items = [(1, "Battery", "8S LiFePO4 25.6 V\n120 Ah", "#e6e9ee", SLATE), (15, "JK BMS", "P+ / P- output", "#e6e9ee", SLATE),
         (29, "Fuse 30 A", "MIDI / ANL, within\n150 mm of the BMS", "#fbe8c8", AMBER),
         (43, "Main switch", "E-stop / isolator,\nDC-rated >= 40 A", "#fbe8c8", AMBER),
         (57, "XT90 plug", "female (shrouded) on\nthe battery side", "#dff2ef", TEAL),
         (71, "Cable 6 mm2", "10 AWG silicone pair\n<= 1 m, twisted", "#dff2ef", TEAL),
         (85, "Power PCB", "M5 ring lugs on\nJ101 (+) / J102 (-)", "#e5e4fb", INDIGO)]
for x, t, s, fc, ec in items:
    blk(x, 22, 12.5, 13, t, s, fc, ec)
for x in (13.5, 27.5, 41.5, 55.5, 69.5, 83.5):
    ax.annotate("", xy=(x + 1.4, 28.5), xytext=(x, 28.5), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))
blk(57, 3, 26, 12, "Cooling fan 120 mm, 12 V", "plugs into the FAN XT30 port (switched by the\nboard: SW_FAN, fault on FLT_FAN)", "#e5e4fb", INDIGO)
ax.annotate("", xy=(83.3, 9), xytext=(91, 21.5), arrowprops=dict(arrowstyle="-|>", color=INDIGO, lw=1.3, connectionstyle="arc3,rad=-0.2"))
ax.text(1, 14, "Keep the + and - wires together (low loop inductance, less EMI).\nFix the cable to the chassis within 50 mm of the board so it cannot twist the lugs.\nThe board's own reverse-polarity FET is a backup only: XT90 keying is the first defence.",
        fontsize=8, color=INK2, va="top")
ax.text(1, 40, "Battery to board: recommended harness", fontsize=11, weight="bold", color=INK)
fig.savefig(OUT + "harness.png", dpi=160, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- bolt stack cross-section
fig, ax = plt.subplots(figsize=(8.6, 4.6)); ax.set_xlim(-30, 56); ax.set_ylim(-14, 26); ax.set_aspect("equal"); ax.axis("off")
def rect(x, y, w_, h_, fc, ec="#333333", lw=0.8): ax.add_patch(Rectangle((x, y), w_, h_, fc=fc, ec=ec, lw=lw))
rect(-28, -0.8, 50, 1.6, "#2f6b4f")                                      # PCB 1.6 mm
rect(-7, 0.8, 14, 0.07 * 4, "#c8873a", lw=0); rect(-7, -0.8 - 0.28, 14, 0.28, "#c8873a", lw=0)   # VBAT+ copper disk both sides
rect(-2.65, -0.8, 5.3, 1.6, "#f7f8f5", lw=0)                              # plated hole
rect(-2.65, -0.8, 0.25, 1.6, "#c8873a", lw=0); rect(2.4, -0.8, 0.25, 1.6, "#c8873a", lw=0)
rect(-4.6, 1.1, 9.2 + 10, 1.4, "#b87333")                                  # ring lug (copper) + barrel to the right
rect(14.6, 0.6, 9, 2.4, "#b87333"); rect(23.6, 1.0, 10, 1.6, "#cc2222", lw=0.5)
rect(-4, 2.5, 8, 3.5, "#9aa0a6")                                            # bolt head
rect(-2.5, -9.5, 5, 12.0, "#bfc4c9")                                        # bolt shank
rect(-5, -2.0, 10, 1.0, "#d0d4d8")                                          # flat washer
rect(-4.4, -3.2, 8.8, 1.2, "#8f959c")                                       # spring washer
rect(-4, -7.2, 8, 4.0, "#9aa0a6")                                           # nut
lab = [(6, 4.8, "M5 x 12 bolt (A2 stainless or 8.8 zinc), 2.0-2.5 N m", 26, 20),
       (10, 1.8, "Ring lug M5, 6 mm2 (crimped + heat-shrink)", 26, 15.5),
       (24, 1.8, "6 mm2 / 10 AWG wire", 37, 11),
       (12, 0.0, "PCB 1.6 mm, 7 mm VBAT+ copper disk both sides", 26, 6.5),
       (5, -1.5, "Flat washer (DIN 125, 10 mm OD)", 26, 1.0),
       (4.4, -2.6, "Spring washer (DIN 127)", 26, -3.5),
       (4, -5.2, "M5 nut (or a press-fit / weld nut)", 26, -8)]
for x, y, t, tx, ty in lab:
    ax.annotate(t, xy=(x, y), xytext=(tx, ty), fontsize=8, color=INK, va="center",
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
ax.text(-28, 24, "Battery lug stack (J101 VBAT+, same for J102 VBAT-)", fontsize=11, weight="bold", color=INK)
ax.text(-28, -12.5, "Only VBAT+ copper is within 7 mm of J101 on both sides, so the lug, washer or nut cannot bridge to GND even if the solder mask is scratched.",
        fontsize=7.5, color=INK2)
fig.savefig(OUT + "lug_stack.png", dpi=170, bbox_inches="tight"); plt.close(fig)
print("figures done")

# ---------------------------------------------------------------- MOSFET junction temperatures (estimate)
T_AMB = 40.0
def fet(name, part, pkg, p_typ, p_pk, rja_nofan, rja_fan):
    return [name, part + " (" + pkg + ")", "%.2f / %.2f W" % (p_typ, p_pk), "%.0f C" % (T_AMB + p_typ * rja_nofan),
            "%.0f C" % (T_AMB + p_pk * rja_nofan), "%.0f C" % (T_AMB + p_pk * rja_fan)]
def hs(v, i, rds, d, fsw, tsw=20e-9): return i * i * rds * d + 0.5 * v * i * tsw * fsw
FETS = [
    fet("Q101 reverse-polarity", "CSD18540Q5B", "SON 5x6", 14 ** 2 * 0.0018 * 1.4, 30 ** 2 * 0.0018 * 1.4, 40, 32),
    fet("Q102 hot-swap", "CSD19536KTT", "D2PAK", 14 ** 2 * 0.0024 * 1.3, 30 ** 2 * 0.0024 * 1.3, 35, 28),
    fet("Q201/Q301 Jetson buck high-side", "BSC028N06LS3", "SuperSO8", hs(24, 4, 0.0049, 0.79, 250e3), hs(24, 8, 0.0049, 0.79, 250e3), 40, 25),
    fet("Q204/Q304 Jetson boost high-side (on)", "BSC028N06LS3", "SuperSO8", 16 * 0.0049, 64 * 0.0049, 40, 25),
    fet("Q501 12 V sensor high-side", "BSC028N06LS3", "SuperSO8", hs(24, 7, 0.0039, 0.5, 300e3), hs(24, 12, 0.0039, 0.5, 300e3), 40, 25),
    fet("Q502 12 V sensor low-side", "BSC028N06LS3", "SuperSO8", 49 * 0.0039 * 0.5 + 0.04, 144 * 0.0039 * 0.5 + 0.1, 40, 25),
    fet("Q401 12 V display high-side", "BSC028N06LS3", "SuperSO8", hs(24, 5, 0.0039, 0.5, 300e3), hs(24, 10, 0.0039, 0.5, 300e3), 40, 25)]
res["fets"] = FETS; res["t_amb"] = T_AMB
json.dump(res, open("/tmp/thermal.json", "w"), indent=1)
for f in FETS: print(f)
