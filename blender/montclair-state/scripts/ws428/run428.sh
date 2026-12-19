#!/bin/bash
# Apply a ws428 fix chain to the main .blend (ws208/merge208.py), saving under a new name.
# On a host with no /workspace, run it through tools/web-export/workspace.sh (see RUNBOOK.md).
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:?}; OUTN=${OUTN:?}; TMPN=${OUTN%.blend}.new.blend; LOG=$(mktemp)
rm -f "$PWD/$TMPN"
DOORS=$PWD/scripts/ws303/doors303.json IDS=${IDS:-none} CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$TMPN WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "^F[A-Z0-9_]+ |OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-600
grep -q "^SAVED" "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$TMPN" ] || { rm -f "$PWD/$TMPN"; echo "RUN428 FAILED rc=$RC (log $LOG)"; exit 1; }
mv -f "$PWD/$TMPN" "$PWD/$OUTN" || { echo "RUN428 FAILED install"; exit 1; }
rm -f "$LOG"
