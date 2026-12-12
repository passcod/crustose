#!/bin/sh
# Generate the schematic and symbol library, run ERC, export the netlist the board build reads.
# Writes crustose.kicad_sch and library.kicad_sym in the repo; ERC report in tools/build/sch/erc.rpt.
set -e
. "$(dirname "$0")/common.sh"
rm -rf "$R/tools/build/sch"; mkdir -p "$R/tools/build/sch/_libs"
kd sh -c 'python3 ../gen/customs.py /usr/share/kicad/symbols sch/_libs/Customs.kicad_sym && python3 ../gen/design.py sch' | tail -2
kd sh -c 'cd sch && kicad-cli sch erc --severity-all -o erc.rpt crustose.kicad_sch >/dev/null; kicad-cli sch export netlist --format kicadsexpr -o net.net crustose.kicad_sch >/dev/null'
grep -E "ERC messages|Errors" "$R/tools/build/sch/erc.rpt" || true
cp "$R/tools/build/sch/crustose.kicad_sch" "$R/crustose.kicad_sch"
cp "$R/tools/build/sch/_libs/Customs.kicad_sym" "$R/library.kicad_sym"
