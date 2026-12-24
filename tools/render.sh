#!/bin/sh
# 3D renders in fab/. Needs KiCad's stock 3D models (the docker image has none):
#   KICAD3D=/path/to/kicad-packages3D sh tools/render.sh   (or /usr/share/kicad/3dmodels on a KiCad install)
# The render copy swaps two models the library lacks for close stand-ins (QFN-60 -> QFN-56,
# SOIC-8-EP 3.3 -> 3.81 pad) and shows the not-fitted parts.
set -e
. "$(dirname "$0")/common.sh"
: "${KICAD3D:?set KICAD3D to a directory of KiCad stock 3D models (Package_DFN_QFN.3dshapes/...)}"
W="$R/tools/build/r3d"; rm -rf "$W"; mkdir -p "$W"
cp "$R/crustose.kicad_pcb" "$R/crustose.kicad_pro" "$W/"; cp -r "$R/3d" "$W/"
sed -i \
 -e "s|(attr through_hole dnp)|(attr through_hole)|" \
 -e "s|QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm.step|QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm.step|" \
 -e "s|SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm.step|SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm.step|" \
 "$W/crustose.kicad_pcb"
k -e KICAD10_3DMODEL_DIR=/m -v "$KICAD3D:/m:ro" "$IMAGE" sh -c '
cd r3d; r() { kicad-cli pcb render --quality high "$@" crustose.kicad_pcb 2>&1 | grep -i "err\|not found" | sort -u | head; }
for side in top bottom; do r --side $side --floor -w 2400 -h 1400 --zoom 1.15 -o render-$side.png; done
r --rotate "-35,0,-25" --floor -w 2400 -h 1600 -o render-iso.png
for side in left right; do r --side $side -w 3200 -h 1600 --zoom 2.2 -o render-$side.png; done
r --rotate "-60,0,60" --floor -w 2400 -h 1600 --zoom 1.25 -o render-left-iso.png
r --rotate "-60,0,-60" --floor -w 2400 -h 1600 --zoom 1.25 -o render-right-iso.png
r --rotate "-50,0,180" --floor -w 2000 -h 1200 --zoom 1.3 -o render-topedge.png'
for side in left right; do convert "$W/render-$side.png" -trim -bordercolor white -border 60 "$W/render-$side.png"; done   # ImageMagick: crop edge views to the board
cp "$W"/render-*.png "$R/fab/"
