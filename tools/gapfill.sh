#!/bin/bash
# route every unconnected pair in /tmp/drc.rpt with routepair (explicit endpoints), one process each
cd /home/claude/gen; O=/mnt/user-data/outputs/Power-PCB
python3 drcsum.py >/dev/null 2>&1; cp /tmp/good.kicad_pro $O/manriix-power.kicad_pro
python3 - <<'P' > /tmp/gaps.txt
import re
r=open('/tmp/drc.rpt').read()
for it in re.split(r"\n(?=\[)", r):
    if not it.startswith('[unconnected'): continue
    pts=re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (?:Track|Pad|Via|Zone)[^\[]*\[([^\]]+)\]",it)
    if len(pts)==2 and 'Zone' not in it: print(pts[0][2],pts[0][0],pts[0][1],pts[1][0],pts[1][1])
P
while read n ax ay bx by; do echo -n "$n ($ax,$ay)-($bx,$by): "; WTR=${WTR:-0.2} VD=0.45 VDR=0.2 timeout 300 python3 routepair.py "$n" 10 0.1 $ax $ay $bx $by 2>&1 | grep -v leak | tail -1; cp /tmp/good.kicad_pro $O/manriix-power.kicad_pro; done < /tmp/gaps.txt
