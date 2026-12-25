#!/bin/bash
# run.sh [stem,stem|all|-] : render the named stems, mix, check, pictures
cd "$(dirname "$0")"; PY=${PYTHON:-python3}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
{ [ "$1" = all ] && nice $PY prog/render.py src .
  [ "$1" != all ] && [ "$1" != - ] && nice $PY prog/render.py src . --only "$1"
  nice $PY prog/mix.py . && nice $PY prog/check.py . --pics; echo done; } > run.log 2>&1
