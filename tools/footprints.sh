#!/bin/sh
# Regenerate the drawn footprints in customs.pretty and the simple VRML models in 3d/.
# (MountingHole and ToolingHole in customs.pretty are hand-made, not generated.)
set -e
. "$(dirname "$0")/common.sh"
for f in "$R"/tools/gen/fp_*.py; do
  n=$(sed -n "s/^name = '\(.*\)'/\1/p" "$f")
  python3 "$f" "$R/customs.pretty/$n.kicad_mod" && echo "$n"
done
kd python3 ../pcb/gen3d.py ../../3d
