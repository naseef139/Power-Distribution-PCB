"""Shared helper: the pre-drawn PWR copper rectangles as (shapely box in nm, full net name, layer) for the clean-up routers."""
import sys
sys.path.insert(0, '/home/claude/gen')
import powerplan as PPL
from shapely.geometry import box
def rects(board, inset=0.0):
    import pcbnew
    NN = {str(n) for n in board.GetNetsByName().keys()}
    def full(nm):
        if nm in NN: return nm
        m = [n for n in NN if n.endswith('/' + nm)]; return m[0] if m else nm
    out = []
    for n, l, (x0, y0, x1, y1), p in PPL.Z:
        out.append((box((30 + x0 + inset) * 1e6, (30 + y0 + inset) * 1e6, (30 + x1 - inset) * 1e6, (30 + y1 - inset) * 1e6), full(n),
                    {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[l]))
    return out
