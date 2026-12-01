#!/bin/bash
# ws295: a merge208 CHAIN -> $OUTN. Run in its own memory unit on Legion:
#   systemd-run --unit=ce295-$(date +%s) -p MemoryMax=10G -p Nice=10 --wait --collect --pipe -E OUTN=... -E CHAIN=... bash scripts/ws292/run292.sh
# Blender writes <name>.new.blend, which replaces $OUTN only when Blender exits 0 and merge208 prints SAVED.
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:?}; OUTN=${OUTN:?}; TMPN=${OUTN%.blend}.new.blend; LOG=$(mktemp)
rm -f "$PWD/$TMPN"
CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$TMPN WD_MIN=1200 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "F29[0-9]|OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-400
grep -q '^SAVED' "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$TMPN" ] || { rm -f "$PWD/$TMPN"; echo "RUN295 FAILED rc=$RC (log $LOG)"; exit 1; }
mv -f "$PWD/$TMPN" "$PWD/$OUTN" || { echo "RUN295 FAILED: could not install $OUTN (log $LOG)"; exit 1; }
rm -f "$LOG"
