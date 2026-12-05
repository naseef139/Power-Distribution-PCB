"""Power-stage floorplan v4: tight half-bridge cells, short hot loops, Kelvin shunts, and the
pre-drawn power copper (zones) that the autorouter must route around.

Coordinates are board mm (0..196 x 0..156).  Half-bridge cell ("C" arrangement):
  LS FET rot 270 (source pins up = GND, drain tab down = SW), HS FET rot 90 (drain tab up = VIN,
  source pins down = SW), 6.5 mm apart.  Input ceramics sit directly above, GND pad over the LS
  source pins, VIN pad over the HS drain tab, so the loop is cap -> HS -> SW -> LS -> cap (~10 mm).
"""

A = {}      # ref -> (x, y, rot)
Z = []      # (net, layer, (x0, y0, x1, y1), prio)   layer: 'F' / 'B'
KEEP = []   # rectangles the greedy placer must leave free for power copper


def rect(net, r, prio=10, layers="F"):
    for l in layers:
        Z.append((net, l, r, prio))
    KEEP.append(r)


def keep(r):
    KEEP.append(r)


def caps(refs, x, ys, rot=180):
    for r, y in zip(refs, ys):
        A[r] = (x, y, rot)


# ------------------------------------------------------------------ input chain
A.update({"J101": (10, 16, 0), "J102": (10, 38, 0), "D101": (10, 27, 270),
          "Q101": (20.5, 16, 0), "U101": (19.5, 24.0, 0),
          "R102": (29.5, 13.0, 0), "R101": (29.5, 18.6, 0),
          "Q102": (37.5, 29, 90), "U102": (25.0, 30.0, 0),
          "C105": (32.5, 57, 180), "C106": (32.5, 68.5, 180)})
rect("/Input protection/VBAT_IN", (3.0, 8.0, 16.2, 24.6), 30, "FB")
rect("/Input protection/VBAT_IN", (3.0, 8.0, 18.6, 17.25), 30, "FB")
rect("VRP", (18.9, 10.0, 27.0, 21.0), 30, "FB")
keep((26.6, 20.4, 32.4, 23.6))
rect("HS_SNS", (32.0, 10.0, 43.6, 32.6), 30, "FB")
rect("VBUS", (38.6, 33.6, 43.6, 74.0), 30, "FB")
rect("VBUS", (30.0, 46.5, 43.6, 50.5), 30, "FB")

# ------------------------------------------------------------------ Jetson 4-switch buck-boost cells
J = {2: ("/Jetson-1 19 V buck-boost (LM5177)/J1_", "VOUT_J1_PRE", "VOUT_J1"),
     3: ("/Jetson-2 19 V buck-boost (LM5177)/J2_", "VOUT_J2_PRE", "VOUT_J2")}
for n, b in ((2, 44), (3, 94)):
    loc, pre, out = J[n]
    X = lambda u: b + u
    A.update({"J%d01" % n: (X(22.5), 8.6, 0),
              "L%d01" % n: (X(26.5), 27, 0),
              "Q%d01" % n: (X(12.5), 36, 90), "Q%d02" % n: (X(6), 36, 270),
              "Q%d04" % n: (X(43.8), 36, 90), "Q%d03" % n: (X(37.3), 36, 270),
              "R%d10" % n: (X(18.5), 41.8, 0),
              "R%d11" % n: (X(30), 14.0, 180),
              "C%d11" % n: (X(9), 13.4, 180), "C%d16" % n: (X(43.5), 11.6, 90),
              "U%d01" % n: (X(25), 54, 90)})
    caps(["C%d%02d" % (n, i) for i in (7, 8, 9, 10)], X(9.25), (30.4, 27.1, 23.8, 20.5))
    caps(["C%d%02d" % (n, i) for i in (12, 13, 14, 15)], X(40.55), (30.4, 27.1, 23.8, 20.5))
    rect("VBUS", (X(9.6), 9.0, X(17.6), 34.8))
    rect("GND", (X(0.6), 9.0, X(9.2), 34.6), 5)
    rect(loc + "SW1", (X(2.5), 38.3, X(13.7), 44.0))
    rect(loc + "SW1", (X(2.5), 40.0, X(15.9), 44.0))
    rect(loc + "SW1", (X(2.5), 34.9, X(9.4), 44.0))
    rect(loc + "LA", (X(21.2), 20.0, X(23.8), 44.0))
    rect(loc + "SW2", (X(30.2), 38.3, X(45.0), 44.0))
    rect(loc + "SW2", (X(30.2), 20.0, X(34.2), 44.0))
    rect(loc + "SW2", (X(34.6), 34.9, X(40.0), 44.0))
    rect(pre, (X(40.8), 11.5, X(48.6), 34.8))
    rect(pre, (X(32.6), 12.0, X(48.6), 17.6))
    rect("GND", (X(36.1), 18.6, X(40.1), 34.6), 5)
    rect(out, (X(19.5), 6.5, X(27.4), 16.6), 20, "FB")
    keep((X(15.6), 43.3, X(21.4), 46.6))

