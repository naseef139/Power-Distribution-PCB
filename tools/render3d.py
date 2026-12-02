"""Render the assembled-board STEP to PNG views (OCP XCAF reader + VTK offscreen)."""
import sys, math
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType, XCAFDoc_ColorTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.Quantity import Quantity_Color
from OCP.TCollection import TCollection_ExtendedString
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.IFSelect import IFSelect_RetDone
import vtk

paths, out = sys.argv[1].split(","), sys.argv[2]
groups = {}   # colour -> vtkAppendPolyData

def colour_of(label, shape):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if ct.GetColor(shape, t, c) or XCAFDoc_ColorTool.GetColor_s(label, t, c):
            return (round(c.Red(), 3), round(c.Green(), 3), round(c.Blue(), 3))
    return None

def scol(sh, t=XCAFDoc_ColorType.XCAFDoc_ColorSurf):
    c = Quantity_Color()
    for tt in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if ct.GetColor(sh, tt, c): return (round(c.Red(), 3), round(c.Green(), 3), round(c.Blue(), 3))
    return None

def add_shape(proto, loc, col):
    """proto: un-moved shape (colours are attached to it); loc: placement."""
    BRepMesh_IncrementalMesh(proto, 0.08, False, 0.5, True)
    gtr = loc.Transformation()
    sx = TopExp_Explorer(proto, TopAbs_SOLID); solids = []
    while sx.More(): solids.append(sx.Current()); sx.Next()
    if not solids: solids = [proto]
    for sol in solids:
        scc = scol(sol) or col
        exp = TopExp_Explorer(sol, TopAbs_FACE)
        while exp.More():
            face = TopoDS.Face_s(exp.Current()); floc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, floc)
            fcol = scol(face) or scc
            if tri is not None:
                trsf = gtr.Multiplied(floc.Transformation())
                pts = vtk.vtkPoints(); polys = vtk.vtkCellArray()
                for i in range(1, tri.NbNodes() + 1):
                    p = tri.Node(i).Transformed(trsf); pts.InsertNextPoint(p.X(), p.Y(), p.Z())
                rev = face.Orientation() == 1
                for i in range(1, tri.NbTriangles() + 1):
                    a_, b_, c_ = tri.Triangle(i).Get()
                    if rev: b_, c_ = c_, b_
                    polys.InsertNextCell(3); polys.InsertCellPoint(a_ - 1); polys.InsertCellPoint(b_ - 1); polys.InsertCellPoint(c_ - 1)
                pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(polys)
                groups.setdefault(fcol or (0.6, 0.6, 0.6), vtk.vtkAppendPolyData()).AddInputData(pd)
            exp.Next()

def walk(label, col, loc):
    c = colour_of(label, st.GetShape_s(label)) or col
    if st.IsReference_s(label):
        ref = TDF_Label(); st.GetReferredShape_s(label, ref)
        loc = loc.Multiplied(st.GetLocation_s(label))
        c = colour_of(ref, st.GetShape_s(ref)) or c
        label = ref
    if st.IsAssembly_s(label):
        comps = TDF_LabelSequence(); st.GetComponents_s(label, comps)
        for i in range(1, comps.Length() + 1): walk(comps.Value(i), c, loc)
    else:
        sh = st.GetShape_s(label)
        add_shape(sh.Located(TopLoc_Location()), loc.Multiplied(sh.Location()), c)

for path in paths:
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
    assert r.ReadFile(path) == IFSelect_RetDone
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
    for i in range(1, roots.Length() + 1): walk(roots.Value(i), None, TopLoc_Location())
print("colour groups", len(groups))

ren = vtk.vtkRenderer(); ren.SetBackground(0.969, 0.973, 0.961)
ren.SetBackground2(0.86, 0.89, 0.88); ren.GradientBackgroundOn()
for col, app in groups.items():
    app.Update()
    nm = vtk.vtkPolyDataNormals(); nm.SetInputConnection(app.GetOutputPort()); nm.SetFeatureAngle(35); nm.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*col)
    lum = sum(col) / 3
    p.SetSpecular(0.35 if lum > 0.55 else 0.15); p.SetSpecularPower(30); p.SetAmbient(0.18); p.SetDiffuse(0.85)
    ren.AddActor(a)
import os
TEX = os.environ.get("PCB_TEX")
if TEX:
    bb = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
    for col, app in groups.items():
        if col[1] > col[0] and col[1] > col[2] and sum(col) < 0.6:   # board colour (dark green)
            app.Update(); b_ = app.GetOutput().GetBounds()
            if (b_[1] - b_[0]) > 150:
                bb = b_
    if bb[0] < 1e8:
        pl = vtk.vtkPlaneSource(); z = bb[5] + 0.02
        pl.SetOrigin(bb[0], bb[2], z); pl.SetPoint1(bb[1], bb[2], z); pl.SetPoint2(bb[0], bb[3], z)
        rd = vtk.vtkPNGReader(); rd.SetFileName(TEX)
        tx = vtk.vtkTexture(); tx.SetInputConnection(rd.GetOutputPort()); tx.InterpolateOn(); tx.MipmapOn()
        pm = vtk.vtkPolyDataMapper(); pm.SetInputConnection(pl.GetOutputPort())
        ta = vtk.vtkActor(); ta.SetMapper(pm); ta.SetTexture(tx); ta.GetProperty().SetAmbient(0.35); ta.GetProperty().SetDiffuse(0.75)
        ren.AddActor(ta)
        print("texture on board", [round(v, 1) for v in bb])
win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren)
W, H = (2400, 1600)
win.SetSize(W, H); win.SetMultiSamples(8)
ren.ResetCamera()
cam = ren.GetActiveCamera()
b = ren.ComputeVisiblePropBounds(); cx, cy, cz = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2
views = {"iso": (cx - 110, cy - 260, cz + 230), "top": (cx, cy, cz + 400), "iso2": (cx + 150, cy + 220, cz + 200), "side": (cx - 40, cy - 330, cz + 70)}
light = vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(cx - 200, cy - 300, cz + 500); light.SetFocalPoint(cx, cy, cz); light.SetIntensity(0.75); ren.AddLight(light)
for name in sys.argv[3:] or ["iso"]:
    px, py, pz = views[name]
    cam.SetFocalPoint(cx, cy, cz); cam.SetPosition(px, py, pz)
    cam.SetViewUp(0, 1, 0) if name == "top" else cam.SetViewUp(0, 0, 1)
    ren.ResetCamera(); cam.Zoom(1.45 if name == "top" else 1.35)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.ReadFrontBufferOff(); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(out.replace(".png", "_%s.png" % name)); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()
    print("wrote", out.replace(".png", "_%s.png" % name))
