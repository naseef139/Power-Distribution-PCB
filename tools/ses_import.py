"""Import a Freerouting .ses session into a board (headless replacement for KiCad's SES import).
Units in the session are 0.1 um with Y inverted."""
import re, pcbnew
LAYERS = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu, "In4.Cu": pcbnew.In4_Cu, "B.Cu": pcbnew.B_Cu}
def tokens(s):
    return re.findall(r'"[^"]*"|\(|\)|[^\s()]+', s)
def parse(s):
    st = [[]]
    for t in tokens(s):
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t.strip('"'))
    return st[0][0]
def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key: yield c
def imp(board, path, keep_existing=False):
    tree = parse(open(path).read())
    routes = next(find(tree, "routes"))
    res = next(find(routes, "resolution")); scale = {"um": 1000, "mm": 1e6, "mil": 25400}[res[1]] / float(res[2])
    to = lambda v: int(round(float(v) * scale))
    vdef = {}
    for lib in find(routes, "library_out"):
        for ps in find(lib, "padstack"):
            m = re.search(r"_(\d+):(\d+)_um", ps[1])
            if m: vdef[ps[1]] = (int(m.group(1)) * 1000, int(m.group(2)) * 1000)
    nt = nv = 0
    for no in find(routes, "network_out"):
        for net in find(no, "net"):
            ni = board.FindNet(net[1])
            if ni is None: print("unknown net", net[1]); continue
            for w in find(net, "wire"):
                for p in find(w, "path"):
                    layer = LAYERS[p[1]]; width = to(p[2]); pts = p[3:]
                    xy = [(to(pts[i]), -to(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
                    for a, c in zip(xy, xy[1:]):
                        if a == c: continue
                        t = pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(*a)); t.SetEnd(pcbnew.VECTOR2I(*c))
                        t.SetWidth(width); t.SetLayer(layer); t.SetNet(ni); board.Add(t); nt += 1
            for v in find(net, "via"):
                d, dr = vdef.get(v[1], (600000, 300000))
                via = pcbnew.PCB_VIA(board); via.SetPosition(pcbnew.VECTOR2I(to(v[2]), -to(v[3])))
                via.SetWidth(d); via.SetDrill(dr); via.SetNet(ni); board.Add(via); nv += 1
    return nt, nv
if __name__ == "__main__":
    import sys
    b = pcbnew.LoadBoard(sys.argv[1]); print(imp(b, sys.argv[2])); b.Save(sys.argv[1])
def place(board, path):
    """Apply the component placement recorded in the session (it is the placement that was routed)."""
    s = open(path).read()
    res = re.search(r"\(placement\s*\(resolution (\w+) (\d+)\)", s)
    scale = {"um": 1000, "mm": 1e6, "mil": 25400}[res.group(1)] / float(res.group(2))
    pl = {}
    for m in re.finditer(r"\(place (\S+) (-?[\d.]+) (-?[\d.]+) (front|back)(?: (-?[\d.]+))?", s):
        pl[m.group(1).strip('"')] = (int(round(float(m.group(2)) * scale)), -int(round(float(m.group(3)) * scale)), float(m.group(5) or 0))
    n = 0
    for f in board.GetFootprints():
        r = f.GetReference()
        if r in pl:
            x, y, rot = pl[r]
            f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(x, y)); n += 1
    return n
