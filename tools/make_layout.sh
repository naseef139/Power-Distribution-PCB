#!/bin/bash
# usage: make_layout.sh session.ses  -> board, fab files, figures, guide
set -e
cd /home/claude/gen
export PYTHONHASHSEED=0
python3 rules.py
python3 build_pcb.py 2>&1 | grep -E "placed|Error"
python3 post.py "$1" 2>&1 | grep -vE "Warn|leak" | grep -E "^placement|^imported|^necked|^widened|^power|^stitch|violations"
bash fab.sh >/dev/null
python3 jlc_bom.py 2>&1 | grep -v Warn
python3 figs_pcb.py 2>&1 | grep -vE "Warn|leak" | grep -E "drc_summary|tracks"
python3 doc.py 2>&1 | tail -1
