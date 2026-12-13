#!/bin/sh
# Generate the schematic and symbol library, run ERC, export the netlist the board build reads.
# Writes crustose.kicad_sch and library.kicad_sym in the repo; ERC report in tools/build/sch/erc.rpt.
set -e
. "$(dirname "$0")/common.sh"
rm -rf "$R/tools/build/sch"; mkdir -p "$R/tools/build/sch/_libs"
kd sh -c 'python3 ../gen/customs.py /usr/share/kicad/symbols sch/_libs/Customs.kicad_sym && python3 ../gen/design.py sch' | tail -2
cp "$R/tools/build/sch/crustose.kicad_sch" "$R/crustose.kicad_sch"
cp "$R/tools/build/sch/_libs/Customs.kicad_sym" "$R/library.kicad_sym"
# ERC and netlist from the repo copy, which sits beside the project's own library tables; the stock
# tables are installed for kicad-cli so every symbol is checked against its library
kd sh -c 'mkdir -p /tmp/.config/kicad/10.0 && cp /usr/share/kicad/template/sym-lib-table /usr/share/kicad/template/fp-lib-table /tmp/.config/kicad/10.0/ && cd ../.. && kicad-cli sch erc --severity-all -o tools/build/sch/erc.rpt crustose.kicad_sch >/dev/null; kicad-cli sch export netlist --format kicadsexpr -o tools/build/sch/net.net crustose.kicad_sch >/dev/null'
grep -E "ERC messages" "$R/tools/build/sch/erc.rpt"
