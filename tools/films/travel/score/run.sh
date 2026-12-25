#!/bin/bash
# Makes the soundtrack again: run.sh PIANO SRC OUT   PIANO: the recordings of the first film (tools/teaser/sound), SRC: the ones CREDITS.md names
D=$(cd "$(dirname "$0")" && pwd); P=${PYTHON:-python3}; mkdir -p "$3"
nice "$P" "$D/trio.py" "$1" "$2" "$3" && nice "$P" -W ignore "$D/check.py" "$1" "$2" "$3"
