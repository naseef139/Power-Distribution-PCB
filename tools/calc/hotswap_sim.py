"""LM5069 start-up into the VBUS capacitance with converters switching on at their UVLO thresholds.
Returns time spent in power/current limit (TIMER charging) for each case."""
import itertools
UV_ON={'3V3':11.5,'AUX':13.75,'J1':15.2,'J2':15.2,'5V':16.6,'12VD':17.2,'12VS':17.2}
SS_MS={'3V3':1.0,'AUX':5.0,'J1':4.7,'J2':4.7,'5V':4.0,'12VD':5.4,'12VS':5.4}
def run(vin,C,P,ilim,loads,dt=1e-6,tmax=0.2):
    v=0.0;t=0.0;tlim=0.0;on={}
    while t<tmax:
        vds=vin-v
        i_fet=min(ilim,P/max(vds,1e-3))
        limiting = i_fet*vds>=P*0.999 or i_fet>=ilim*0.999
        # FET leaves limit once the bus is within ~0.1 V of VIN
        if vds<0.1: return t,tlim,True
        iload=0.0
        for k,p in loads.items():
            if k not in on and v>=UV_ON[k]: on[k]=t
            if k in on:
                frac=min(1.0,(t-on[k])/(SS_MS[k]*1e-3))
                iload+=p*frac/0.9/max(v,1)
        v+= (i_fet-iload)/C*dt
        if v<0: v=0
        if limiting: tlim+=dt
        t+=dt
    return t,tlim,False
cases={'light (Jetsons booting, displays off)':{'3V3':0.5,'J1':25,'J2':25,'12VS':40,'5V':8},
       'typical start (all loads plugged in)':{'3V3':0.5,'J1':30,'J2':30,'12VD':60,'12VS':60,'5V':10},
       'heavy start':{'3V3':0.5,'J1':45,'J2':45,'12VD':90,'12VS':90,'5V':15,'AUX':20}}
print('VIN  C(mF)  Plim  case                                   t_start(ms) t_in_limit(ms) ok')
res=[]
for vin in (29.2,25.6,21.5):
  for C in (1.12e-3,1.35e-3):
    for P in (100,75):
      for name,l in cases.items():
        t,tl,ok=run(vin,C,P,32.0,l)
        res.append((vin,C,P,name,t,tl,ok))
        print('%4.1f %5.2f %5d  %-40s %8.2f %10.2f   %s'%(vin,C*1e3,P,name,t*1e3,tl*1e3,ok))
worst=max(r[5] for r in res)
print('worst time in limit %.2f ms'%(worst*1e3))
for c in (100e-9,220e-9,330e-9,470e-9,680e-9):
    print('CTIMER %3.0f nF: fault time min %.1f / typ %.1f / max %.1f ms' % (c*1e9, 3.76*c/120e-6*1e3, 4.0*c/85e-6*1e3, 4.16*c/51e-6*1e3))
