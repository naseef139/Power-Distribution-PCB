#!/bin/bash
# STEP export with the downloaded 3D models + renders (board alone and with the fan bracket)
set -e
O=/mnt/user-data/outputs/Power-PCB
sed -E 's|\(model "\$\{KICAD[0-9]+_3DMODEL_DIR\}/([^"]*)\.wrl"|(model "/tmp/3d/\1.step"|' $O/manriix-power.kicad_pcb > /tmp/step_board.kicad_pcb
cp $O/manriix-power.kicad_pro /tmp/step_board.kicad_pro
kicad-cli pcb export step -f -o $O/manriix-power_3D.step /tmp/step_board.kicad_pcb 2>&1 | grep -i "could not" | head -3 || true
python3 /home/claude/gen/pretty.py top /tmp/pt_big.png 14 /tmp/doc/pcb_tex.png >/dev/null
python3 -c "
from PIL import Image
im=Image.open('/tmp/doc/pcb_tex.png'); im=im.resize((2048,int(2048*im.size[1]/im.size[0])),Image.LANCZOS)
bg=Image.new('RGB',im.size,(18,52,38)); bg.paste(im,(0,0),im); bg.save('/tmp/doc/pcb_tex_rgb.png')"
python3 /home/claude/gen/fan_bracket.py 2>/dev/null | tail -1
cd /tmp
PCB_TEX=/tmp/doc/pcb_tex_rgb.png xvfb-run -a python3 /home/claude/gen/render3d.py $O/manriix-power_3D.step /tmp/doc/pcb3d.png iso iso2 | grep wrote
PCB_TEX=/tmp/doc/pcb_tex_rgb.png xvfb-run -a python3 /home/claude/gen/render3d.py $O/manriix-power_3D.step,$O/mechanical/fan_bracket_assembly.step /tmp/doc/cool.png iso side | grep wrote
