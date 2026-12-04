import sys, json
sys.path.insert(0, '/home/claude/gen')
import irdrop as I
PCB = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/power-distribution-pcb/manriix-power.kicad_pcb'
def P(ref, pins, amps):
    pins = pins.split(',')
    return [[ref, p, amps / len(pins)] for p in pins]
S = []
def path(name, net, src, sink):
    S.append((name, net, src, sink))
IN = '/Input protection/'
path('VBAT lug->Q101 (30A)', IN + 'VBAT_IN', [['J101', '1']], P('Q101', '1,2,3', 30))
path('Q101->shunts (30A)', 'VRP', [['Q101', '5']], P('R101', '1', 15) + P('R102', '1', 15))
path('shunts->Q102 (30A)', 'HS_SNS', [['R101', '4'], ['R102', '2']], P('Q102', '2', 30))
loads = [('J1', P('Q201', '5', 8.5)), ('J2', P('Q301', '5', 8.5)), ('12VD', P('Q401', '5', 6.3)), ('12VS', P('Q501', '5', 7.6)),
         ('5V', P('U601', '2', 1.5)), ('AUX1', P('Q901', '5', 6.3)), ('AUX2', P('Q951', '5', 6.3)),
         ('24V1', P('U701', '1,2,3,4,5', 6)), ('24V2', P('U711', '1,2,3,4,5', 6))]
for n, s in loads: path('VBUS Q102->%s' % n, 'VBUS', [['Q102', '3']], s)
J = '/Jetson-1 19 V buck-boost (LM5177)/'; J2 = '/Jetson-2 19 V buck-boost (LM5177)/'
for j, pre, q1, q2, q3, q4, rc, l, rs, con in [(J, 'J1', 'Q201', 'Q202', 'Q203', 'Q204', 'R210', 'L201', 'R211', 'J201'),
                                                (J2, 'J2', 'Q301', 'Q302', 'Q303', 'Q304', 'R310', 'L301', 'R311', 'J301')]:
    path(pre + ' SW1 FETs->RCS (9A)', j + pre + '_SW1', [[q1, '1'], [q1, '2'], [q1, '3']], P(rc, '1', 9))
    path(pre + ' RCS->L (9A)', j + pre + '_LA', [[rc, '4']], P(l, '1', 9))
    path(pre + ' L->SW2 FETs (9A)', j + pre + '_SW2', [[l, '2']], P(q4, '1,2,3', 9))
    path(pre + ' Q4->shunt (8A)', 'VOUT_%s_PRE' % pre, [[q4, '5']], P(rs, '1', 8))
    path(pre + ' shunt->XT30 (8A)', 'VOUT_%s' % pre, [[rs, '4']], P(con, '1', 8))
for t, q1, l, rs, con, amps in [('12VD', 'Q401', 'L401', 'R410', 'J791', 10), ('12VS', 'Q501', 'L501', 'R510', 'J792', 12)]:
    sh = '/12 /12 V %s rail (LM5145)/' % ('display' if t == '12VD' else 'sensor')
    sh = sh[3:]
    path(t + ' SW FET->L (%dA)' % amps, '/12 V %s rail (LM5145)/%s_SW' % ('display' if t == '12VD' else 'sensor', t), [[q1, '1'], [q1, '2'], [q1, '3']], P(l, '1', amps))
    path(t + ' L->shunt', 'VOUT_%s_PRE' % t, [[l, '2']], P(rs, '1', amps))
    path(t + ' shunt->XT30', 'VOUT_%s' % t, [[rs, '4']], P(con, '1', amps))
path('5V SW->L (5A)', '/5.1 V rail (TPS54560B)/5V_SW', [['U601', '8']], P('L601', '1', 5))
path('5V L->shunt', 'VOUT_5V_PRE', [['L601', '2']], P('R607', '1', 5))
path('5V shunt->XT30', 'VOUT_5V', [['R607', '4']], P('J793', '1', 5))
A = '/AUX programmable outputs (2 x LM51772)/'
for a, q1, q4, rc, l, ri, r2, ef, con in [('A1', 'Q901', 'Q904', 'R906', 'L901', 'R909', 'R910', 'U731', 'J731'), ('A2', 'Q951', 'Q954', 'R956', 'L951', 'R959', 'R960', 'U741', 'J741')]:
    path(a + ' SW1->RCS (8A)', A + a + '_SW1', [[q1, '1'], [q1, '2'], [q1, '3']], P(rc, '1', 8))
    path(a + ' RCS->L (8A)', A + a + '_LA', [[rc, '4']], P(l, '1', 8))
    path(a + ' L->SW2 FETs (8A)', A + a + '_SW2', [[l, '2']], P(q4, '1,2,3', 8))
    path(a + ' Q4->RISNS (5A)', A + a + '_ISP', [[q4, '5']], P(ri, '1', 5))
    path(a + ' RISNS->eFuse (5A)', 'VOUT_AUX%s_PRE' % a[1], [[ri, '4']], P(ef, '1,2,3,4,5', 5))
O = '/Outputs (common ports + eFuses)/'
for ch, u, j, amps in [('24V1', 'U701', 'J701', 6), ('24V2', 'U711', 'J711', 6), ('FAN', 'U721', 'J721', 1), ('AUX1', 'U731', 'J731', 5), ('AUX2', 'U741', 'J741', 5)]:
    path('eFuse %s out (%gA)' % (ch, amps), O + 'OUT_' + ch, [[u, '17'], [u, '18']], P(j, '1', amps))
path('GND returns->J102 (30A total)', 'GND', [['J102', '1']],
     P('J201', '2', 4.0) + P('J301', '2', 4.0) + P('J791', '2', 4.5) + P('J792', '2', 5.5) + P('J793', '2', 2.0) + P('J701', '2', 3.0) + P('J711', '2', 3.0) + P('J731', '2', 2.0) + P('J741', '2', 2.0))
only = sys.argv[2] if len(sys.argv) > 2 else ''
out = []
for name, net, src, sink in S:
    if only and only not in name: continue
    try:
        r = I.solve(PCB, net, src, sink)
    except SystemExit as e:
        r = {'error': str(e)}
    except Exception as e:
        r = {'error': repr(e)}
    r['path'] = name; out.append(r)
    hot = r.get('over_limit_cells(layer,max,x,y,count)', [])
    print('%-32s R=%7s mOhm  drop=%s mV  P=%s W  hot=%s' % (name, r.get('R_mohm'), r.get('drop_mV'), abs(r.get('P_W', 0)), hot), flush=True)
json.dump(out, open('/tmp/ir/result.json', 'w'), indent=1)
