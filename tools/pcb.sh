#!/bin/sh
# Board pipeline. Writes crustose.kicad_pcb and crustose.kicad_pro in the repo.
#   pcb.sh place   build the placed, unrouted board and list courtyard and edge problems
#   pcb.sh post    re-apply tools/pcb/crustose.ses (placement and routing) and the post-route steps
#   pcb.sh route   full: build, autoroute with Freerouting (overwrites crustose.ses), then post
# Run sch.sh first: the build reads tools/build/sch/net.net.
# route needs Java and the Freerouting 2.6.0 jar: FREEROUTING=/path/to/freerouting-2.6.0-executable.jar
# Freerouting is not deterministic: after a route, check the USB pair (patch.py TWEAKS) and that any tweaks
# say "ok", not "SKIPPED"; redo them for the new routing if not.
set -e
. "$(dirname "$0")/common.sh"
B="$R/tools/build"
case "${1:-post}" in
place)
  kd sh -c 'python3 ../pcb/build.py try.kicad_pcb | tail -4; cp ../pcb/routing.kicad_pro try.kicad_pro; kicad-cli pcb drc -o try.rpt try.kicad_pcb >/dev/null'
  grep -A3 "courtyards_overlap\|edge_clearance\|hole_clearance\|hole_to_hole" "$B/try.rpt" | grep -v "^--\|Local override\|Rule:" || true
  exit 0;;
route)
  kd sh -c 'python3 ../pcb/build.py crustose.kicad_pcb | tail -3 && cp ../pcb/routing.kicad_pro crustose.kicad_pro && python3 ../pcb/dsn.py crustose.kicad_pcb crustose.dsn >/dev/null'
  (cd "$B" && python3 ../pcb/dsnfix.py crustose.dsn)
  : "${FREEROUTING:?set FREEROUTING to the freerouting-2.6.0 executable jar}"
  (cd "$B" && java -jar "$FREEROUTING" -de crustose.dsn -do ../pcb/crustose.ses -mp "${PASSES:-50}" \
     --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true > fr.log 2>&1)
  grep -o "final score.*" "$B/fr.log" | head -1;;
post)
  [ -f "$B/crustose.kicad_pcb" ] || kd python3 ../pcb/build.py crustose.kicad_pcb | tail -3;;
*) echo "usage: $0 place|post|route" >&2; exit 2;;
esac
kd sh -c 'python3 ../pcb/ses.py crustose.kicad_pcb ../pcb/crustose.ses routed.kicad_pcb | grep -i silk; python3 ../pcb/patch.py routed.kicad_pcb routed.kicad_pcb && python3 ../pcb/stitch.py routed.kicad_pcb routed.kicad_pcb | tail -3 && cp ../pcb/routing.kicad_pro routed.kicad_pro && kicad-cli pcb drc --severity-all -o drc.rpt routed.kicad_pcb >/dev/null'
kd sh -c 'python3 ../pcb/finalize.py && python3 ../pcb/models.py ../../crustose.kicad_pcb ../../customs.pretty'
kd sh -c 'mkdir -p /tmp/.config/kicad/10.0 && cp /usr/share/kicad/template/sym-lib-table /usr/share/kicad/template/fp-lib-table /tmp/.config/kicad/10.0/ && cd ../.. && kicad-cli pcb drc --severity-all --schematic-parity -o tools/build/drc-repo.rpt crustose.kicad_pcb >/dev/null'
echo "--- DRC with schematic parity (tools/build/drc-repo.rpt)"
grep -E "^\[" "$B/drc-repo.rpt" | sed 's/(.*//' | sort | uniq -c | sort -rn
grep "unconnected pads\|Footprint errors" "$B/drc-repo.rpt"
