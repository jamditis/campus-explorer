#!/bin/bash
# ws300: pre-release check (ws264 m5check via ws267 m5wrap) inside merge208's low-memory loader; no save
cd /workspace/nj-scenes/montclair-state
until ! pgrep -x blender >/dev/null && [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -ge ${GATE:-3000} ]; do sleep 3; done
echo "$(date +%T) GO $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)"
CHAIN=ws267/m5wrap267.py INF=${INF:-montclair_state.blend} OUT=/tmp/m5_nosave.blend WD_MIN=1200 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws208/merge208.py 2>&1 | grep -E "M5C264|rror|Trace|WATCH"
echo "done $(date +%T)"
