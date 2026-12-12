#!/bin/sh
# JLCPCB outputs in fab/: gerbers and drill files, assembly drawing, BOM and CPL.
set -e
. "$(dirname "$0")/common.sh"
rm -f "$R"/fab/gerbers/*
kd sh -c 'cd ../.. && kicad-cli pcb export gerbers --no-protel-ext -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o fab/gerbers/ crustose.kicad_pcb >/dev/null && kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o fab/gerbers/ crustose.kicad_pcb >/dev/null && kicad-cli pcb export pdf -l F.Fab,Edge.Cuts -o fab/assembly-top.pdf crustose.kicad_pcb >/dev/null && python3 tools/pcb/fab.py crustose.kicad_pcb fab'
