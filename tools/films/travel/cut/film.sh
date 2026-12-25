#!/bin/bash
# film.sh OUTDIR W H [film.mjs options]: one run of the browser that films the travel film's shots, under the lock all films share.
D=$(cd "$(dirname "$0")" && pwd)
exec "${PYTHON:-python3}" - "$D" "$@" <<'PY'
import fcntl, os, sys
D, out, w, h, *rest = sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.dirname(D)))
import machine
out = machine.folder(os.path.relpath(os.path.abspath(out), machine.WORK)); lock = open(machine.LOCK, 'a'); fcntl.flock(lock, fcntl.LOCK_EX); os.set_inheritable(lock.fileno(), True)
a = machine.node(D + '/film.mjs', os.environ.get('PLAN', D + '/../shots.json'), out, machine.SITE, w, h, *rest); os.execvp(a[0], a)
PY
