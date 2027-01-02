#!/usr/bin/env bash
# run-find.sh <place>: every piece of one place, one browser slot for each piece, 600 spots a piece. A piece with its file is skipped; a failed piece stops the chain.
cd "$(dirname "$0")"
place=$1 n=$(python3 -I -c "import json;print(len(json.load(open('points-$1.json'))))")
for from in $(seq 0 600 $((n - 1))); do
  file=found/$place-$(printf %05d $from).json; [ -f $file ] && continue
  SHOTS=$([ $from = 0 ] && echo 3 || echo 0) node ../../viewer-test/slot.mjs taskset -c 0-3,16-19 node find.mjs $place $from 600 2>&1 | grep -E "found/|Error|context lost" | cut -c1-600
  [ -f $file ] || { echo "piece $place $from failed"; exit 1; }
done
echo "$place done"
