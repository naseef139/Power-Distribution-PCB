#!/bin/bash
# usage: finish_v4.sh session.ses  -> start from the pre-routed v4 board, import routing, clean up, DRC summary
set -e
cd /home/claude/gen; export PYTHONHASHSEED=0
O=/mnt/user-data/outputs/Power-PCB
cp /tmp/v4_prerouted.kicad_pcb $O/manriix-power.kicad_pcb
python3 post.py "$1" 2>&1 | grep -vE "Warn|leak" | grep -E "^placement|^imported|^necked|^widened|^power|^stitch|violations"
python3 fixopen.py 2>&1 | grep -vE "Warn|leak" | tail -2
python3 miniroute.py 3 2>&1 | grep -vE "Warn|leak" | grep -E "pass|Found" | tail -3
python3 -c "
import pcbnew, neck
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); print('necked', neck.neck(b)); b.Save(P)" 2>&1 | grep necked
python3 dedup_vias.py 2>&1 | grep removed
python3 prune.py 2>&1 | grep pruned
python3 lugzone.py 2>&1 | grep -vE "Warn|leak" | head -1
python3 drcsum.py 2>&1 | grep -vE "Warn|leak"
