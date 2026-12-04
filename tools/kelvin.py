import sys, json
sys.path.insert(0, '/home/claude/gen')
import irdrop as I
PCB = '/home/claude/power-distribution-pcb/manriix-power.kicad_pcb'
def P(ref, pins, amps):
    pins = pins.split(','); return [[ref, p, amps / len(pins)] for p in pins]
# (label, net, src, sink, shunt pad, probes, shunt mOhm, amps)
J = '/Jetson-1 19 V buck-boost (LM5177)/'; J2 = '/Jetson-2 19 V buck-boost (LM5177)/'; A = '/AUX programmable outputs (2 x LM51772)/'
CASES = [
 ('Input + side (R101||R102)', 'VRP', [['Q101', '5']], P('R101', '1', 15) + P('R102', '1', 15), ('R101', '1'), [['U810', '10'], ['U102', '2']], 1.5, 30),
 ('Input - side', 'HS_SNS', [['R101', '2'], ['R102', '2']], P('Q102', '2', 30), ('R101', '2'), [['U810', '9'], ['U102', '1']], 1.5, 30),
]
for pre, q4, rs, con, u, uc in [('J1', 'Q204', 'R211', 'J201', 'U811', 'U201'), ('J2', 'Q304', 'R311', 'J301', 'U812', 'U301')]:
    CASES.append(('%s INA + side' % pre, 'VOUT_%s_PRE' % pre, [[q4, '5']], P(rs, '1', 8), (rs, '1'), [[u, '10'], [uc, '1'], [uc, '20']], 2, 8))
    CASES.append(('%s INA - side' % pre, 'VOUT_%s' % pre, [[rs, '2']], P(con, '1', 8), (rs, '2'), [[u, '9'], [u, '8']], 2, 8))
for t, l, rs, con, u in [('12VD', 'L401', 'R410', 'J791', 'U813'), ('12VS', 'L501', 'R510', 'J792', 'U814'), ('5V', 'L601', 'R607', 'J793', 'U815')]:
    amps = {'12VD': 10, '12VS': 12, '5V': 5}[t]; m = {'12VD': 2, '12VS': 2, '5V': 5}[t]
    src = [[l, '2']]
    CASES.append(('%s INA + side' % t, 'VOUT_%s_PRE' % t, src, P(rs, '1', amps), (rs, '1'), [[u, '10']], m, amps))
    CASES.append(('%s INA - side' % t, 'VOUT_%s' % t, [[rs, '2']], P(con, '1', amps), (rs, '2'), [[u, '9'], [u, '8']], m, amps))
for pre, j, q1, rc, l, u in [('J1', J, 'Q201', 'R210', 'L201', 'U201'), ('J2', J2, 'Q301', 'R310', 'L301', 'U301')]:
    CASES.append(('%s LM5177 RCS SW side' % pre, j + pre + '_SW1', [[q1, '1'], [q1, '2'], [q1, '3']], P(rc, '1', 9), (rc, '1'), [[u, '36'], [u, '37']], 3, 9))
    CASES.append(('%s LM5177 RCS L side' % pre, j + pre + '_LA', [[rc, '2']], P(l, '1', 9), (rc, '2'), [[u, '38']], 3, 9))
for a, q1, q4, rc, ri, r2, u in [('A1', 'Q901', 'Q904', 'R906', 'R909', 'R910', 'U901'), ('A2', 'Q951', 'Q954', 'R956', 'R959', 'R960', 'U951')]:
    CASES.append(('%s RISNS + side' % a, A + a + '_ISP', [[q4, '5']], P(ri, '1', 5), (ri, '1'), [[u, '20']], 10, 5))
    CASES.append(('%s RISNS - side' % a, A + a + '_ISN', [[ri, '2']], P(r2, '1', 5), (ri, '2'), [[u, '19']], 10, 5))
out = []
for lab, net, src, sink, sp, probes, m, amps in CASES:
    r = I.solve(PCB, net, src, sink, probes=[list(sp)] + probes)
    pv = r['probe_mV']; ref = pv['%s.%s' % sp]
    shunt = m * amps
    errs = {k: round(v - ref, 2) for k, v in pv.items() if k != '%s.%s' % sp}
    print('%-26s shunt drop %5.1f mV | pin offset vs shunt pad (mV): %s  -> worst %.1f%% of reading' % (lab, shunt, errs, 100 * max(abs(v) for v in errs.values()) / shunt), flush=True)
    out.append((lab, shunt, errs))
json.dump(out, open('/tmp/ir/kelvin.json', 'w'))
