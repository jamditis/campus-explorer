#!/usr/bin/env bash
# Shoots or times sites on whichever graphics card of the fleet is free, from any machine, with one command (README.md, "On another machine's graphics card").
#   bash tools/viewer-test/remote.sh [--on HOST | --stay HOST] POSES.json OUTDIR URL [BEFORE_URL] [options of shots.mjs, not --resume, --compare or --base]
# URL: a site that this machine serves (http://127.0.0.1:PORT/) or any other. HOST: halo, legion2025, a4000, `here`, or a name that ssh knows with WSL, Windows Chrome and a card.
# No name: the script asks which of the three has a free place. A run that waits in a line moves to a machine that gets free, also one that began with --on; --stay keeps it.
# Frame times never move once one is taken, nor with a name. Numbers of two machines never compare: name the machine beside each time.
# One ssh session does it all: it carries the sites through a tunnel between the loopbacks, takes the tool there, keeps WSL open and brings the output folder back.
# The run takes a browser slot there (slot.mjs). Nothing stays there but Playwright.
set -euo pipefail
host=${SHOTS_HOST:-} stay=; case ${1:-} in --on|--stay) [ "$1" = --on ] || stay=yes; host=${2:-}; shift 2 || true;; esac; named=$host
only_ask=; if [ "${1:-}" = --free ]; then only_ask=yes; set -- /dev/null /dev/null -; fi # says the machine with a free place for a picture and ends: 1 when there is none
[ $# -ge 3 ] || { sed -n '2,7p' "$0" >&2; exit 2; }
poses=$1 out=$2 after=$3; shift 3
before=; case ${1:-} in http*) before=$1; shift;; esac
# nothing stays there to carry on, and there is no checkout there to take a build from
for o in "$@"; do case $o in --resume|--compare|--base) echo "remote.sh does not take $o: each run is a whole one, and the build before is a second URL" >&2; exit 2;; esac; done
case " $* " in *' --stall '*) ;; *) set -- "$@" --stall 3;; esac # a graphics card needs seconds for a step, and others wait
self=$(cd "$(dirname "$0")" && pwd) me=${SHOTS_SELF:-$(hostname -s)}
card=${SHOTS_CARD-none}; [ "$card" != none ] || { card=; for f in /dev/dri/renderD*; do [ ! -w "$f" ] || card=yes; done; } # a graphics card of this machine
timed=; if grep -q '"frametime"' "$poses"; then timed=yes; fi
who=${SHOTS_WORKER:-$(pwd | sed -nE 's|.*-workers/([^/]+).*|\1|p')}; who=${who:-$(hostname)} # slot.mjs shares the slots out by worker
# a signal ends the run where it works; then its finished pictures come back as after every run, and this script ends with 143
node_run= stop=; trap 'stop=yes; [ -z "$node_run" ] || kill -TERM "$node_run" 2> /dev/null || true' TERM INT HUP
pack=$(mktemp -d); trap 'rm -r -- "$pack"' EXIT

