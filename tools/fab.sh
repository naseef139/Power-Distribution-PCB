#!/bin/bash
# JLCPCB fabrication outputs: Gerbers (Protel extensions), Excellon drill, zip.
set -e
OUT=/mnt/user-data/outputs/Power-PCB
PCB=$OUT/manriix-power.kicad_pcb
G=/tmp/gerbers; rm -rf $G; mkdir -p $G
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --use-drill-file-origin -o $G/ $PCB >/dev/null 2>&1 || \
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask -o $G/ $PCB
kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o $G/ $PCB >/dev/null
mkdir -p $OUT/fab
rm -f $OUT/fab/manriix-power_gerbers_JLCPCB.zip
(cd $G && zip -q $OUT/fab/manriix-power_gerbers_JLCPCB.zip *)
ls $G
