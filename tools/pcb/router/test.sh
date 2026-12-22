#!/bin/sh
# Tests: small boards with known answers, then boards/*, routed from scratch and checked by KiCad.
# Each must come out twice the same, fully connected, without DRC errors, and within the limits in its board.json.
set -e
R=$(cd "$(dirname "$0")" && pwd); cd "$R"
IMAGE=${KICAD_IMAGE:-kicad/kicad:10.0.8}
cargo test --release -q; cargo build --release -q
for d in boards/*/; do
  n=$(basename "$d"); O="$R/target/boards/$n"; mkdir -p "$O"; echo "--- $n"
  k() { docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$R:/r" -w "/r/target/boards/$n" "$IMAGE" "$@"; }
  k python3 /r/kicad/export.py /r/$d/placed.kicad_pcb /r/$d/board.json problem.txt
  target/release/router "$O/problem.txt" "$O/routed.txt" & A=$!
  target/release/router "$O/problem.txt" "$O/again.txt" >/dev/null & B=$!
  wait $A; wait $B; cmp "$O/routed.txt" "$O/again.txt"
  cp "$d/placed.kicad_pro" "$O/routed.kicad_pro"
  k sh -ec "python3 /r/kicad/apply.py /r/$d/placed.kicad_pcb /r/$d/board.json problem.txt routed.txt routed.kicad_pcb
    kicad-cli pcb drc --severity-error --exit-code-violations -o drc.rpt routed.kicad_pcb
    python3 /r/kicad/measure.py routed.kicad_pcb /r/$d/board.json fill.txt" || { cat "$O/drc.rpt"; exit 1; }
  target/release/router measure "$O/fill.txt"
done
echo "all good"
