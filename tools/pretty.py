"""Photo-style render of the board (top or bottom) from per-layer SVG exports.
usage: python3 pretty.py top|bottom out.png [px_per_mm]"""
import subprocess, sys, os, io
import numpy as np
from PIL import Image, ImageFilter
PCB = "/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb"
side = sys.argv[1]; out = sys.argv[2]; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 12
W = int(220 * ppm) + 2
def layer(names, drill=0):
    svg = "/tmp/pl_%s.svg" % names.replace(",", "_").replace(".", "")
    cmd = ["kicad-cli", "pcb", "export", "svg", "--layers", "Edge.Cuts," + names, "--black-and-white",
           "--page-size-mode", "2", "--exclude-drawing-sheet", "--drill-shape-opt", str(drill), "-o", svg, PCB]
    if side == "bottom": cmd.insert(4, "--mirror")
    subprocess.run(cmd, capture_output=True)
    png = svg[:-4] + ".png"
    subprocess.run(["rsvg-convert", "-w", str(W), "-b", "white", svg, "-o", png])
    a = np.asarray(Image.open(png).convert("L")).astype(np.float32) / 255.0
    return 1.0 - a          # 1 where drawn
s = "F" if side == "top" else "B"
edge = layer("Edge.Cuts")
cu = layer("%s.Cu" % s); mask = layer("%s.Mask" % s); silk = layer("%s.Silkscreen" % s)
holes_img = layer("%s.Cu" % s, drill=2)
h, w = edge.shape
cu = cu[:h, :w]; mask = mask[:h, :w]; silk = silk[:h, :w]; holes_img = holes_img[:h, :w]
# board interior = flood fill outside of outline
from PIL import ImageDraw
outline = edge > 0.25
ys, xs = np.where(outline)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
ins = Image.new("L", (w, h), 0)
ImageDraw.Draw(ins).rounded_rectangle([x0, y0, x1, y1], radius=int(4 * (x1 - x0) / 220), fill=255)
inside = np.asarray(ins) > 127
outline = outline & False
# copper drawing with drill: holes are white inside copper -> holes = copper(no drill) & not copper(drill)
holes = (cu > 0.5) & (holes_img < 0.5)
# subtract edge lines (present in every export)
cu_m = (cu > 0.5) & ~outline
mask_m = (mask > 0.5) & ~outline
silk_m = (silk > 0.5) & ~outline
img = np.zeros((h, w, 3), np.float32)
bg = np.array([0.965, 0.97, 0.955])
img[:] = bg
SUB = np.array([0.05, 0.20, 0.14]); CU_UNDER = np.array([0.09, 0.33, 0.23])
GOLD = np.array([0.86, 0.70, 0.36]); SILK = np.array([0.97, 0.97, 0.94])
img[inside] = SUB
img[inside & cu_m] = CU_UNDER
img[inside & mask_m] = GOLD                              # mask openings show ENIG
img[inside & silk_m & ~mask_m] = SILK
img[holes] = np.array([0.12, 0.12, 0.12])
img[outline] = np.array([0.10, 0.25, 0.18])
if len(sys.argv) > 4:   # texture output: board area only, transparent outside the outline
    rgba = np.dstack([img, inside.astype(np.float32)])[y0:y1 + 1, x0:x1 + 1]
    Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(sys.argv[4])
# soft shadow
im = Image.fromarray((img * 255).astype(np.uint8))
sh = Image.fromarray((inside * 90).astype(np.uint8)).filter(ImageFilter.GaussianBlur(ppm * 1.2))
canvas = Image.new("RGB", (w + int(ppm * 6), h + int(ppm * 6)), tuple(int(c * 255) for c in bg))
dark = Image.new("RGB", (w, h), (40, 50, 45))
off = int(ppm * 3)
canvas.paste(dark, (off + int(ppm * 0.8), off + int(ppm * 1.2)), sh)
mask_img = Image.fromarray((inside * 255).astype(np.uint8))
canvas.paste(im, (off, off), mask_img)
canvas.save(out)
print(out, canvas.size)
