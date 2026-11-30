#!/bin/bash
# ws291: f279a (door cut, doors279.json by IDS) as a merge208 CHAIN -> $OUTN.
# Run it in its own memory unit on Legion:
#   systemd-run --unit=cemain-job-$(date +%s) -p MemoryMax=10G -p Nice=10 --wait --collect --pipe -E IDS=... -E OUTN=... bash scripts/ws291/run291.sh
# Exits non-zero unless Blender exits 0 and merge208 prints SAVED; Blender writes <name>.new.blend, which replaces $OUTN only then,
# so a failed run leaves no new file and keeps the last good one.
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:-ws279/f279a.py ws291/f291a.py}; OUTN=${OUTN:?}; TMPN=${OUTN%.blend}.new.blend; LOG=$(mktemp)
rm -f "$PWD/$TMPN"
GROUND=${GROUND:-$PWD/scripts/ws291/ground291.json} DOORS=$PWD/scripts/ws279/doors279.json IDS=${IDS:?} CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$TMPN WD_MIN=1200 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "F279|F280|F291A|OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-400
grep -q '^SAVED' "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$TMPN" ] || { rm -f "$PWD/$TMPN"; echo "RUN291 FAILED rc=$RC (log $LOG)"; exit 1; }
mv -f "$PWD/$TMPN" "$PWD/$OUTN" || { echo "RUN291 FAILED: could not install $OUTN (log $LOG)"; exit 1; }
rm -f "$LOG"
