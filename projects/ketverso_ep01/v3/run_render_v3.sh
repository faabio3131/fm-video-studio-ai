#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
mkdir -p out_v3
printf 'STARTED %s\n' "$(date -u +%FT%TZ)" > out_v3/render.status
trap 'rc=$?; echo "EXIT_CODE=$rc $(date -u +%FT%TZ)" >> out_v3/render.status' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# Three independent chapter render workers; each chapter can be resumed independently.
seq 1 21 | xargs -P 3 -I{} bash -c 'python render_v3.py one "$1" > "out_v3/chapter_$(printf "%02d" "$1").log" 2>&1' _ '{}'
python render_v3.py >> out_v3/assembly.log 2>&1
