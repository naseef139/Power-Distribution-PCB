#!/bin/bash
M=/mnt/user-data/outputs/Power-PCB/mechanical; O=/mnt/user-data/outputs/Power-PCB; B=$O/manriix-power_3D.step
cd /tmp; export PCB_TEX=/tmp/doc/pcb_tex_rgb.png
r() { xvfb-run -a python3 /home/claude/gen/render3d.py "$1" "/tmp/doc/$2.png" iso | grep -c wrote; }
r $M/assembly_chassis.step asm1
r $M/assembly_chassis.step,$B,$M/assembly_screws.step asm2
r $M/assembly_chassis.step,$B,$M/assembly_screws.step,$M/assembly_battery.step asm3
r $M/assembly_chassis.step,$B,$M/assembly_screws.step,$M/assembly_battery.step,$M/assembly_outputs.step,$M/assembly_fuses.step asm4
r $M/assembly_chassis.step,$B,$M/assembly_screws.step,$M/assembly_battery.step,$M/assembly_outputs.step,$M/assembly_fuses.step,$M/fan_bracket_exploded.step asm5
r $M/assembly_chassis.step,$B,$M/assembly_screws.step,$M/assembly_battery.step,$M/assembly_outputs.step,$M/assembly_fuses.step,$M/fan_bracket_assembly.step,$M/assembly_fanwire.step asm6
xvfb-run -a python3 /home/claude/gen/render3d.py $B,$M/fan_bracket_exploded.step /tmp/doc/fanx.png side | grep -c wrote
