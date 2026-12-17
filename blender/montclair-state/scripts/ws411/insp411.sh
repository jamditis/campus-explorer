#!/bin/bash
# usage: insp411.sh script.py file.blend out
cd /workspace/nj-scenes/montclair-state
INF=$PWD/$2 WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws411/$1 > $3 2>&1
echo "rc=$?" >> $3
