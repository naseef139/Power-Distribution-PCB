"""First-order loss / temperature-rise estimate per power stage, Vin = 25.6 V nominal and 21 V low battery.
FETs: CSD18540Q5B (proposed) - RDS(on) max 25C: 2.2 mOhm @10V, 3.3 @4.5V; x1.5 at Tj~100C. Qgd 6.7 nC, Qg(10V) 41 nC.
Theta-JA assumptions (2 oz pour, vias): SON5x6 40 C/W, D2PAK 25, SMC diode 35, HTSSOP/VQFN controllers 35, eFuse HTSSOP 35."""
K=1.5
def fet_sw(v,i,f,qgd=6.7e-9,ig=1.5): t=qgd/ig; return v*i*t*f   # 0.5*V*I*(tr+tf) with tr=tf=Qgd/Ig
rows=[]
def add(stage,part,p,theta,note=''): rows.append((stage,part,p,theta,p*theta,note))
for vin in (25.6,21.0):
    tag='%.1f V'%vin
    # Jetson LM5177 19 V at 7 A (planned peak) - buck region at 25.6 V, buck-boost near 21 V
    io=7.0; D=19/vin; r5=3.3e-3*K
    bb = 1.6 if vin<22 else 1.0
    add('Jetson 19V @7A '+tag,'Q201 HS',(io**2*r5*D+fet_sw(vin,io,250e3))*bb,40)
    add('Jetson 19V @7A '+tag,'Q204 (always-on HS)',io**2*r5,40)
    add('Jetson 19V @7A '+tag,'L201 XAL1510',io**2*4.6e-3*1.2+0.3,20,'DCR max x1.2 + ~0.3 W core')
    # 12 V LM5145 at planned peak
    for name,io in (('12VD @8A',8.0),('12VS @11A',11.0)):
        D=12/vin; r=2.6e-3*K
        add(name+' '+tag,'HS FET',io**2*r*D+fet_sw(vin,io,300e3,ig=2.0),40)
        add(name+' '+tag,'LS FET',io**2*r*(1-D)+0.8*io*2*20e-9*300e3,40)
        add(name+' '+tag,'L XAL1510',io**2*4.6e-3*1.2+0.3,20)
        add(name+' '+tag,'LM5145 (VCC LDO)',(vin-7.5)*2*31e-9*300e3+vin*1.5e-3,35,'Qg(7.5V)~31 nC')
    # 5 V TPS54560B at 3.5 A planned and 5 A max
    for io in (3.5,5.0):
        D=5.1/vin
        add('5V @%.1fA %s'%(io,tag),'D602 B560C',0.6*io*(1-D) if io<4 else 0.7*io*(1-D),35)
        add('5V @%.1fA %s'%(io,tag),'U601 TPS54560B',io**2*0.092*1.4*D+0.5*vin*io*20e-9*400e3+0.05,42)
    # input chain at 15 A realistic and 22 A sustained
    for iin in (15.0,22.0):
        add('Input @%dA %s'%(iin,tag),'Q101 CSD18540Q5B',iin**2*2.2e-3*K,40)
        add('Input @%dA %s'%(iin,tag),'Q102 CSD19536KTT',iin**2*2.4e-3*K,25,'RDS(on) typ 2.4 mOhm')
        add('Input @%dA %s'%(iin,tag),'R101/R102 each',(iin/2)**2*3e-3,30,'2512, rated >=2 W')
    add('24V eFuse @5A '+tag,'U701 TPS16630',25*45e-3,35,'RON 45 mOhm max at 85C')
seen=set()
print('| Stage | Part | Loss W | theta C/W | Rise C | Note |\n|---|---|---|---|---|---|')
for r in rows:
    if r[:2] in seen: continue
    seen.add(r[:2]); print('| %s | %s | %.2f | %d | %.0f | %s |'%r)
