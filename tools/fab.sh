#!/bin/sh
# Fab outputs in fab/: gerbers and drill files, assembly drawing, JLCPCB BOM and CPL, and a full-assembly
# BOM and CPL (every part fitted, manufacturer part numbers) in fab/pcbway/ for other assemblers.
set -e
. "$(dirname "$0")/common.sh"
rm -f "$R"/fab/gerbers/*
kd sh -c 'cd ../.. && kicad-cli pcb export gerbers --no-protel-ext -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o fab/gerbers/ crustose.kicad_pcb >/dev/null && kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o fab/gerbers/ crustose.kicad_pcb >/dev/null && kicad-cli pcb export pdf --mode-single --scale 0 --black-and-white -l F.Fab,Edge.Cuts -o fab/assembly-top.pdf crustose.kicad_pcb >/dev/null && python3 tools/pcb/fab.py crustose.kicad_pcb fab && python3 tools/pcb/fab_pcbway.py crustose.kicad_pcb fab/pcbway'
