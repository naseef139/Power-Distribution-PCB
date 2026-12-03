"""PCB figures for the guide + pcbstats.json."""
import subprocess, json, re, os, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pcbnew
D = "/tmp/doc/"; G = "/home/claude/gen/"
OUT = "/mnt/user-data/outputs/Power-PCB/"
PCB = OUT + "manriix-power.kicad_pcb"
subprocess.run(["python3", G + "pretty.py", "top", D + "pcb_top.png", "11"], capture_output=True)
subprocess.run(["python3", G + "pretty.py", "bottom", D + "pcb_bottom.png", "11"], capture_output=True)
F = json.load(open('/tmp/floor.json'))
FONT = "/tmp/fonts/Barlow-SemiBold.ttf"
# ---- block overlay
im = Image.open(D + "pcb_top.png").convert("RGBA")
w, h = im.size; ppm = 11; off = int(ppm * 3)
ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
font = ImageFont.truetype(FONT, 30)
COL = {"prot": (194, 120, 10), "conv": (15, 118, 110), "out": (79, 70, 229), "bus": (100, 116, 139)}
BLK = [("INPUT PROTECTION", (0, 0, 44, 80), "prot"), ("TELEMETRY + 3.3 V", (0, 80, 44, 156), "bus"),
       ("JETSON-1 19 V", (44, 0, 94, 72), "conv"), ("JETSON-2 19 V", (94, 0, 144, 72), "conv"),
       ("AUX-1 5-24 V", (44, 72, 94, 116), "conv"), ("AUX-2 5-24 V", (94, 72, 144, 116), "conv"),
       ("12 V DISPLAY", (144, 0, 182, 54), "conv"), ("12 V SENSOR", (144, 54, 182, 114), "conv"),
       ("5.1 V", (144, 114, 182, 156), "conv"), ("24 V + AUX eFUSES", (44, 116, 144, 156), "out"),
       ("12 V / 5 V eFUSES", (182, 0, 220, 156), "out")]
for name, (x0, y0, x1, y1), k in BLK:
    c = COL[k]
    box = [off + x0 * ppm + 4, off + y0 * ppm + 4, off + x1 * ppm - 4, off + y1 * ppm - 4]
    dr.rounded_rectangle(box, radius=14, fill=c + (70,), outline=c + (255,), width=5)
    tw = dr.textlength(name, font=font)
    tx = (box[0] + box[2]) / 2 - tw / 2; ty = (box[1] + box[3]) / 2 - 18
    if name.startswith("12 V / 5"):
        tl = Image.new("RGBA", (int(tw) + 24, 48), c + (235,)); ImageDraw.Draw(tl).text((12, 6), name, font=font, fill="white")
        tl = tl.rotate(90, expand=True); ov.alpha_composite(tl, (int((box[0] + box[2]) / 2 - 24), int((box[1] + box[3]) / 2 - tl.size[1] / 2)))
    else:
        dr.rounded_rectangle([tx - 12, ty - 6, tx + tw + 12, ty + 42], radius=8, fill=c + (235,))
        dr.text((tx, ty), name, font=font, fill="white")
Image.alpha_composite(im, ov).convert("RGB").save(D + "pcb_blocks.png")
# ---- copper layers 2x2
tiles = []
for layer, col in [("F.Cu", (200, 60, 50)), ("In2.Cu", (140, 70, 170)), ("In3.Cu", (40, 140, 160)), ("B.Cu", (60, 90, 200))]:
    svg = "/tmp/ly.svg"
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--layers", "Edge.Cuts," + layer, "--black-and-white",
                    "--page-size-mode", "2", "--exclude-drawing-sheet", "-o", svg, PCB], capture_output=True)
    subprocess.run(["rsvg-convert", "-w", "1300", "-b", "white", svg, "-o", "/tmp/ly.png"])
    a = np.asarray(Image.open("/tmp/ly.png").convert("L")).astype(np.float32) / 255
    rgb = np.ones(a.shape + (3,)) * 255
    for i in range(3): rgb[..., i] = 255 - (1 - a) * (255 - col[i])
    t = Image.fromarray(rgb.astype(np.uint8))
    lab = Image.new("RGB", (t.size[0], 60), (20, 33, 61)); ImageDraw.Draw(lab).text((16, 10), {"F.Cu": "F.Cu - top copper", "In2.Cu": "In2.Cu - inner signals", "In3.Cu": "In3.Cu - inner signals", "B.Cu": "B.Cu - bottom copper"}[layer], font=ImageFont.truetype(FONT, 34), fill="white")
    tile = Image.new("RGB", (t.size[0], t.size[1] + 60), "white"); tile.paste(lab, (0, 0)); tile.paste(t, (0, 60)); tiles.append(tile)
tw, th = tiles[0].size; g = 24
grid = Image.new("RGB", (2 * tw + g, 2 * th + g), (247, 248, 245))
for i, t in enumerate(tiles): grid.paste(t, ((i % 2) * (tw + g), (i // 2) * (th + g)))
grid.save(D + "pcb_layers.png")
# ---- stats
b = pcbnew.LoadBoard(PCB)
tr = list(b.GetTracks())
vias = sum(1 for t in tr if t.Type() == pcbnew.PCB_VIA_T)
st = json.load(open("/tmp/post_stats.json"))
cl = json.load(open("/tmp/classes.json"))
drc = open("/tmp/drc.rpt").read()
nv = re.search(r"\*\* Found (\d+) DRC violations", drc); nu = re.search(r"\*\* Found (\d+) unconnected pads", drc)
import collections
opn = collections.Counter()
for it in re.split(r"\n(?=\[)", drc):
    if it.startswith("[unconnected_items]"):
        nets = re.findall(r"\[([^\]]+)\] (?:of|on)", it)
        if nets: opn[nets[0].split("/")[-1]] += 1
jl = sum(1 for _ in csv.reader(open(OUT + "fab/manriix-power_BOM_JLCPCB.csv"))) - 1
json.dump({"tracks": len(tr) - vias, "vias": vias, "stitch": st["stitch"], "zones": b.GetAreaCount(),
           "drc_summary": st["drc_summary"], "n_power": len(cl["POWER"]), "n_drive": len(cl["DRIVE"]), "jlc_lines": jl, "open": opn.most_common()},
          open("/tmp/pcbstats.json", "w"), indent=1)
print(open("/tmp/pcbstats.json").read())
