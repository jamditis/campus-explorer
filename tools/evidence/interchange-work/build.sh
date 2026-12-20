#!/bin/bash
# build.sh : edge heights, paint, blend, (tiles with EXPORT=1) for the interchange area
set -e; H=~/hlo-workers/hlo-ceroads; C=$H/campus-explorer; D=$H/data; PY=$H/venv/bin/python; export PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd $C; mkdir -p $D/interchange $H/out; ln -sfn ../us46/lidar.npz $D/interchange/lidar.npz
$PY blender/scripted/network.py interchange 2>&1 | grep -v Warn
if [ "$EDGE" = 1 ]; then
  cp tools/evidence/dump_tiles.mjs tools/web-export/_dump.mjs
  B=$($PY -c "import json;f=json.load(open('blender/scripted/interchange/footprint.json'))['footprint'];x=[p[0] for p in f];y=[p[1] for p in f];print(min(x)-20,min(y)-20,max(x)+20,max(y)+20)")
  (cd tools/web-export; node _dump.mjs $H/work/edge $B ${TILES:-../../models/main} --no-instances | tail -1); rm tools/web-export/_dump.mjs
  $PY blender/scripted/edge.py interchange $H/work/edge 2>&1 | grep -v Warn
fi
rm -f $D/authored/authored_interchange*; $PY blender/scripted/paint.py $D --areas interchange 2>&1 | grep -v Warn | tail -5
nice -n 10 ~/hlo-workers/ce-base/opt/blender/blender -t 8 -b --factory-startup --python-exit-code 1 --python blender/scripted/build.py -- $D $H/ws/nj-scenes/montclair-state/vn.blend --areas interchange > $H/work/build.log 2>&1 || { tail -20 $H/work/build.log; exit 1; }
grep '^SW' $H/work/build.log | tail -30
