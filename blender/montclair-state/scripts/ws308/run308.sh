#!/bin/bash
# ws305: merge208 CHAIN runner (as ws303/run303.sh) -> $OUTN.
# On the box: plain run with the 1.5 GB MemAvailable watchdog (ws33/wd.sh).
# Exits non-zero unless Blender exits 0 and merge208 prints SAVED; Blender writes <name>.new.blend, which replaces $OUTN only then,
# so a failed run leaves no new file and keeps the last good one.
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:-ws279/f279a.py}; OUTN=${OUTN:?}; TMPN=${OUTN%.blend}.new.blend; LOG=$(mktemp)
rm -f "$PWD/$TMPN"
DOORS=$PWD/scripts/ws303/doors303.json IDS=${IDS:?} CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$TMPN WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "F279|F280|F303|F304|F305|F306A|F306B|F306C|F307A|F307B|F307C|F308A|OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-400
grep -q '^SAVED' "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$TMPN" ] || { rm -f "$PWD/$TMPN"; echo "RUN307 FAILED rc=$RC (log $LOG)"; exit 1; }
mv -f "$PWD/$TMPN" "$PWD/$OUTN" || { echo "RUN307 FAILED: could not install $OUTN (log $LOG)"; exit 1; }
rm -f "$LOG"
