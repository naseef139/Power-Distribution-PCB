"""Mechanical package v2: hole table, chassis drill template (DXF), 3D keep-out envelope (STEP), dimensioned drawing (PNG/PDF).
Chassis frame: origin = board bottom-left corner, X right, Y up, Z up from the chassis plate."""
import pcbnew, json, math, ezdxf, cadquery as cq, os
OUT="/mnt/user-data/outputs/Power-PCB/mechanical/"; os.makedirs(OUT,exist_ok=True)
b=pcbnew.LoadBoard('/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'); T=pcbnew.ToMM
eb=b.GetBoardEdgesBoundingBox(); X0,Y0,X1,Y1=T(eb.GetLeft()),T(eb.GetTop()),T(eb.GetRight()),T(eb.GetBottom())
W,Hh=round(X1-X0,2),round(Y1-Y0,2)
C=lambda x,y:(round(x-X0,2),round(Y1-y,2))
SO=15.0; PCB=1.6; ZB=SO; ZT=SO+PCB          # board bottom / top above the chassis
fps=list(b.GetFootprints())
holes=sorted([(f.GetReference(),)+C(T(f.GetPosition().x),T(f.GetPosition().y)) for f in fps if f.GetReference().startswith('H')],key=lambda h:int(h[0][1:]))
HT=[('CP_Elec_10x10.5',10.8),('XAL1510',10.0),('XAL1010',10.0),('XAL6060',6.1),('SRN6045',4.5),('XT30PW',9.0),('TO-263',4.8),('D_SMC',2.7),('D_SMB',2.6),
    ('USB_C',3.4),('JST_GH',4.3),('C_1210',2.8),('R_2512',1.0),('TDSON',1.2),('MountingHole',0)]
def hgt(f):
    n=f.GetFPID().GetLibItemName().wx_str()
    for k,v in HT:
        if k in n: return v
    return 1.8
parts=[]
for f in fps:
    r=f.GetReference()
    if r.startswith('H'): continue
    s=f.GetCourtyard(pcbnew.F_CrtYd); bb=s.BBox() if s.OutlineCount() else f.GetBoundingBox(False,False)
    a=C(T(bb.GetLeft()),T(bb.GetBottom())); c=C(T(bb.GetRight()),T(bb.GetTop()))
    h=hgt(f) if not r in ('J101','J102') else 6.0
    parts.append((r,a[0],a[1],c[0],c[1],h,f.GetFPID().GetLibItemName().wx_str()))
lugs=[(f.GetReference(),)+C(T(f.GetPosition().x),T(f.GetPosition().y)) for f in fps if f.GetReference() in ('J101','J102')]
xt=[]
for f in fps:
    if 'XT30PW' not in f.GetFPID().GetLibItemName().wx_str(): continue
    pads=[p for p in f.Pads() if p.GetNumber() in ('1','2')]
    cx=sum(T(p.GetPosition().x) for p in pads)/2; cy=sum(T(p.GetPosition().y) for p in pads)/2
    X,Y=C(cx,cy); edge='top' if Y>W and False else None
    d={'top':Hh-Y,'bottom':Y,'left':X,'right':W-X}; edge=min(d,key=d.get)
    xt.append((f.GetReference(),f.GetValue().split(' (')[0],X,Y,edge))
usb=[(f.GetReference(),f.GetValue())+C(T(f.GetPosition().x),T(f.GetPosition().y)) for f in fps if f.GetReference() in ('J801','J802')]
json.dump({'board':[W,Hh],'standoff':SO,'holes':holes,'xt30':xt,'lugs':lugs,'usb':usb,'parts':parts},open('/tmp/mech.json','w'))
CABLE=40.0
# ---------- DXF drill template ----------
doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; m=doc.modelspace()
for name,col in (('BOARD_OUTLINE',7),('DRILL_M3_CLEARANCE',1),('STANDOFF_FOOTPRINT',3),('KEEPOUT_NO_METAL',6),('SUPPORT_RIB',4),('CABLE_ZONE',5),('TEXT',7)): doc.layers.add(name,color=col)
m.add_lwpolyline([(0,0),(W,0),(W,Hh),(0,Hh)],close=True,dxfattribs={'layer':'BOARD_OUTLINE'})
for r,x,y in holes:
    m.add_circle((x,y),1.7,dxfattribs={'layer':'DRILL_M3_CLEARANCE'})          # 3.4 mm clearance hole for the chassis screw
    m.add_circle((x,y),3.2,dxfattribs={'layer':'STANDOFF_FOOTPRINT'})          # 5.5 mm AF hex standoff / 6.4 mm board pad
    m.add_text(r,height=2.5,dxfattribs={'layer':'TEXT'}).set_placement((x+4,y+4))
