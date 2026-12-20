#!/bin/bash
# shoot.sh SITE POSES OUT SIZE : serve a built site and take the pictures
set -- "$1" "$(realpath $2)" "$(realpath -m $3)" "$4" "$5"; H=~/hlo-workers/hlo-ceroads; cd $H/campus-explorer
export PLAYWRIGHT_PATH=~/hlo-workers/ce/node-tools/node_modules SHOTS_LOCK=$H/shots.lock; mkdir -p $SHOTS_LOCK "$3"
P=$((8960 + RANDOM % 30)); (cd $H/$1 && exec python3 -m http.server $P --bind 127.0.0.1 >/dev/null 2>&1) & S=$!; sleep 1
timeout 280 nice -n 10 node tools/viewer-test/shots.mjs $(realpath $2) "$3" --size ${4:-1280x800} --gpu --timeout 5 --url http://127.0.0.1:$P/ 2>&1 | grep -v '^ *at ' | tail -${5:-5}; kill $S
