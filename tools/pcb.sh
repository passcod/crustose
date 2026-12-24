#!/bin/sh
# Board pipeline. Writes crustose.kicad_pcb and crustose.kicad_pro in the repo.
#   pcb.sh place   build the placed board with its pours, and list courtyard, edge and hole problems
#   pcb.sh route   full: build, route (overwrites tools/pcb/routes.txt), then post. Takes a few minutes.
#   pcb.sh post    build, apply the stored tools/pcb/routes.txt, pour, label, stitch, check
# Run sch.sh first: the build reads tools/build/sch/net.net. route needs cargo (Rust).
set -e
. "$(dirname "$0")/common.sh"
B="$R/tools/build"
case "${1:-post}" in place|route|post) ;; *) echo "usage: $0 place|route|post" >&2; exit 2;; esac
kd sh -c 'python3 ../pcb/build.py placed.kicad_pcb | grep -v Debug; cp ../pcb/routing.kicad_pro placed.kicad_pro'
if [ "$1" = place ]; then
  kd kicad-cli pcb drc -o placed.rpt placed.kicad_pcb >/dev/null
  grep -A3 "courtyards_overlap\|edge_clearance\|hole_clearance\|hole_to_hole" "$B/placed.rpt" | grep -v "^--\|Local override\|Rule:" || true
  exit 0
fi
if [ "$1" = route ]; then
  (cd "$R/tools/pcb/router" && cargo build --release -q)
  kd sh -c 'python3 ../pcb/prep.py placed.kicad_pcb problem.txt | grep -v Debug'
  (cd "$B" && ../pcb/router/target/release/router problem.txt routed.txt "${PASSES:-90}" ${ROUTER:-200 0.5})   # passes, clash price cap, history step: try others if it gets stuck
  python3 "$R/tools/pcb/names.py" "$B/problem.txt" "$B/routed.txt" "$R/tools/pcb/routes.txt"
fi
kd sh -c 'python3 ../pcb/finish.py placed.kicad_pcb ../pcb/routes.txt routed.kicad_pcb | grep -v Debug && cp ../pcb/routing.kicad_pro routed.kicad_pro && kicad-cli pcb drc --severity-all -o drc.rpt routed.kicad_pcb >/dev/null'
kd sh -c 'python3 ../pcb/finalize.py && python3 ../pcb/models.py ../../crustose.kicad_pcb ../../customs.pretty | grep -v Debug'
kd sh -c 'mkdir -p /tmp/.config/kicad/10.0 && cp /usr/share/kicad/template/sym-lib-table /usr/share/kicad/template/fp-lib-table /tmp/.config/kicad/10.0/ && cd ../.. && kicad-cli pcb drc --severity-all --schematic-parity -o tools/build/drc-repo.rpt crustose.kicad_pcb >/dev/null'
echo "--- DRC with schematic parity (tools/build/drc-repo.rpt)"
grep -E "^\[" "$B/drc-repo.rpt" | sed 's/(.*//' | sort | uniq -c | sort -rn || true
grep "unconnected pads\|Footprint errors" "$B/drc-repo.rpt"
kd python3 ../pcb/audit.py ../../crustose.kicad_pcb | grep -v Debug
