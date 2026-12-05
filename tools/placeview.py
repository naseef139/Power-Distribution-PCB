import sys, pcbnew, colorsys, hashlib
sys.path.insert(0, '/home/claude/gen')
from PIL import Image, ImageDraw
import powerplan as PPL
P = '/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'
b = pcbnew.LoadBoard(P)
S = float(sys.argv[2]) if len(sys.argv) > 2 else 6
win = [float(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0, 0, 196, 156]
OX = OY = 30
W, H = int((win[2] - win[0]) * S), int((win[3] - win[1]) * S)
img = Image.new('RGB', (W, H), (25, 25, 25)); d = ImageDraw.Draw(img, 'RGBA')
def T(x, y): return ((x - win[0]) * S, (y - win[1]) * S)
def col(n, a=255):
    h = int(hashlib.md5(n.encode()).hexdigest()[:6], 16) / 0xffffff
    return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h, 0.65, 0.95)) + (a,)
for net, l, (x0, y0, x1, y1), pr in PPL.Z:
    if l != 'F': continue
    d.rectangle([T(x0, y0), T(x1, y1)], fill=col(net, 70), outline=col(net, 200))
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.IsOnLayer(pcbnew.F_Cu): continue
        ps = p.GetEffectivePolygon()
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            pts = [T(o.CPoint(k).x / 1e6 - OX, o.CPoint(k).y / 1e6 - OY) for k in range(o.PointCount())]
            if len(pts) > 2: d.polygon(pts, fill=col(p.GetNetname() or 'x', 255))
    bb = f.GetBoundingBox(False, False)
    d.rectangle([T(bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY), T(bb.GetRight() / 1e6 - OX, bb.GetBottom() / 1e6 - OY)], outline=(200, 200, 200, 120))
    q = f.GetPosition(); d.text(T(q.x / 1e6 - OX - 1, q.y / 1e6 - OY - 1), f.GetReference(), fill=(255, 255, 255, 255))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        q = t.GetPosition(); x, y = T(q.x / 1e6 - OX, q.y / 1e6 - OY); r = t.GetWidth() / 2e6 * S
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, 255))
    elif t.IsOnLayer(pcbnew.F_Cu):
        a, c = t.GetStart(), t.GetEnd()
        d.line([T(a.x / 1e6 - OX, a.y / 1e6 - OY), T(c.x / 1e6 - OX, c.y / 1e6 - OY)], fill=col(t.GetNetname()), width=max(1, int(t.GetWidth() / 1e6 * S)))
img.save(sys.argv[1])
