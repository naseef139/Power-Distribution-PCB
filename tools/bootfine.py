import math,json,sys
exec(open('/home/claude/gen/capplace.py').read().split("CY=courts()")[0].replace("JOBS=[","JOBS=[]#"))
cyl=[]
for f in b.GetFootprints():
    s=f.GetCourtyard(pcbnew.F_CrtYd)
    if s.OutlineCount():
        o=s.Outline(0); cyl.append((f.GetReference(),Polygon([(T(o.CPoint(i).x),T(o.CPoint(i).y)) for i in range(o.PointCount())])))
def run(tag,cx0,cy0,hbvia,swvia):
    hb='/AUX programmable outputs (2 x LM51772)/%s_HB1'%tag; sw='/AUX programmable outputs (2 x LM51772)/%s_SW1'%tag
    oH=obst(hb,pcbnew.F_Cu); oS=obst(sw,pcbnew.F_Cu); out=[]
    for i in range(-30,31):
        for j in range(-30,31):
            cx,cy=cx0+0.05*i,cy0+0.05*j
            for o in (0,90,45,135):
                for flip in (1,-1):
                    a=math.radians(o); dx,dy=0.485*math.cos(a),0.485*math.sin(a)
                    p1=(cx-flip*dx,cy-flip*dy); p2=(cx+flip*dx,cy+flip*dy)
                    pd=lambda p:affinity.rotate(box(p[0]-.27,p[1]-.32,p[0]+.27,p[1]+.32),o,origin=p)
                    pd1,pd2=pd(p1),pd(p2)
                    cyb=affinity.rotate(box(cx-.93,cy-.49,cx+.93,cy+.49),o,origin=(cx,cy))
                    bl=[n for n,pg in cyl if cyb.intersects(pg)]
                    if bl: continue
                    if pd1.distance(oH)<0.16 or pd2.distance(oS)<0.16: continue
                    L=math.dist(p1,hbvia)+math.dist(p2,swvia)
                    out.append((round(L,2),round(cx,2),round(cy,2),o,flip,p1,p2))
    out.sort(); return out[:3]
r1=run("A1",104.8,135.6,(104.33,135.11),(105.3,136.0)) if sys.argv[1]=="A1" else run("A2",float(sys.argv[2]),float(sys.argv[3]),(153.88,134.78),(float(sys.argv[4]),float(sys.argv[5])))
print(r1)
json.dump(r1,open('/tmp/boot_%s.json'%sys.argv[1],'w'))
