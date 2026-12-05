import sys,math,json
exec(open('/home/claude/gen/capplace.py').read().split("CY=courts()")[0].replace("JOBS=[","JOBS=[]#"))
CY=courts()
def plan(U,hb,sw,hbpt,swpt,center):
    oH=obst(hb,pcbnew.F_Cu); oS=obst(sw,pcbnew.F_Cu); res=[]
    for r in [0.8+0.1*i for i in range(45)]:
        for k in range(72):
            a=2*math.pi*k/72; cx,cy=center[0]+r*math.cos(a),center[1]+r*math.sin(a)
            for o in (0,90):
                for flip in (1,-1):
                    dx,dy=((0.485,0) if o==0 else (0,0.485)); p1=(cx-flip*dx,cy-flip*dy); p2=(cx+flip*dx,cy+flip*dy)
                    w,h=(0.54,0.64) if o==0 else (0.64,0.54)
                    pd1=box(p1[0]-w/2,p1[1]-h/2,p1[0]+w/2,p1[1]+h/2); pd2=box(p2[0]-w/2,p2[1]-h/2,p2[0]+w/2,p2[1]+h/2)
                    cw,ch=(1.86,0.98) if o==0 else (0.98,1.86)
                    if box(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2).intersects(CY): continue
                    if pd1.distance(oH)<0.16 or pd2.distance(oS)<0.16: continue
                    t1=LineString([p1,hbpt]).buffer(0.125); t2=LineString([p2,swpt]).buffer(0.15)
                    pass
                    L=math.dist(p1,hbpt)+math.dist(p2,swpt)
                    res.append((round(L,2),round(cx,3),round(cy,3),o,flip,p1,p2))
    res.sort(); return res[:3]
r1=plan('U901','/AUX programmable outputs (2 x LM51772)/A1_HB1','/AUX programmable outputs (2 x LM51772)/A1_SW1',(102.94,135.25),(102.94,136.25),(105.0,135.75))
r2=plan('U951','/AUX programmable outputs (2 x LM51772)/A2_HB1','/AUX programmable outputs (2 x LM51772)/A2_SW1',(152.94,135.25),(152.94,136.25),(155.0,135.75))
print(r1); print(r2); json.dump([r1,r2],open('/tmp/bootplan.json','w'))