for r,x,y in lugs:
    m.add_circle((x,y),11,dxfattribs={'layer':'KEEPOUT_NO_METAL'})            # VBAT lug bolt + nut under the board: no metal within 11 mm
    m.add_text(r+' lug: no metal / cut-out R11',height=2.5,dxfattribs={'layer':'TEXT'}).set_placement((x+12,y))
for (x0,y0,x1,y1) in ((40,1,160,5),(50,Hh-5,130,Hh-1)):
    m.add_lwpolyline([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],close=True,dxfattribs={'layer':'SUPPORT_RIB'})
for (x0,y0,x1,y1) in ((-50,0,0,Hh),(W,0,W+CABLE,Hh),(0,-CABLE,W,0),(0,Hh,W,Hh+CABLE)):
    m.add_lwpolyline([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],close=True,dxfattribs={'layer':'CABLE_ZONE'})
doc.saveas(OUT+'chassis_mount_template.dxf')
# ---------- STEP envelope ----------
asm=cq.Assembly()
brd=cq.Workplane('XY').box(W,Hh,PCB,centered=False).translate((0,0,ZB))
for r,x,y in holes+[(r,x,y) for r,x,y in lugs]:
    d=3.2 if r.startswith('H') else 5.3
    brd=brd.cut(cq.Workplane('XY').center(x,y).circle(d/2).extrude(10).translate((0,0,ZB-2)))
asm.add(brd,name='pcb',color=cq.Color(0.1,0.45,0.2))
comp=None
for r,x0,y0,x1,y1,h,n in parts:
    if h<=0 or x1-x0<=0 or y1-y0<=0: continue
    blk=cq.Workplane('XY').box(x1-x0,y1-y0,h,centered=False).translate((x0,y0,ZT))
    comp=blk if comp is None else comp.union(blk,clean=False)
asm.add(comp,name='component_envelope',color=cq.Color(0.6,0.6,0.65))
so=None
for r,x,y in holes:
    s=cq.Workplane('XY').center(x,y).polygon(6,5.5/math.cos(math.pi/6)).extrude(SO)
    so=s if so is None else so.union(s)
asm.add(so,name='standoffs_15mm',color=cq.Color(0.9,0.9,0.85))
under=None
for r,x,y in lugs:
    u=cq.Workplane('XY').center(x,y).polygon(6,8/math.cos(math.pi/6)).extrude(8.0).translate((0,0,ZB-8.0))
    under=u if under is None else under.union(u)
for r,lab,x,y,e in xt:   # through-hole pins under the board
    u=cq.Workplane('XY').center(x,y).rect(8,4).extrude(3.3).translate((0,0,ZB-3.3))
    under=under.union(u)
asm.add(under,name='below_board_protrusions',color=cq.Color(0.8,0.3,0.2))
plug=None
for r,lab,x,y,e in xt:   # mated XT30 plug + cable bend zone
    L=CABLE; w,hz=12,12
    if e=='top': bx=cq.Workplane('XY').box(w,L,hz,centered=(True,False,False)).translate((x,Hh-2,ZT))
    elif e=='bottom': bx=cq.Workplane('XY').box(w,L,hz,centered=(True,False,False)).translate((x,2-L,ZT))
    elif e=='right': bx=cq.Workplane('XY').box(L,w,hz,centered=(False,True,False)).translate((W-2,y,ZT))
    else: bx=cq.Workplane('XY').box(L,w,hz,centered=(False,True,False)).translate((2-L,y,ZT))
    plug=bx if plug is None else plug.union(bx)
asm.add(plug,name='xt30_plug_and_cable_zone',color=cq.Color(0.95,0.8,0.1))
asm.save(OUT+'manriix-power_envelope.step')
print('W x H',W,Hh,'holes',len(holes),'xt30',len(xt))
for h in holes: print(h)
for x in xt: print(x)
print(lugs,usb)
print('tallest',max(parts,key=lambda p:p[5])[:1],max(p[5] for p in parts))
