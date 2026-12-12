import numpy as np
f=np.logspace(1,6.3,6000); s=2j*np.pi*f
par=lambda *z: 1/sum(1/x for x in z)
def marg(T):
    mag=20*np.log10(abs(T)); ph=np.degrees(np.unwrap(np.angle(T)))
    i=np.where(np.diff(np.sign(mag))<0)[0][0]; j=np.where(np.diff(np.sign(ph+180))<0)[0]
    return f[i],180+ph[i],(-mag[j[0]] if len(j) else 99)
gm=600e-6; Ri=0.03; Vo=19; L=6.8e-6; wn=np.pi*250e3; Q=2/np.pi
print('| Compensation | Case (VIN, load, polymer ESR, ceramic C) | Crossover | Phase margin | Gain margin | Est. dip for 2->7 A step |\n|---|---|---|---|---|---|')
for lab,Rc,Cc,Cp in (('now 4.7k/47n/1n',4.7e3,47e-9,1e-9),('option 10k/18n/150p',10e3,18e-9,150e-12),('option 16k/12n/100p',16e3,12e-9,100e-12)):
  for vin,io,esr,cer in ((24,8,25e-3,20e-6),(24,1,25e-3,20e-6),(29.2,8,10e-3,30e-6),(21,8,40e-3,12e-6),(17,8,25e-3,20e-6)):
    Zc=par(1/(s*cer)+1e-3,1/(s*220e-6)+esr); Rl=Vo/io; Zo=par(Zc,Rl)
    He=1/(1+s/(wn*Q)+(s/wn)**2)
    if vin<Vo:
        D=1-vin/Vo; wr=Rl*(1-D)**2/L; G=(1-D)*Zo/Ri*(1-s/wr)*He
    else: G=Zo/Ri*He
    T=gm*par(Rc+1/(s*Cc),1/(s*Cp))*(1/Vo)*G
    fc,pm,gmg=marg(T); dip=5/(2*np.pi*fc*(220e-6+cer))
    print('| %s | %.1f V, %g A, %g mOhm, %g uF | %.1f kHz | %.0f deg | %.0f dB | %.2f V |'%(lab,vin,io,esr*1e3,cer*1e6,fc/1e3,pm,gmg,dip))
