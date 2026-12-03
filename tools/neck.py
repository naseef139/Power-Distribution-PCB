"""Neck down any track segment that violates clearance to another net's pad (fanout stubs at fine-pitch pins),
and give a geometric clearance test for stitching vias."""
import pcbnew
from shapely.geometry import LineString, Point, box, Polygon
from shapely.strtree import STRtree
mm = pcbnew.FromMM
def pad_geom(pad):
    try:
        sh = pad.GetEffectivePolygon(); ol = sh.Outline(0)
        pts = [(ol.CPoint(i).x, ol.CPoint(i).y) for i in range(ol.PointCount())]
        if len(pts) > 2: return Polygon(pts)
    except Exception: pass
    bb = pad.GetBoundingBox(); return box(bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())
class Index:
    def __init__(self, b):
        self.items = {pcbnew.F_Cu: [], pcbnew.B_Cu: [], pcbnew.In2_Cu: [], pcbnew.In3_Cu: []}
        for fp in b.GetFootprints():
            for pad in fp.Pads():
                g = pad_geom(pad); key = pad.GetNetname() or ("nc:%s:%s" % (fp.GetReference(), pad.GetNumber()))
                for l in self.items:
                    if pad.IsOnLayer(l) or pad.HasHole(): self.items[l].append((g, key, "pad"))
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                g = Point(t.GetPosition().x, t.GetPosition().y).buffer(t.GetWidth() / 2)
                for l in self.items: self.items[l].append((g, t.GetNetname(), "via"))
            elif t.GetLayer() in self.items:
                s, e = t.GetStart(), t.GetEnd()
                self.items[t.GetLayer()].append((LineString([(s.x, s.y), (e.x, e.y)]).buffer(t.GetWidth() / 2), t.GetNetname(), "trk"))
        self.trees = {l: STRtree([g for g, n, k in v]) for l, v in self.items.items()}
    def clear(self, layer, g, net, clr, kinds=("pad", "via", "trk")):
        gc = g.buffer(clr)
        for j in self.trees[layer].query(gc):
            og, on, k = self.items[layer][j]
            if on != net and k in kinds and og.intersects(gc): return False
        return True
def neck(b, clr=mm(0.2)):
    idx = Index(b); n = 0
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() not in idx.items: continue
        s, e = t.GetStart(), t.GetEnd(); line = LineString([(s.x, s.y), (e.x, e.y)])
        if idx.clear(t.GetLayer(), line.buffer(t.GetWidth() / 2), t.GetNetname(), clr - mm(0.005), ("pad",)): continue
        for w in (0.3, 0.25, 0.2, 0.15):
            if mm(w) >= t.GetWidth(): continue
            if idx.clear(t.GetLayer(), line.buffer(mm(w) / 2), t.GetNetname(), clr - mm(0.005), ("pad",)):
                t.SetWidth(mm(w)); n += 1; break
    return n
