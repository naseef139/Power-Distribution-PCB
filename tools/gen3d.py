"""Simple STEP body models for parts whose KiCad 3D model is not in the available library."""
import re, cadquery as cq
FP = "/usr/share/kicad/footprints/"
def fab_bbox(path):
    import pcbnew, os
    f = pcbnew.FootprintLoad(os.path.dirname(path), os.path.basename(path)[:-10])
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab:
            bb = g.GetBoundingBox(); xs += [bb.GetLeft() / 1e6, bb.GetRight() / 1e6]; ys += [bb.GetTop() / 1e6, bb.GetBottom() / 1e6]
    if not xs:
        bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox(); return bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6
    return min(xs), min(ys), max(xs), max(ys)
PARTS = [  # out file, footprint file, body (L x W from fab outline), height, colour, lead colour
    ("Inductor_SMD.3dshapes/L_Coilcraft_XAL1510-682.step", "Inductor_SMD.pretty/L_Coilcraft_XAL1510-682.kicad_mod", 10.0, (0.25, 0.25, 0.27)),
    ("Inductor_SMD.3dshapes/L_Coilcraft_XAL1010-XXX.step", "Inductor_SMD.pretty/L_Coilcraft_XAL1010-XXX.kicad_mod", 10.0, (0.25, 0.25, 0.27)),
    ("Inductor_SMD.3dshapes/L_Coilcraft_XAL6060-XXX.step", "Inductor_SMD.pretty/L_Coilcraft_XAL6060-XXX.kicad_mod", 6.1, (0.25, 0.25, 0.27)),
    ("Connector_USB.3dshapes/USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A.step", "Connector_USB.pretty/USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A.kicad_mod", 3.2, (0.78, 0.78, 0.80)),
    ("Package_DFN_QFN.3dshapes/Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm.step", "Package_DFN_QFN.pretty/Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm.kicad_mod", 0.9, (0.12, 0.12, 0.12)),
]
for out, fp, h, col in PARTS:
    x0, y0, x1, y1 = fab_bbox(FP + fp)
    L, Wd = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, -(y0 + y1) / 2   # model Y is up
    body = cq.Workplane("XY").box(L, Wd, h, centered=(True, True, False)).edges("|Z").fillet(min(L, Wd) * 0.04).translate((cx, cy, 0))
    asm = cq.Assembly().add(body, color=cq.Color(*col))
    asm.save("/tmp/3d/" + out, "STEP")
    print(out.split("/")[-1], "%.1f x %.1f x %.1f" % (L, Wd, h), "centre", round(cx, 2), round(cy, 2))
# AMASS XT30PW-F (yellow nylon): flange + nose, in KiCad model coordinates (Y up = -footprint Y)
fl = cq.Workplane("XY").box(11.3, 4.05, 6.2, centered=(False, False, False)).translate((-3.15, 4.0, 0))
nose = cq.Workplane("XY").box(9.9, 6.0, 5.4, centered=(False, False, False)).translate((-2.45, 8.05, 0.4))
cav = (cq.Workplane("XY").box(3.2, 5.0, 3.6, centered=(False, False, False)).translate((-1.6, 9.2, 1.3))
       .union(cq.Workplane("XY").box(3.2, 5.0, 3.6, centered=(False, False, False)).translate((3.4, 9.2, 1.3))))
xt = fl.union(nose).cut(cav)
asm = cq.Assembly().add(xt, color=cq.Color(0.95, 0.74, 0.10))
import os
os.makedirs("/tmp/3d/Connector_AMASS.3dshapes", exist_ok=True)
asm.save("/tmp/3d/Connector_AMASS.3dshapes/AMASS_XT30PW-F_1x02_P2.50mm_Horizontal.step", "STEP")
print("XT30PW-F model")
