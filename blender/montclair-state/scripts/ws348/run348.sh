#!/bin/bash
set -o pipefail
cd /workspace/nj-scenes/montclair-state
CHAIN=${CHAIN:?}; OUTN=${OUTN:?}; TMPN=${OUTN%.blend}.new.blend; LOG=$(mktemp)
rm -f "$PWD/$TMPN"
DOORS=$PWD/scripts/ws303/doors303.json IDS=${IDS:?} CHAIN="$CHAIN" INF=${INF:-$PWD/montclair_state.blend} OUT=$PWD/$TMPN WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py > "$LOG" 2>&1
RC=$?
grep -E "F330|F332A|F333A|F333B|F339A|F339B|F339C|F340A|F340B|F340C|F341A|F341B|F342A|F342B|F342C|F344A|F344B|F344C|F344D|F345A|F345B|F346A|F346B|F346C|F346D|F347A|F347B|F347C|F348A|F348B|F348C|OFF208|POKE208|SAVED|MEM208 VmHWM|rror|Trace|WATCH|refused" "$LOG" | cut -c1-600
grep -q '^SAVED' "$LOG" && [ $RC -eq 0 ] && [ -s "$PWD/$TMPN" ] || { rm -f "$PWD/$TMPN"; echo "RUN348 FAILED rc=$RC (log $LOG)"; exit 1; }
mv -f "$PWD/$TMPN" "$PWD/$OUTN" || { echo "RUN348 FAILED install"; exit 1; }
rm -f "$LOG"
