import sys, math, pcbnew, io, contextlib
sys.path.insert(0,'/home/claude/gen'); import irdrop as I
NEW='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; OLD='/tmp/xt0.kicad_pcb'
AMPS={'J201':8,'J301':8,'J791':10,'J792':12,'J793':5,'J701':6,'J711':6,'J721':1,'J731':5,'J741':5}
MOVED={'C211','C311','C814','C815','D201','D301','U813','U814'}
b=pcbnew.LoadBoard(NEW); T=pcbnew.ToMM; F={f.GetReference():f for f in b.GetFootprints()}
for j,amps in AMPS.items():
    gp=[q for q in F[j].Pads() if q.GetNumber()=='1'][0]; c=(T(gp.GetPosition().x),T(gp.GetPosition().y))
    caps=[]
    for f in b.GetFootprints():
        if f.GetReference()[0] not in 'C' or f.GetReference() in MOVED: continue
        for q in f.Pads():
            if q.GetNetname()=='GND':
                d=math.dist(c,(T(q.GetPosition().x),T(q.GetPosition().y)))
                if d<22: caps.append((d,f.GetReference(),q.GetNumber()))
    caps=sorted(caps)[:4]
    src=[(r,n) for d,r,n in caps]
    res={}
    for tag,P,pin in (('old',OLD,'2'),('new',NEW,'1')):
        bb=(c[0]-25,c[1]-25,c[0]+25,c[1]+25)
        with contextlib.redirect_stdout(io.StringIO()):
            try: r=I.solve(P,'GND',src,[(j,pin,amps)],bbox=bb,verbose=False)
            except BaseException as e: r={'R_mohm':None,'err':str(e)[:60]}
        res[tag]=r.get('R_mohm')
    print('%-5s %4.0fA  GND pin -> nearest GND caps %s : old %s mOhm, new %s mOhm'%(j,amps,[r for _,r,_ in caps],res['old'],res['new']),flush=True)
