"""Widen power-net track segments as far as clearance allows (auto neck-down at fine-pitch pins)."""
import pcbnew
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree
mm = pcbnew.FromMM
CLR = mm(0.22)
def widen(b, nets, widths=(2.0, 1.5, 1.2, 1.0, 0.8, 0.6, 0.45)):
    nets = set(nets)
    edge = b.GetBoardEdgesBoundingBox()
    inner = box(edge.GetLeft() + mm(0.5), edge.GetTop() + mm(0.5), edge.GetRight() - mm(0.5), edge.GetBottom() - mm(0.5))
    items = {}   # layer -> list of (geom, net)
    def add(layer, g, net): items.setdefault(layer, []).append((g, net))
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            sh = pad.GetEffectivePolygon()
            try:
                ol = sh.Outline(0); pts = [(ol.CPoint(i).x, ol.CPoint(i).y) for i in range(ol.PointCount())]
                from shapely.geometry import Polygon
                g = Polygon(pts) if len(pts) > 2 else None
            except Exception:
                g = None
            if g is None:
                bb = pad.GetBoundingBox(); g = box(bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu):
                if pad.IsOnLayer(layer) or pad.HasHole(): add(layer, g, pad.GetNetname())
    segs = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            g = Point(t.GetPosition().x, t.GetPosition().y).buffer(t.GetWidth() / 2)
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu): add(layer, g, t.GetNetname())
        else:
            s, e = t.GetStart(), t.GetEnd()
            g = LineString([(s.x, s.y), (e.x, e.y)]).buffer(t.GetWidth() / 2)
            add(t.GetLayer(), g, t.GetNetname())
            if t.GetNetname() in nets: segs.append((t, len(items[t.GetLayer()]) - 1))
    trees = {l: STRtree([g for g, n in v]) for l, v in items.items()}
    changed = 0
    grown = {}
    for t, idx in segs:
        layer = t.GetLayer(); lst = items[layer]; tree = trees[layer]; net = t.GetNetname()
        s, e = t.GetStart(), t.GetEnd(); line = LineString([(s.x, s.y), (e.x, e.y)])
        for w in widths:
            wi = mm(w)
            if wi <= t.GetWidth(): break
            g = line.buffer(wi / 2)
            if not inner.contains(g): continue
            gc = g.buffer(CLR)
            bad = False
            for j in tree.query(gc):
                og, on = lst[j]
                if on != net and j != idx and og.intersects(gc): bad = True; break
            if not bad:
                for og, on in grown.get(layer, []):
                    if on != net and og.intersects(gc): bad = True; break
            if not bad:
                t.SetWidth(wi); lst[idx] = (g, net); grown.setdefault(layer, []).append((g, net)); changed += 1
                # tree geometries are static: grow the stored geom by re-checking via list (tree bbox may be stale)
                break
    return changed
