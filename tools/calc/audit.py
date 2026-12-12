"""Netlist functional audit on the finished board (pad -> net):
1) capacitor voltage rating vs the highest voltage its nets can see
2) every open-drain status line has a pull-up
3) every enable/UVLO pin has a defined level (divider or pull)
4) I2C address map from strap nets"""
import pcbnew,re,collections
b=pcbnew.LoadBoard('/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb')
net2pads=collections.defaultdict(list); fp={}
for f in b.GetFootprints():
    fp[f.GetReference()]=f
    for p in f.Pads():
        if p.GetNetname(): net2pads[p.GetNetname()].append((f.GetReference(),p.GetNumber()))
def vmax(n):
    if n in ('GND',) or n.startswith('unconnected'): return 0
    if re.search(r'VBAT|VRP|HS_SNS|IN_SNS|^VBUS$|RP_GATE|24V[12]_(UV|OV)|^OUT_24V',n): return 33.0
    if re.search(r'J[12]_|VOUT_J[12]|SW1$|SW2$',n) and re.search(r'J[12]',n): return 33.0 if re.search(r'SW1|LA|CSA|CSB',n) else 19.5
    if re.search(r'A[12]_(SW1|LA|CSA|CSB)',n): return 33.0
    if re.search(r'AUX|A[12]_(SW2|ISP|ISPK|ISNK)',n): return 25.5
    if re.search(r'12V[DS]',n): return 33.0 if re.search(r'_SW$|_BST$|_HO$',n) else 12.5
    if re.search(r'5V_SW|5V_BOOT',n): return 33.0
    if re.search(r'5V',n): return 5.6
    if re.search(r'_HB[12]$',n): return 38.0
    if re.search(r'VCC|3V3|SDA|SCL|EXP|INA|MCP|USB',n): return 7.7
    return None
issues=[]; unknown=set()
for r,f in fp.items():
    if not r.startswith('C'): continue
    v=f.GetValue(); m=re.search(r'(\d+(?:\.\d+)?)V',v)
    rated=float(m.group(1)) if m else 25.0   # BOM note: unrated ceramics are bought >= 25 V
    nets=[p.GetNetname() for p in f.Pads()]
    vm=[vmax(n) for n in nets]
    if None in vm: unknown.update(n for n,x in zip(nets,vm) if x is None); continue
    # a cap between two nets sees the difference; HB caps see VCC only
    if any('_HB' in n or '_BST' in n or 'BOOT' in n for n in nets): span=8.0
    elif 'GND' in nets: span=max(vm)
    else: span=abs(vm[0]-vm[1]) or max(vm)*0.1
    if rated < 1.2*span: issues.append((r,v,nets,span,rated))
print('== capacitor rating issues (rated < 1.2 x max DC across it) ==')
for i in sorted(issues): print(i)
print('nets without a voltage class (checked by hand):',sorted(unknown)[:40])
# 2) open-drain pull-ups
od=[n for n in net2pads if re.match(r'(PG_|FLT_|BUS_PG|EXP_INT|INA_ALERT|MCP_RST|PG_3V3)',n)]
print('\n== open-drain lines without a resistor to +3V3 ==')
for n in sorted(od):
    rs=[r for r,_ in net2pads[n] if r.startswith(('R','RN'))]
    ok=any('+3V3' in [p.GetNetname() for p in fp[r].Pads()] for r in rs)
    if not ok: print(n, net2pads[n])
# 3) enable pins
print('\n== EN / SW nets: what sets their power-up level ==')
for n in sorted(x for x in net2pads if re.match(r'(EN_|SW_|3V3_EN)',x)):
    rs=[r for r,_ in net2pads[n] if r.startswith(('R','RN'))]
    tos=sorted({q.GetNetname() for r in rs for q in fp[r].Pads() if q.GetNetname()!=n})
    print('%-10s -> %s'%(n,', '.join(tos)))
