#!/bin/sh
# Makes the soundtrack again: ./run.sh SOUNDS [--again]   SOUNDS: the folder with the raw recordings CREDITS.md names
cd "$(dirname "$0")" && P=${PYTHON:-python3} && FX=$1 && shift || exit 1
nice "$P" mix.py "$FX" src "$@" && nice "$P" check.py