# ------------------------------------------------------------------ AUX 4-switch buck-boost cells (LM51772)
for pre_ref, b, auxn in (("90", 44, 1), ("95", 94, 2)):
    loc = "/AUX programmable outputs (2 x LM51772)/A%d_" % auxn
    pre = "VOUT_AUX%d_PRE" % auxn
    X = lambda u: b + u
    base = 900 if pre_ref == "90" else 950
    r = lambda k: "R%d" % (base + k)
    c = lambda k: "C%d" % (base + k)
    q = lambda k: ("Q%s%d" % (pre_ref, k))
    A.update({"L%s1" % pre_ref: (X(25), 83, 0),
              q(1): (X(12.5), 90, 90), q(2): (X(6), 90, 270),
              q(4): (X(40), 90, 90), q(3): (X(33.5), 90, 270),
              r(6): (X(18.5), 96, 0), r(9): (X(45.5), 102, 270),
              c(16): (X(37.5), 110.6, 180),
              "U%s1" % pre_ref: (X(26), 105, 0)})
    caps([c(10), c(11)], X(9.25), (84.4, 81.1))
    caps([c(13), c(14)], X(36.75), (84.4, 81.1))
    rect("VBUS", (X(9.6), 77.0, X(17.6), 88.8))
    rect("GND", (X(0.6), 77.0, X(9.2), 88.6), 5)
    rect(loc + "SW1", (X(2.5), 93.7, X(15.9), 98.0))
    rect(loc + "SW1", (X(2.5), 88.9, X(9.4), 98.0))
    rect(loc + "LA", (X(21.2), 78.0, X(23.2), 98.0))
    rect(loc + "SW2", (X(26.7), 93.7, X(42.6), 98.0))
    rect(loc + "SW2", (X(26.7), 78.0, X(30.0), 98.0))
    rect(loc + "SW2", (X(30.4), 88.9, X(36.2), 98.0))
    rect(loc + "ISP", (X(37.5), 80.5, X(48.6), 91.2))
    rect(loc + "ISP", (X(43.4), 80.5, X(48.6), 99.4))
    rect("GND", (X(32.4), 77.0, X(36.3), 88.6), 5)
    rect(pre, (X(43.4), 104.8, X(48.6), 115.5))
    keep((X(15.6), 97.5, X(21.4), 100.8)); keep((X(41.0), 99.0, X(43.4), 105.0))

