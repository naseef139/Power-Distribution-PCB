#!/bin/bash
# linkfix.sh x0 y0 x1 y1 netfilter  REF PAD tx ty : rip small nets in window, inner-link the target, re-route the rest; keep only if better
cd /home/claude/gen; O=/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb
cp $O /tmp/lf_before.kicad_pcb
before=$(python3 drcsum.py 2>&1 | grep -oP '\d+(?= connections still)' | head -1)
python3 regionrip.py $1 $2 $3 $4 "$5" 2>&1 | grep removed
for i in 1 2; do python3 prune.py >/dev/null 2>&1; done
python3 innerlink.py $6 $7 $8 $9 2>&1 | grep -v -i "warn\|leak"
python3 drcsum.py >/dev/null 2>&1; cp /tmp/drc.rpt /tmp/drc_c.rpt; cp $O /tmp/rrn.kicad_pcb
MAXV=5 MAXP=8 SOFT=30 CLR=0.15 VIA_D=0.5 VIA_DR=0.25 timeout 1200 python3 rrn.py /tmp/rrn.kicad_pcb /tmp/drc_c.rpt 2>/dev/null | grep -v "^   " | tr '\n' ' '; echo; cp /tmp/rrn.kicad_pcb $O
python3 dedup_vias.py >/dev/null 2>&1; python3 miniroute015.py 2 >/dev/null 2>&1; python3 direct.py >/dev/null 2>&1
for i in 1 2; do python3 dangvia.py >/dev/null 2>&1; python3 prune.py >/dev/null 2>&1; done
s=$(python3 drcsum.py 2>&1 | grep -vE "Warn|leak" | head -1); echo "$s" | cut -c1-90
after=$(echo "$s" | grep -oP '\d+(?= connections still)'); err=$(echo "$s" | grep -oP '^\d+')
if [ "$after" -lt "$before" ] && [ "$err" -eq 0 ]; then echo "KEPT $before -> $after"; else cp /tmp/lf_before.kicad_pcb $O; echo "REVERTED ($before -> $after, err $err)"; fi
