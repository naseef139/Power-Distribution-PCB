"""Small-signal loop gain of the LM5145 (voltage mode, Type III) and LM5177 (peak current mode) rails.
Values from tools/design.py. Capacitor DC-bias derating and polymer ESR are estimates (noted)."""
import numpy as np
f=np.logspace(1,6.3,4000); s=2j*np.pi*f
def margins(T,name):
    mag=20*np.log10(abs(T)); ph=np.degrees(np.unwrap(np.angle(T)))
    i=np.where(np.diff(np.sign(mag))<0)[0]
    if len(i)==0: return name,None,None,None
    fc=f[i[0]]; pm=180+ph[i[0]]
    j=np.where(np.diff(np.sign(ph+180))<0)[0]
    gm=-mag[j[0]] if len(j) else float('inf')
    return name,fc,pm,gm
par=lambda *z: 1/sum(1/x for x in z)
out=[]
# ---------- LM5145 12 V, voltage mode with line feed-forward: Gvd = kFF * LC filter ----------
kFF=15.0; L=6.8e-6; DCRL=4.6e-3
for name,Rl in (('12VD',12/10.0),('12VS',12/12.0),('12VS light',12/1.0)):
    # 4 x 22uF 25V X7R 1210 at 12 V ~ 45% left -> 40 uF (ESR 3 mOhm each); 2 x 220uF 16V polymer, ESR ~20 mOhm each (estimate)
    Zc=par(1/(s*40e-6)+0.75e-3, 1/(s*220e-6)+20e-3, 1/(s*220e-6)+20e-3)
    Zo=par(Zc,Rl)
    Gvd=kFF*Zo/(Zo+s*L+DCRL)
    RFB1=33.2e3; RC1=23.7e3; CC1=10e-9; CC2=47e-12; CC3=1.8e-9; RC2=1.82e3
    Gc=(1+s*RC1*CC1)*(1+s*(RFB1+RC2)*CC3)/(s*RFB1*(CC1+CC2)*(1+s*RC1*CC1*CC2/(CC1+CC2))*(1+s*RC2*CC3))
    # ideal op-amp limited by ~6.5 MHz GBW (approximation)
    Gc=Gc/(1+s/(2*np.pi*6.5e6)*abs(Gc).clip(1,None))
    out.append(margins(Gvd*Gc,'LM5145 '+name))
# ---------- LM5177 19 V, peak current mode, Type II on COMP ----------
gm=600e-6; Ri=10*3e-3; Rc=4.7e3; Cc=47e-9; Cp=1e-9; Vref=1.0; Vo=19.0; fsw=250e3; L=6.8e-6
Hfb=Vref/Vo
Zcomp=par(Rc+1/(s*Cc),1/(s*Cp))
# 4 x 10uF 50V X7R at 19 V ~ 50% -> 20 uF; 220uF 35V polymer ESR ~ 25 mOhm (estimate)
Zc=par(1/(s*20e-6)+1e-3, 1/(s*220e-6)+25e-3)
wn=np.pi*fsw; Q=2/np.pi
for vin,io in ((29.2,8.0),(24.0,8.0),(21.0,8.0),(24.0,1.0)):
    Rl=Vo/io; Zo=par(Zc,Rl)
    He=1/(1+s/(wn*Q)+(s/wn)**2)            # sampling gain (Ridley)
    Gvc=(Zo/Ri)*He                           # buck PCM control-to-output
    out.append(margins(gm*Zcomp*Hfb*Gvc,'LM5177 buck %.1f V %g A'%(vin,io)))
for vin,io in ((17.0,8.0),):
    D=1-vin/Vo; Rl=Vo/io; Zo=par(Zc,Rl)
    wrhp=Rl*(1-D)**2/L
    He=1/(1+s/(wn*Q)+(s/wn)**2)
    Gvc=(1-D)*(Zo/Ri)*(1-s/wrhp)*He/2*2     # boost PCM: (1-D)/Ri * Zo-ish, RHP zero
    out.append(margins(gm*Zcomp*Hfb*Gvc,'LM5177 boost %.1f V %g A'%(vin,io)))
print('| Loop | Crossover | Phase margin | Gain margin |\n|---|---|---|---|')
for n,fc,pm,g in out:
    print('| %s | %s | %s | %s |'%(n,'%.1f kHz'%(fc/1e3) if fc else '-', '%.0f deg'%pm if pm is not None else '-', '%.0f dB'%g if g not in (None,float('inf')) else '> 20 dB'))