# ---- which machine ----
# What a machine says when it is asked: "FREE WAITING WORKING", its free places, the runs that wait and those that work; nothing when somebody uses it. Read from the line of slot.mjs.
ask='d=${SHOTS_LINE:-/tmp/campus-shots}; n=$(cat "$d/places" 2>/dev/null || echo 3); g=/mnt/c/ProgramData/jawn-fleet/heavy.json
if [ -e /proc/sys/fs/binfmt_misc/WSLInterop ] && ! tr -d " \r\n" < "$g" 2>/dev/null | grep -q "\"start\":true"; then exit 0; fi
run=0 wait=0; for t in "$d"/line/*; do if [ ! -e "$t" ] || flock -n -s "$t" true; then continue; fi; case $t in *.alone.run.*) run=$((run + 1)) n=0;; *.run.*) run=$((run + 1));; *) wait=$((wait + 1));; esac; done
over=0; if [ ! -e /proc/sys/fs/binfmt_misc/WSLInterop ] && [ -z "${SHOTS_LINE:-}" ]; then over=$(awk -v n="$(nproc)" "{ print int(\$1 - n) }" /proc/loadavg); fi # halo: more wants to run than it has threads
if [ "$over" -gt 0 ]; then n=0 wait=$((wait + over)); fi
echo "$((n > run + wait ? n - run - wait : 0)) $wait $run"'
bash_on() { case $1 in halo) echo 'bash -s';; *) echo 'wsl.exe -u root -- bash -s';; esac; } # halo is a Linux machine
says() { if [ "$1" = here ]; then bash -c "$ask"; else printf '%s\n' "$ask" | timeout 20 ssh -o BatchMode=yes -o ConnectTimeout=8 "$1" "$(bash_on "$1") places" 2>/dev/null | tr -d '\r'; fi; }
# choose FREE NOT...: sets `host` to the first machine with room, but for those named after it; fails when there is none, or, with FREE empty, takes the shortest line.
# The two desktops stand before halo, which has the other workers' builds and checks. With more work than threads halo has no free place, and what is over counts as runs that wait.
# Those want a card that nobody works on, a4000 first. On Legion and halo, which are never alone, such a run starts beside the others (slot.mjs TIMED_BESIDE); halo is the last one for them.
choose() {
  local h only_free=$1 list=(legion2025 a4000 halo) free wait run least= best=; shift; [ -z "$timed" ] || list=(a4000 legion2025)
  rm -rf -- "$pack/asked"; mkdir "$pack/asked"; for h in "${list[@]}"; do case " $* " in *" $h "*) ;; *) says "${h/#$me/here}" > "$pack/asked/$h" & done_asking+=($!);; esac; done; wait "${done_asking[@]}" || true; done_asking=()
  for h in "${list[@]}"; do
    [ -s "$pack/asked/$h" ] && read -r free wait run < "$pack/asked/$h" || continue
    if [ "$free" -gt 0 ] && { [ -z "$timed" ] || [ $((run + wait)) = 0 ]; }; then host=$h; return; fi
    if [ -z "$least" ] || [ $((wait + run)) -lt "$least" ]; then least=$((wait + run)) best=$h; fi
  done
  [ -z "$only_free" ] || return 1
  case " $* " in *' halo '*) ;; *) [ -z "$timed" ] || best=${best:-halo};; esac
  case " $* " in *' here '*) ;; *) best=${best:-${card:+here}};; esac
  case " $* " in *' a4000 '*) ;; *) best=${best:-a4000};; esac
  [ -n "$best" ] && host=$best
}
done_asking=()

# ---- one run on one machine ----
# the address of `1` as the browser there sees it: a port of this machine gets one on that loopback, any other address stays
reach() {
  if [[ $2 =~ ^http://(127\.0\.0\.1|localhost):([0-9]+)(/.*)?$ ]]; then
    curl -sf -o /dev/null "$2" || { echo "$2 does not answer here" >&2; exit 2; }
    tunnel+=(-R "127.0.0.1:$port:127.0.0.1:${BASH_REMATCH[2]}"); there+=("$1" "http://127.0.0.1:$port${BASH_REMATCH[3]:-/}"); port=$((port + 1))
  else there+=("$1" "$2"); fi
}
at_work='^(--gpu:|browser |Chrome )'
# Whether the run stands in a line, by the last thing that shots.mjs said of it
waits() { grep -E "^waiting for (one of|the machine alone)|$at_work" "$1/said" 2> /dev/null | tail -1 | grep -q '^waiting'; }
# Whether another machine may take the run: not once a frame time is taken, which `done` says
may_move() { if [ -n "$timed" ]; then [ -z "$named" ] && [ -z "$some" ] && ! grep -qE "$at_work" "$1/said" 2> /dev/null; else [ -z "$stay" ]; fi; }
# Waits for the run `1` in the folder `2`. While it stands in a line the others are asked once a minute, as no machine tells another that a place is free; one with room gets it (`next`).
attend() {
  local nap; next=
  while [ -z "$stop" ] && kill -0 "$1" 2> /dev/null; do
    sleep "${SHOTS_LOOK:-60}" 3>&- & nap=$!; wait -n "$1" "$nap" || true; kill "$nap" 2> /dev/null || true
    if [ -z "$stop$next" ] && kill -0 "$1" 2> /dev/null && may_move "$2" && waits "$2"; then
      local was=$host; if choose free "$was" 3>&-; then next=$host; if waits "$2"; then echo "moves from the line on $was to $next" >&2; return 1; fi; next=; fi; host=$was
    fi
  done
}
# Waits until the run `1` has ended, also when a signal comes meanwhile: `code`
finish() { while :; do code=0; wait "$1" || code=$?; kill -0 "$1" 2> /dev/null || break; done; }
# PLAYWRIGHT_PATH of a Linux machine with a card: where nothing else is installed, Playwright stays in ~/.cache/campus-shots/pw, as it does on Windows
playwright='[ -n "${PLAYWRIGHT_PATH:-}" ] || [ -d /opt/node-tools/node_modules ] || { export PLAYWRIGHT_PATH=$HOME/.cache/campus-shots/pw/node_modules; [ -d "$PLAYWRIGHT_PATH/playwright-core" ] || npm install --no-save --no-package-lock --no-audit --no-fund --silent --prefix "${PLAYWRIGHT_PATH%/*}" playwright-core@1.65.1 >&2; }'
# draw POSES FOLDER options: the run on `host`; what comes back lies in FOLDER/now, `code` is its exit code
draw() {
  local list=$1 dir=$2 session tunnel=() there=() port=$((20000 + RANDOM % 20000)); shift 2; mkdir "$dir"; code=0
  if [ "$host" = here ] || [ "$host" = "$me" ]; then
    [ "$host" != halo ] || eval "$playwright"
    local card_here=(--gpu); if [ -n "${SHOTS_AUTO:-}" ]; then card_here=(); export CAMPUS_HERE=1; fi # shots.mjs gave the run away and nobody asked for --gpu: software when the card does not draw
    node "$self/shots.mjs" "$list" "$dir/now" --url "$after" ${before:+--before-url "$before"} "${card_here[@]}" "$@" < /dev/null > >(trap '' INT TERM HUP; tee "$dir/said") 2> >(trap '' INT TERM HUP; tee "$dir/said2" >&2) & session=$! node_run=$!; [ -z "$stop" ] || kill -TERM "$node_run" 2> /dev/null || true # a signal that came before it ran
    attend "$session" "$dir" || kill -TERM "$session" 2> /dev/null || true
    finish "$session"; node_run=; return
  fi
  reach --url "$after"; [ -z "$before" ] || reach --before-url "$before"
  mkdir -p "$dir/tool/tools/viewer-test"; cp "$self"/{lib,shots,shots-run,slot}.mjs "$dir/tool/tools/viewer-test/"; cp "$list" "$dir/poses.json"
  # The output folder comes back as the last thing on standard output, as base64: what wsl.exe passes on is text. Standard input stays open for
  # as long as this script lives: when it closes there, the run there ends and gives its slot back. ssh has a session of its own, so a signal that stops
  # this script does not kill it before it has passed that on (Windows' sshd can miss a client that was killed). After a cut line the run there ends at --timeout.
  {
    echo '{ set -u; dir=$(mktemp -d /tmp/campus-remote-XXXXXX); trap "rm -r -- \"$dir\"" EXIT; exec 4<&0; base64 -d <<"PACK" | tar -xz -C "$dir"'
    tar -cz -C "$dir" tool poses.json | base64; echo PACK
    if [ "$host" = halo ]; then echo "$playwright"; printf 'SHOTS_WORKER=%q' "$who"
    else printf 'SHOTS_WORKER=%q PATH=/root/.local/lib/jawn-ops/current:$PATH jawn-ops heavy run --end --worker %q --' "$who" "$who"; fi # the guard there ends it when somebody uses the machine
    printf ' node "$dir/tool/tools/viewer-test/shots.mjs" "$dir/poses.json" "$dir/out" --gpu'
    printf ' %q' "${there[@]}" "$@"; echo ' < /dev/null >&2 & run=$!'
    echo '{ cat > /dev/null; kill -TERM $run; } <&4 2> /dev/null & line=$!'
    echo 'wait $run; code=$?; [ ! -d "$dir/out" ] || tar -cz -C "$dir" out | base64; echo "exit $code"; kill $line 2> /dev/null; exit $code; }'
  } > "$dir/run.sh"
  mkfifo "$dir/in"
  setsid ssh -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 "${tunnel[@]}" "$host" "$(bash_on "$host")" < "$dir/in" > "$dir/back" 2> >(trap '' INT TERM HUP; sed -u 's/\r$//' | tee "$dir/said" >&2) & session=$!
  exec 3> "$dir/in"; { cat "$dir/run.sh" >&3; } 2> /dev/null || true
  attend "$session" "$dir" || true
  exec 3>&- # the run there is over, or it ends now
  finish "$session"
  # PowerShell, the ssh shell of a4000, makes 1 of every exit code that is not 0, so the code also comes as the last line
  tr -d '\r' < "$dir/back" > "$dir/text"; local said; said=$(sed -n 's/^exit \([0-9]*\)$/\1/p' "$dir/text"); code=${said:-$code}; sed -i '/^exit /d' "$dir/text"
  [ ! -s "$dir/text" ] || base64 -d "$dir/text" | { mkdir "$dir/now" && tar -xz -C "$dir/now" --strip-components=1; }
}

if [ -n "$only_ask" ]; then choose free || exit 1; echo "${host/#$me/here}"; exit; fi

# ---- from machine to machine until every pose has its picture ----
mkdir -p "$out"; cp "$poses" "$pack/poses.json"; list=$pack/poses.json next= some= not=()
if [ -z "$host" ]; then choose ''; elif [ "$host" = here ] && [ "$me" = halo ]; then host=halo; fi
for ((n = 1; ; n++)); do
  [ -z "$stop" ] || { code=143; break; }
  echo "drawn on ${host/#here/this machine}" >&2
  draw "$list" "$pack/$n" "$@"
  # what is finished stays; the first part also brings its lists
  if [ -d "$pack/$n/now" ]; then if [ -z "$some" ]; then cp -R "$pack/$n/now/." "$out/"; else find "$pack/$n/now" -maxdepth 1 -name '*.png' -exec cp -t "$out" {} +; fi; fi
  [ -z "$stop" ] || { code=143; break; }
  # 69 (slot.mjs BUSY) or 143 (stopped there): somebody uses that machine, or the run moves. The poses that are left are drawn elsewhere, each with both of its builds, since two cards never draw one pair.
  [[ $code = 69 || $code = 143 ]] || break
  node - "$list" "$pack/$n/now" "$pack/rest$n.json" "$@" <<'REST'
const fs = require('fs'), [, , poses, now, rest, ...options] = process.argv, only = options.includes('--only') ? options[options.indexOf('--only') + 1].split(',') : null, file = `${now}/progress.json`; // of this run: OUTDIR may hold an older one
const done = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')).done ?? {} : {}, all = JSON.parse(fs.readFileSync(poses, 'utf8')), left = all.filter(p => (!only || only.includes(p.name)) && !done[`compare/${p.name}`] && !done[`shot/${p.name}`]);
fs.writeFileSync(rest, JSON.stringify(left)); if (Object.keys(done).length || fs.existsSync(`${now}/frametime.json`)) fs.writeFileSync(`${rest}.some`, '');
REST
  [ ! -e "$pack/rest$n.json.some" ] || some=yes
  [ -n "$next" ] || may_move "$pack/$n" || [ -z "$timed$stay" ] || break
  list=$pack/rest$n.json; [ "$(< "$list")" != '[]' ] || { code=0; break; }
  if [ -n "$next" ]; then host=$next; else echo "$host is in use: the poses that are left are drawn elsewhere" >&2; not+=("$host"); [ "$n" -lt 9 ] || break; choose '' "${not[@]}" || break; fi
  # the names that are done are no longer in the list
  args=(); while [ $# -gt 0 ]; do if [ "$1" = --only ]; then shift 2; else args+=("$1"); shift; fi; done; set -- "${args[@]}"
done
exit "$code"
