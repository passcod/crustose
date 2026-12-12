# Sourced by the other scripts. Everything runs in the KiCad 10 docker image, repo mounted at /r.
R=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=${KICAD_IMAGE:-kicad/kicad:10.0.8}
mkdir -p "$R/tools/build"
k() { docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$R:/r" -w /r/tools/build "$@"; }
kd() { k "$IMAGE" "$@"; }
