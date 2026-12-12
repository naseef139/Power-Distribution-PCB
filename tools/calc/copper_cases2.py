import sys, json; sys.argv=['x']
exec(open('copper.py').read().split("if __name__ == '__main__':")[0])
P=lambda r,n:(r,n); out='/home/claude/calc'; res=[]
snk={P('Q201','5'):5.8,P('Q301','5'):5.8,P('Q401','5'):4.2,P('Q501','5'):5.8,P('U601','2'):0.8,
     P('Q901','5'):1.0,P('Q951','5'):1.0,P('U701','1'):0.33,P('U701','2'):0.33,P('U701','3'):0.34,P('U711','1'):0.33,P('U711','2'):0.33,P('U711','3'):0.34}
tot=sum(snk.values())
#res.append(solve('VBUS',{P('Q102','3'):tot},snk,'Hot-swap Q102 -> all converters (%.1f A)'%tot,out+'/cu_vbus.png'))
res.append(solve('VOUT_12VS_PRE',{P('L501','2'):12.0},{P('R510','1'):12.0},'12VS inductor -> shunt (12 A)',out+'/cu_12vs_pre.png'))
res.append(solve('VOUT_12VS',{P('R510','4'):12.0},{P('J792','2'):12.0},'12VS shunt -> connector J792 (12 A)',out+'/cu_12vs.png'))
res.append(solve('VOUT_12VD',{P('R410','4'):10.0},{P('J791','2'):10.0},'12VD shunt -> connector J791 (10 A)',out+'/cu_12vd.png'))
#res.append(solve('VOUT_J1',{P('R211','4'):8.0},{P('J201','2'):8.0},'Jetson-1 shunt -> connector J201 (8 A)',out+'/cu_j1.png'))
#res.append(solve('VOUT_J2',{P('R311','4'):8.0},{P('J301','2'):8.0},'Jetson-2 shunt -> connector J301 (8 A)',out+'/cu_j2.png'))
for r in res: print('%-48s drop %6.1f mV  R %6.3f mOhm  loss %.3f W  resid %.1e  peak A/mm %s'%(r['case'],r['drop_mV'],r['resistance_mOhm'],r['loss_W'],r['solver_residual'],{k:round(v,2) for k,v in r['peak_A_per_mm'].items() if v>0.01}))
json.dump(res,open(out+'/copper_results2.json','w'),indent=1)
