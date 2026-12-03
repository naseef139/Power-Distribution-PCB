#!/bin/bash
# post-autoroute clean-up for the 6-layer board; prints the DRC summary after each stage
cd /home/claude/gen; O=/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb
s(){ python3 drcsum.py 2>&1 | grep -vE "Warn|leak" | head -1 | cut -c1-90; }
tidy(){ python3 dedup_vias.py >/dev/null 2>&1; for i in 1 2; do python3 dangvia.py >/dev/null 2>&1; python3 prune.py >/dev/null 2>&1; done; }
python3 thermalpad.py >/dev/null 2>&1
python3 miniroute015.py 3 >/dev/null 2>&1; tidy; echo "mini:   $(s)"
python3 direct.py >/dev/null 2>&1; python3 stitchfix.py >/dev/null 2>&1; tidy; echo "direct: $(s)"
for k in 1 2; do
  cp /tmp/drc.rpt /tmp/drc_c.rpt; cp $O /tmp/rrn.kicad_pcb; cp ${O%.kicad_pcb}.kicad_pro /tmp/rrn.kicad_pro
  MAXV=5 MAXP=8 SOFT=30 CLR=0.15 VIA_D=0.5 VIA_DR=0.25 timeout 1500 python3 rrn.py /tmp/rrn.kicad_pcb /tmp/drc_c.rpt >/dev/null 2>&1; cp /tmp/rrn.kicad_pcb $O
  tidy; echo "rrn$k:   $(s)"
done
python3 direct.py >/dev/null 2>&1; python3 stitchfix.py >/dev/null 2>&1; tidy; echo "final:  $(s)"
