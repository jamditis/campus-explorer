#!/bin/bash
# ws279: f279a on main as a merge208 CHAIN -> $OUTN. IDS = comma list of door ids in doors279.json.
# Run it in its own memory unit on Legion:
#   systemd-run --unit=cemain-job-$(date +%s) -p MemoryMax=10G -p Nice=10 --wait --collect --pipe -E IDS=... -E OUTN=... bash scripts/ws279/run279.sh
# Exits non-zero unless Blender exits 0 and merge208 prints SAVED; the output file is removed first.
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:-ws279/f279a.py}; OUTN=${OUTN:?}; LOG=$(mktemp)
rm -f "$PWD/$OUTN"
DOORS=$PWD/scripts/ws279/doors279.json IDS=${IDS:?} CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$OUTN WD_MIN=1200 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "F279|OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-400
grep -q '^SAVED' "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$OUTN" ] || { echo "RUN279 FAILED rc=$RC (log $LOG)"; exit 1; }
rm -f "$LOG"
