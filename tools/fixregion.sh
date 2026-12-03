#!/bin/bash
# usage: fixregion.sh x0 y0 x1 y1 'priority-regex'   -> keeps result only if the open count drops and no new errors
cd /home/claude/gen; O=/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb
cp $O /tmp/fr_before.kicad_pcb
before=$(python3 drcsum.py 2>&1 | grep -oP '\d+(?= connections still)' | head -1)
python3 regionrip.py $1 $2 $3 $4 "$6" 2>&1 | grep removed
for i in 1 2; do python3 prune.py >/dev/null 2>&1; done
python3 drcsum.py >/dev/null 2>&1
python3 - "$5" <<'PY'
import re,sys
r=open('/tmp/drc.rpt').read(); un=[p for p in re.split(r"\n(?=\[)", r) if p.startswith("[unconnected_items]")]
pats=sys.argv[1].split(';')
def key(p):
    for i,pt in enumerate(pats):
        if re.search(pt,p): return i
    return len(pats)
un.sort(key=key)
open('/tmp/drc_pri.rpt','w').write("\n".join(un)+"\n")
PY
cp $O /tmp/rrn.kicad_pcb
MAXV=5 MAXP=8 SOFT=30 CLR=0.15 VIA_D=0.5 VIA_DR=0.25 python3 rrn.py /tmp/rrn.kicad_pcb /tmp/drc_pri.rpt 2>&1 | grep -v -i "warn\|leak" | grep -v "^   " | tr '\n' ' '; echo
cp /tmp/rrn.kicad_pcb $O
python3 dedup_vias.py >/dev/null 2>&1; python3 miniroute015.py 2 >/dev/null 2>&1; python3 direct.py >/dev/null 2>&1
for i in 1 2; do python3 dangvia.py >/dev/null 2>&1; python3 prune.py >/dev/null 2>&1; done
s=$(python3 drcsum.py 2>&1 | grep -vE "Warn|leak" | head -1); echo "$s"
after=$(echo "$s" | grep -oP '\d+(?= connections still)'); err=$(echo "$s" | grep -oP '^\d+')
if [ "$after" -lt "$before" ] && [ "$err" -le 1 ]; then echo "KEPT $before -> $after"; else cp /tmp/fr_before.kicad_pcb $O; echo "REVERTED ($before -> $after, err $err)"; fi
