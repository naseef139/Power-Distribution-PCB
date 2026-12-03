#!/bin/bash
# iterate: DRC -> rip-up/reroute, keep the best board
B=$1; N=${2:-6}
best=99999
for i in $(seq 1 $N); do
  python3 -c "
import pcbnew,re
b=pcbnew.LoadBoard('$B'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('$B')
pcbnew.WriteDRCReport(b,'/tmp/drc_rr.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)
r=open('/tmp/drc_rr.rpt').read(); print('UNC', re.search(r'Found (\d+) unconnected',r).group(1), 'CLR', len(re.findall(r'^\[clearance\]',r,re.M)))" 2>/dev/null | grep UNC > /tmp/rr_state
  read _ unc _ clr < /tmp/rr_state; echo "pass $i: unconnected $unc clearance $clr"
  if [ "$unc" -lt "$best" ]; then best=$unc; cp $B /tmp/rr_best.kicad_pcb; fi
  [ "$unc" -eq 0 ] && break
  python3 rr.py $B /tmp/drc_rr.rpt 2>&1 | grep -E "routed|Error|Trace"
done
echo "best $best"
