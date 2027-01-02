#!/bin/bash
# screen.sh NAME desk|phone: opens this visitor's screen, or opens it again after it was closed, and returns when it can be used
cd "$(dirname "$0")"; export SHOTS_WORKER=hlo-menu VISIT_MOST=60 VISIT_BIG=1
node phone.mjs "$1" look 2>/dev/null | grep -q 'see now' && { echo "$1 is open"; exit; }
setsid node bridge.mjs "$1" halo "$2" > "run/$1.out" 2>&1 < /dev/null &
timeout 570 bash -c "until grep -q -e listens -e gone run/$1.out; do sleep 1; done"; tail -n 1 "run/$1.out"
