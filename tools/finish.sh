#!/bin/bash
# usage: finish.sh session.ses   -> full layout clean-up, fab files, 3D, figures, guide
set -e
cd /home/claude/gen; export PYTHONHASHSEED=0
O=/mnt/user-data/outputs/Power-PCB
python3 check.py | grep -E "pins checked"
kicad-cli sch export pdf -o $O/manriix-power_schematic.pdf $O/manriix-power.kicad_sch >/dev/null 2>&1
rm -f /tmp/schp-*; pdftoppm -r 110 -png $O/manriix-power_schematic.pdf /tmp/schp
python3 - <<'PY'
import glob, re
from PIL import Image, ImageOps
for f in sorted(glob.glob('/tmp/schp-*.png')):
    n = int(re.search(r'-(\d+)\.png', f).group(1)); im = Image.open(f).convert('RGB')
    bb = ImageOps.invert(im.convert('L')).point(lambda v: 255 if v > 20 else 0).getbbox()
    if bb: im = im.crop((max(bb[0]-10, 0), max(bb[1]-10, 0), min(bb[2]+10, im.size[0]), min(bb[3]+10, im.size[1])))
    im.save('/tmp/doc/sch-%d.png' % n)
PY
python3 bom.py
python3 rules.py
python3 build_pcb.py 2>&1 | grep -E "placed|COULD|Error"
python3 post.py "$1" 2>&1 | grep -vE "Warn|leak" | grep -E "^placement|^imported|^necked|^widened|^power|^stitch|violations"
python3 fixopen.py 2>&1 | grep -vE "Warn|leak"
python3 miniroute.py 3 2>&1 | grep -vE "Warn|leak" | grep -E "pass|Found"
python3 -c "
import pcbnew, neck
P='/mnt/user-data/outputs/Power-PCB/manriix-power.kicad_pcb'; b=pcbnew.LoadBoard(P); print('necked', neck.neck(b)); b.Save(P)" 2>&1 | grep necked
python3 dedup_vias.py 2>&1 | grep removed
python3 prune.py 2>&1 | grep pruned
python3 lugzone.py 2>&1 | grep -vE "Warn|leak" | head -1
python3 drcsum.py 2>&1 | grep -vE "Warn|leak"
bash fab.sh > /dev/null
python3 jlc_bom.py 2>&1 | grep -v Warn
python3 figs_pcb.py 2>&1 | grep -E '"tracks"'
python3 figs.py | tail -1
./make3d.sh 2>&1 | grep -E "wrote|could" | head
python3 thermal.py | tail -1
python3 doc.py | tail -1
