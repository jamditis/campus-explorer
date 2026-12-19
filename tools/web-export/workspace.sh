#!/bin/bash
# Run a command with /workspace mapped to a folder of your own, for a host that has no /workspace (halo, a shared worker).
# The export and the session scripts (build_web.sh, scripts/wsNNN/run*.sh, ws208/merge208.py) read /workspace/nj-scenes and
# /workspace/opt/blender; this gives them those paths in a private mount namespace (bubblewrap), so nothing on the host
# changes and two users of one host can each have their own.
#   usage: WORKSPACE=<dir holding nj-scenes/ and opt/> tools/web-export/workspace.sh <command> [args]
#   example: WORKSPACE=~/hlo-workers/ce-base tools/web-export/workspace.sh env ONLY=t_0_0 bash tools/web-export/build_web.sh
set -eu
WS=${WORKSPACE:?set WORKSPACE to the folder holding nj-scenes/ and opt/}
[ -d "$WS/nj-scenes" ] && [ -x "$WS/opt/blender/blender" ] || { echo "workspace.sh: $WS needs nj-scenes/ and opt/blender/blender" >&2; exit 2; }
args=(--tmpfs / --dev /dev --proc /proc --bind /sys /sys --bind /tmp /tmp --bind /run /run)
for d in usr etc home opt var snap srv mnt media root; do [ -d /$d ] && [ ! -L /$d ] && args+=(--bind /$d /$d); done
for l in bin sbin lib lib64 lib32; do [ -L /$l ] && args+=(--symlink "$(readlink /$l)" /$l); done
args+=(--dir /workspace --bind "$WS/nj-scenes" /workspace/nj-scenes --bind "$WS/opt" /workspace/opt --chdir "$PWD")
exec bwrap "${args[@]}" "$@"
