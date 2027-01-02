#!/usr/bin/env bash
# Times or shoots sites that this machine serves on another machine's graphics card, with one command (README.md, "On another machine's graphics card").
#   bash tools/viewer-test/remote.sh [--on HOST] POSES.json OUTDIR http://127.0.0.1:PORT/ [BEFORE_URL] [options of shots.mjs, not --resume, --compare or --base]
# HOST: a name that ssh knows, with WSL, Windows Chrome and a graphics card (or SHOTS_HOST in the environment), or `here`. Left out: the script asks Legion, this machine and a4000
# how many places are free and takes one that has room. Numbers of two machines never compare: name the machine beside each time.
# When somebody uses HOST, the run does not start there or ends there, and the poses that are left are drawn here.
# One ssh session does it all: it keeps WSL open, carries the sites through a tunnel between the loopbacks, takes the tool there and brings the output folder back.
# The run takes a browser slot there (slot.mjs); one with a `frametime` pose has the machine alone. Nothing stays there but Playwright (shots.mjs --gpu).
set -euo pipefail
host=${SHOTS_HOST:-}; if [ "${1:-}" = --on ]; then host=${2:-}; shift 2 || true; fi
[ $# -ge 3 ] || { sed -n '2,6p' "$0" >&2; exit 2; }
poses=$1 out=$2 after=$3; shift 3
before=; case ${1:-} in http*) before=$1; shift;; esac
here=$(cd "$(dirname "$0")" && pwd) card=${SHOTS_CARD-none}; [ "$card" != none ] || { card=; for f in /dev/dri/renderD*; do [ ! -w "$f" ] || card=yes; done; } # a graphics card of this machine
# What a machine says when it is asked: "FREE WAITING", its free places and the runs that wait there; nothing when it does not answer or somebody uses it. Read from the line of slot.mjs.
ask='d=${SHOTS_LINE:-/tmp/campus-shots}; n=$(cat "$d/places" 2>/dev/null || echo 3); g=/mnt/c/ProgramData/jawn-fleet/heavy.json
if [ -e /proc/sys/fs/binfmt_misc/WSLInterop ] && ! tr -d " \r\n" < "$g" 2>/dev/null | grep -q "\"start\":true"; then exit 0; fi
run=0 wait=0; for t in "$d"/line/*; do if [ ! -e "$t" ] || flock -n -s "$t" true; then continue; fi; case $t in *.run.*) run=$((run + 1));; *) wait=$((wait + 1));; esac; done
echo "$((n > run + wait ? n - run - wait : 0)) $wait"'
says() { if [ "$1" = here ]; then bash -c "$ask"; else printf '%s\n' "$ask" | timeout 20 ssh -o BatchMode=yes -o ConnectTimeout=8 "$1" 'wsl.exe -u root -- bash -s places' 2>/dev/null | tr -d '\r'; fi; }
# Nobody named a machine: the first with a free place, Legion before this one, so that the checks that only run here find room, and a4000 last, since runs that measure time go there.
# None free: the one where the fewest wait. Times: a4000, or Legion when somebody uses a4000 or runs work there; then here, beside the others (slot.mjs TIMED_BESIDE).
choose() {
  local h list=(legion2025 ${card:+here} a4000) asked free wait least=; if grep -q '"frametime"' "$poses"; then list=(a4000 legion2025 ${card:+here}); fi
  asked=$(mktemp -d); for h in "${list[@]}"; do says "$h" > "$asked/$h" & done; wait
  host=
  for h in "${list[@]}"; do
    read -r free wait < "$asked/$h" || continue
    if [ "$free" -gt 0 ]; then host=$h; break; fi
    if [ -z "$least" ] || [ "$wait" -lt "$least" ]; then least=$wait host=$h; fi
  done
  rm -r -- "$asked"; [ -n "$host" ] || host=${card:+here}; [ -n "$host" ] || host=a4000
  echo "drawn on ${host/#here/this machine}" >&2
}
[ -n "$host" ] || choose
here() { local poses=$1 out=$2; shift 2; node "$here/shots.mjs" "$poses" "$out" --url "$after" ${before:+--before-url "$before"} --gpu "$@"; }
# nothing stays there to carry on, and there is no checkout there to take a build from
for o in "$@"; do case $o in --resume|--compare|--base) echo "remote.sh does not take $o: each run is a whole one, and the build before is a second URL" >&2; exit 2;; esac; done
case " $* " in *' --stall '*) ;; *) set -- "$@" --stall 3;; esac # a graphics card needs seconds for a step, and others wait
if [ "$host" = here ]; then here "$poses" "$out" "$@"; exit; fi
who=${SHOTS_WORKER:-$(pwd | sed -nE 's|.*-workers/([^/]+).*|\1|p')}; who=${who:-$(hostname)} # slot.mjs shares the slots out by worker
tunnel=() there=() port=$((20000 + RANDOM % 20000))
# the address of `1` as the browser there sees it: a port of this machine gets one on that loopback, any other address stays
reach() {
  if [[ $2 =~ ^http://(127\.0\.0\.1|localhost):([0-9]+)(/.*)?$ ]]; then
    curl -sf -o /dev/null "$2" || { echo "$2 does not answer here" >&2; exit 2; }
    tunnel+=(-R "127.0.0.1:$port:127.0.0.1:${BASH_REMATCH[2]}"); there+=("$1" "http://127.0.0.1:$port${BASH_REMATCH[3]:-/}"); port=$((port + 1))
  else there+=("$1" "$2"); fi
}
reach --url "$after"; [ -z "$before" ] || reach --before-url "$before"
pack=$(mktemp -d); trap 'rm -r -- "$pack"' EXIT
mkdir -p "$pack/tool/tools/viewer-test" "$out"; cp "$here"/{lib,shots,shots-run,slot}.mjs "$pack/tool/tools/viewer-test/"; cp "$poses" "$pack/poses.json"
# The output folder comes back as the last thing on standard output, as base64: what wsl.exe passes on is text. Standard input stays open for
# as long as this script lives: when it closes there, the run there ends and gives its slot back. ssh has a session of its own, so a signal that stops
# this script does not kill it before it has passed that on (Windows' sshd can miss a client that was killed). After a cut line the run there ends at --timeout.
{
  echo '{ set -u; dir=$(mktemp -d /tmp/campus-remote-XXXXXX); trap "rm -r -- \"$dir\"" EXIT; exec 4<&0; base64 -d <<"PACK" | tar -xz -C "$dir"'
  tar -cz -C "$pack" tool poses.json | base64; echo PACK
  # the guard there ends it when somebody uses the machine
  printf 'SHOTS_WORKER=%q PATH=/root/.local/lib/jawn-ops/current:$PATH jawn-ops heavy run --end --worker %q -- node "$dir/tool/tools/viewer-test/shots.mjs" "$dir/poses.json" "$dir/out" --gpu' "$who" "$who"
  printf ' %q' "${there[@]}" "$@"; echo ' < /dev/null >&2 & run=$!'
  echo '{ cat > /dev/null; kill -TERM $run; } <&4 2> /dev/null & line=$!'
  echo 'wait $run; code=$?; [ ! -d "$dir/out" ] || tar -cz -C "$dir" out | base64; echo "exit $code"; kill $line 2> /dev/null; exit $code; }'
} > "$pack/run.sh"
mkfifo "$pack/in"
setsid ssh -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 "${tunnel[@]}" "$host" 'wsl.exe -u root -- bash -s' < "$pack/in" > "$pack/back" & session=$!
exec 3> "$pack/in"; cat "$pack/run.sh" >&3
code=0; wait "$session" || code=$?
# PowerShell, the ssh shell of a4000, makes 1 of every exit code that is not 0, so the code also comes as the last line
tr -d '\r' < "$pack/back" > "$pack/text"; said=$(sed -n 's/^exit \([0-9]*\)$/\1/p' "$pack/text"); code=${said:-$code}; sed -i '/^exit /d' "$pack/text"
[ ! -s "$pack/text" ] || base64 -d "$pack/text" | { mkdir "$pack/now" && tar -xz -C "$pack/now" --strip-components=1 && cp -R "$pack/now/." "$out/"; }
# 69 (slot.mjs BUSY) or 143 (stopped there): somebody uses that machine. What is finished stays; the poses that are not go to this machine's own card, each with both of its
# builds, since two cards never draw one pair. Frame times do not move: they compare only on one machine.
if [[ $code = 69 || $code = 143 ]] && [ -n "$card" ] && ! grep -q '"frametime"' "$poses"; then
  node - "$poses" "$pack/now" "$pack/rest.json" "$@" <<'REST'
const fs = require('fs'), [, , poses, now, rest, ...options] = process.argv, only = options.includes('--only') ? options[options.indexOf('--only') + 1].split(',') : null, file = `${now}/progress.json`; // of this run: OUTDIR may hold an older one
const done = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')).done ?? {} : {}, all = JSON.parse(fs.readFileSync(poses, 'utf8'));
fs.writeFileSync(rest, JSON.stringify(all.filter(p => (!only || only.includes(p.name)) && !done[`compare/${p.name}`] && !done[`shot/${p.name}`])));
REST
  echo "$host is in use: the poses that are left go to this machine's own card" >&2
  [ "$(< "$pack/rest.json")" = '[]' ] || { mkdir "$pack/rest"; code=0; here "$pack/rest.json" "$pack/rest" "$@" || code=$?; find "$pack/rest" -maxdepth 1 -name '*.png' -exec cp -t "$out" {} +; }
fi
exit $code
