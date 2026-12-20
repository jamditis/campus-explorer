#!/bin/bash
# fv.sh SITE : phone first-view numbers of a built site
P=$((8991 + RANDOM % 30)); (cd ~/hlo-workers/hlo-ceroads/$1 && exec python3 -m http.server $P --bind 127.0.0.1 >/dev/null 2>&1) & S=$!; sleep 1
timeout 55 nice -n 10 node ~/hlo-workers/hlo-ceroads/work/firstview.mjs http://127.0.0.1:$P/ ~/hlo-workers/hlo-ceroads/$1 2>&1 | tail -4 | cut -c1-600; kill $S
