import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = "/tmp/doc/"
INK, INK2 = "#14213d", "#55607a"
BLUE, ORANGE = "#0f766e", "#c2780a"
import matplotlib.font_manager as fm
for f in ["Barlow-Regular","Barlow-Medium","Barlow-SemiBold","Barlow-Bold"]: fm.fontManager.addfont("/tmp/fonts/%s.ttf"%f)
BG="#f7f8f5"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "font.family": "Barlow", "font.size": 9, "axes.edgecolor": "#bbbbbb",
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def box(ax, x, y, w, h, title, sub, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec=ec, lw=0.8))
    ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center", fontsize=9.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=7.5, color=INK2)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#888888", lw=0.9))


# ---------- block diagram ----------
fig, ax = plt.subplots(figsize=(10, 6.2))
ax.set_xlim(0, 100); ax.set_ylim(0, 62); ax.axis("off")
G, GE = "#e6e9ee", "#64748b"
CO, COE = "#fbe8c8", "#b45309"
PU, PUE = "#d5ece9", "#0f766e"
TE, TEE = "#e0e4f5", "#3949ab"
box(ax, 2, 52, 22, 8, "24 V busbar", "30 A logic fuse, 4 mm2", G, GE)
box(ax, 30, 52, 40, 8, "Input protection (page 2)", "TVS SMDJ33CA | LM74700 reverse | LM5069-2 hot-swap", CO, COE)
box(ax, 76, 52, 22, 8, "Telemetry (page 9)", "USB-I2C bridge, INA238 x6, I/O exp. x3", TE, TEE)
arrow(ax, 24, 56, 30, 56)
box(ax, 2, 38, 96, 7, "Protected VBUS  20 - 29.2 V  (32 A min limit, UV 19.2 V, OV 32 V)", "", G, GE)
arrow(ax, 50, 52, 50, 45)
rails = [("Jetson-1 19 V", "LM5177 buck-boost\n8 A  (p.3)"), ("Jetson-2 19 V", "LM5177 buck-boost\n8 A  (p.4)"),
         ("12 V display", "LM5145 buck\n10 A  (p.5)"), ("12 V sensor", "LM5145 buck\n12 A  (p.6)"), ("5.1 V", "TPS54560B\n5 A  (p.7)")]
for i, (t, s) in enumerate(rails):
    x = 2 + i * 19.4
    box(ax, x, 21, 17.4, 11, t, s, PU, PUE)
    arrow(ax, x + 8.7, 38, x + 8.7, 32)
    arrow(ax, x + 8.7, 21, x + 8.7, 15)
box(ax, 2, 6, 96, 9, "Outputs (page 8): XT30 sockets -> external fuse boxes", "19V-1, 19V-2 (Jetsons) | 12V-A, 12V-B, 5V common ports | 24V-1, 24V-2, FAN, AUX-1, AUX-2 on eFuses (AUX 5-24 V over I2C)", TE, TEE)
ax.text(2, 1.5, "Colours: amber = protection, teal = converters, indigo = monitoring / switched outputs, slate = buses.", fontsize=7.5, color=INK2)
fig.savefig(OUT + "block.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------- load vs capacity ----------
rails = ["Jetson-1 19 V", "Jetson-2 19 V", "12 V display", "12 V sensor", "5.1 V"]
peak = [7, 7, 8, 11, 3.5]
cap = [8, 8, 10, 12, 5]
fig, ax = plt.subplots(figsize=(8, 3.2))
y = range(len(rails))[::-1]
ax.barh(list(y), peak, height=0.5, color=BLUE, label="Planned peak load (A)")
for yi, c in zip(y, cap):
    ax.plot([c, c], [yi - 0.32, yi + 0.32], color=ORANGE, lw=2.2)
ax.plot([], [], color=ORANGE, lw=2.2, label="Converter design current (A)")
for yi, p, c in zip(y, peak, cap):
    ax.text(max(p, c) + 0.25, yi, "%g / %g A" % (p, c), va="center", fontsize=8, color=INK)
ax.set_yticks(list(y)); ax.set_yticklabels(rails)
ax.set_xlim(0, 14); ax.set_xlabel("Current (A)")
ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(loc="lower right", frameon=False, fontsize=8)
fig.text(0.02, -0.10, "12 V sensor: 11 A is the sum of its fuse ratings (realistic running load ~7 A); converter sized for 12 A.", fontsize=7.5, color=INK2)
fig.savefig(OUT + "budget.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------- stackup ----------
fig, ax = plt.subplots(figsize=(8, 2.8)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 30)
layers = [("F.Cu  - 2 oz - parts, power pours, signals", 1.4, "#c8873a"), ("Prepreg", 1.6, "#dfe8c8"),
          ("In1.Cu - 1 oz - solid GND plane", 1.0, "#c8873a"), ("Core", 3.2, "#e8efd6"),
          ("In2.Cu - 1 oz - signals", 1.0, "#c8873a"), ("Prepreg", 1.6, "#dfe8c8"),
          ("In3.Cu - 1 oz - signals", 1.0, "#c8873a"), ("Core", 3.2, "#e8efd6"),
          ("In4.Cu - 1 oz - solid VBUS plane (24 V bus)", 1.0, "#c8873a"), ("Prepreg", 1.6, "#dfe8c8"),
          ("B.Cu  - 2 oz - signals, GND pour, thermal spreading", 1.4, "#c8873a")]
yy = 27
for name, h, c in layers:
    yy -= h + 0.6
    ax.add_patch(Rectangle((5, yy), 40, h, fc=c, ec="none"))
    ax.text(48, yy + h / 2, name, va="center", fontsize=8.5, color=INK)
ax.text(5, 1, "6-layer, 1.6 mm, ENIG. Matches the Board Setup in manriix-power.kicad_pcb.", fontsize=7.5, color=INK2)
fig.savefig(OUT + "stackup.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ---------- proposed floorplan ----------
fig, ax = plt.subplots(figsize=(9, 5.4)); ax.set_xlim(-5, 165); ax.set_ylim(-8, 105); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 160, 100, fc="#ffffff", ec=INK, lw=1))
zones = [(2, 62, 34, 36, "Input\nM5 lugs, TVS,\nLM74700, LM5069", CO, COE),
         (40, 62, 56, 36, "Jetson-1 19 V\nLM5177 + 4 FETs\n+ 6.8 uH", PU, PUE),
         (100, 62, 58, 36, "Jetson-2 19 V\nLM5177 + 4 FETs\n+ 6.8 uH", PU, PUE),
         (2, 22, 34, 36, "Telemetry\nMCU, USB,\nINA238 bus", TE, TEE),
         (40, 22, 38, 36, "12 V display\nLM5145", PU, PUE), (82, 22, 38, 36, "12 V sensor\nLM5145", PU, PUE),
         (124, 22, 34, 36, "5.1 V\nTPS54560B", PU, PUE),
         (2, 2, 156, 16, "Output edge: eFuses + pluggable terminals (one per load), labelled on silkscreen", TE, TEE)]
for x, y0, w, h, t, fc, ec in zones:
    ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0,rounding_size=2", fc=fc, ec=ec, lw=0.8))
    ax.text(x + w / 2, y0 + h / 2, t, ha="center", va="center", fontsize=8, color=INK)
ax.text(0, -6, "PROPOSAL ~160 x 100 mm (not routed yet). Power flows top-left -> right -> bottom edge; bottom side = aluminium plate contact.", fontsize=7.5, color=INK2)
fig.savefig(OUT + "floorplan.png", dpi=170, bbox_inches="tight"); plt.close(fig)
print("figs ok")