# ------------------------------------------------------------------ 12 V buck cells (LM5145)
for n, dy, jref in ((4, 0, "J791"), (5, 57, "J792")):
    tag = "12VD" if n == 4 else "12VS"
    loc = ("/12 V display rail (LM5145)/" if n == 4 else "/12 V sensor rail (LM5145)/") + tag + "_"
    pre = "VOUT_%s_PRE" % tag
    X = lambda u: 144 + u
    Y = lambda v: v + dy
    A.update({"Q%d02" % n: (X(6), Y(30), 270), "Q%d01" % n: (X(12.5), Y(30), 90),
              "L%d01" % n: (X(17), Y(45), 0), "U%d01" % n: (X(5), Y(45), 0),
              "C%d12" % n: (X(9), Y(7.4), 180),
              "C%d17" % n: (X(30.5), Y(16.7), 0), "C%d18" % n: (X(30.5), Y(5.6), 0),
              "R%d10" % n: (X(36.5), Y(24.5), 0)})
    caps(["C%d%02d" % (n, i) for i in (8, 9, 10, 11)], X(9.25), (Y(24.4), Y(21.1), Y(17.8), Y(14.5)))
    caps(["C%d%02d" % (n, i) for i in (13, 14, 15, 16)], X(30), (Y(36.2), Y(39.5), Y(42.8), Y(46.1)), rot=0)
    rect("VBUS", (X(9.6), Y(3.0), X(17.6), Y(28.8)))
    rect("GND", (X(0.6), Y(3.0), X(9.2), Y(26.0)), 5)
    rect("GND", (X(5.0), Y(26.0), X(9.2), Y(28.6)), 5)
    rect(loc + "SW", (X(2.5), Y(32.3), X(13.7), Y(37.8)))
    rect(loc + "SW", (X(2.5), Y(34.0), X(15.0), Y(37.8)))
    rect(loc + "SW", (X(2.5), Y(28.9), X(9.4), Y(37.8)))
    rect(loc + "SW", (X(9.6), Y(32.9), X(13.8), Y(52.0)))
    rect(pre, (X(20.4), Y(22.0), X(34.0), Y(53.0)))
    rect("VOUT_" + tag, (X(39.1), Y(21.5), X(46.0), Y(27.3)), 20)
    rect(pre, (X(20.4), Y(1.0), X(28.4), Y(22.0)))
    rect("GND", (X(32.6), Y(1.0), X(37.2), Y(21.0)), 5)
    keep((X(33.6), Y(26.0), X(39.4), Y(29.4)))

# ------------------------------------------------------------------ 5.1 V (TPS54560B, integrated HS switch)
A.update({"U601": (152, 131, 0), "D602": (159.2, 131.5, 270), "L601": (167.2, 128, 0)})
caps(["C604", "C605", "C606", "C607"], 150.6, (126.4, 123.1, 119.8, 116.5), rot=0)
rect("/5.1 V rail (TPS54560B)/5V_SW", (154.0, 126.0, 164.5, 129.6))
keep((175.6, 133.9, 181.4, 137.2))

# ------------------------------------------------------------------ eFuse slots (bottom edge): IN copper at pins 1-5, OUT copper from pins 17/18 to the XT30
SLOTS = {"24V1": 44, "AUX1": 64, "24V2": 84, "AUX2": 104, "FAN": 124}
OUTN = "/Outputs (common ports + eFuses)/OUT_"
for ch, x0 in SLOTS.items():
    U = x0 + 10
    rect(OUTN + ch, (U + 1.55, 123.0, U + 7.6, 125.4), 15)       # pins 17/18 -> right, leaves pins 13-16 free to escape
    rect(OUTN + ch, (U + 5.0, 123.0, U + 7.6, 149.2), 15)       # down the slot, clear of the pin column
    rect(OUTN + ch, (U + 0.9, 144.6, U + 7.6, 149.2), 15)       # into XT30 pin 1
    if ch in ("24V1", "24V2"):
        rect("VBUS", (U - 5.0, 122.0, U - 1.55, 126.95), 15)
    elif ch.startswith("AUX"):
        pre = "VOUT_%s_PRE" % ch
        rect(pre, (U - 5.0, 115.0, U - 1.55, 126.95), 15)
        rect(pre, (U - 5.0, 115.0, (44 if ch == "AUX1" else 94) + 48.6, 118.6), 15)
