#!/usr/bin/env bash
# Builds the site (site.sh) of this checkout on the machine of the fleet with the most free processors, and brings it back.
#   bash tools/web-export/site_on.sh [--on HOST] [--commit REF] [OUT]          (default OUT: _site in the checkout)
# What is built: the files as they stand here, also those that are not committed. --commit REF: that commit instead, whatever stands here.
# A commit of main that the run "site" on GitHub has built (kept for one day) is fetched and not built again.
# HOST: halo, legion2025, a4000, shitbox or `here`. Without a name the script asks all four. Legion and a4000 are left out while somebody uses them (jawn-ops heavy).
# halo is left out while it has more work than threads, and a build there takes one of its browser places (slot.mjs).
# Each machine keeps some build folders with their caches in ~/.cache/campus-site. Only files that differ from those in OUT come back, and OUT changes once the whole site is here and its sums are right.
set -euo pipefail
host=${SITE_HOST:-} ref=
while :; do case ${1:-} in --on) host=$2; shift 2;; --commit) ref=$2; shift 2;; -*) sed -n '2,8p' "$0" >&2; exit 2;; *) break;; esac; done
R=$(cd "$(dirname "$0")/../.." && pwd); out=$(realpath -m "${1:-$R/_site}"); cd "$R"
export LC_ALL=C
me=${SITE_SELF:-$(hostname -s)} who=${SHOTS_WORKER:-$(sed -nE 's|.*-workers/([^/]+).*|\1|p' <<< "$R")}; who=${who:-$me} repo=jamditis/campus-explorer
pack=$(mktemp -d); trap 'rm -r -- "$pack"' EXIT; trap 'exit 143' TERM INT HUP
t0=$(date +%s); say() { echo "site_on: $* ($(($(date +%s) - t0)) s)" >&2; }
sums() { (cd "$1" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum); }

# ---- what is built: a commit that GitHub has, and what this checkout adds to it ----
if [ -n "$ref" ]; then head=$(git rev-parse "$ref^{commit}"); else head=$(git rev-parse HEAD); fi
base=$head; [ -n "$(git branch -r --contains "$head" 2> /dev/null | head -1)" ] || base=$(git merge-base "$head" origin/main)
if [ -n "$ref" ]; then git diff --binary --no-ext-diff "$base" "$head" > "$pack/patch"; : > "$pack/new"
else git diff --binary --no-ext-diff "$base" > "$pack/patch"; git ls-files -z --others --exclude-standard > "$pack/new"; fi

# puts the site in the folder `1` in the place of OUT
place() { mkdir -p "$(dirname "$out")"; rm -rf -- "$out.site_on-old"; [ ! -e "$out" ] || mv -- "$out" "$out.site_on-old"; mv -- "$1" "$out"; rm -rf -- "$out.site_on-old"; say "$out: $(find "$out" -type f | wc -l) files of ${head:0:8}$([ ! -s "$pack/patch" ] && [ ! -s "$pack/new" ] || echo ' with changes')"; }
if [ -z "$host" ] && [ ! -s "$pack/patch" ] && [ ! -s "$pack/new" ]; then
  run=$(gh api "repos/$repo/actions/artifacts?name=site&per_page=50" --jq "[.artifacts[] | select(.expired == false and .workflow_run.head_sha == \"$head\")][0].workflow_run.id // empty" 2> /dev/null || true)
  if [ -n "$run" ]; then
    say "GitHub has built ${head:0:8}: run $run"; mkdir -p "$(dirname "$out")"; rm -rf -- "$out.site_on-new"; mkdir "$out.site_on-new"
    if gh run download "$run" --repo "$repo" --name site --dir "$pack/got" && tar -xf "$pack/got/site.tar" -C "$out.site_on-new" --strip-components=1; then place "$out.site_on-new"; exit; fi
    rm -rf -- "$out.site_on-new"; say 'the download failed, so it is built'
  fi
fi

# ---- where ----
bash_on() { case $1 in halo | shitbox) echo 'bash -s';; *) echo 'wsl.exe -u root -- bash -s';; esac; }
# "FREE PLACES": threads that nobody uses, a build counted as 8 from its first second, and build folders that are free; nothing when somebody uses the machine or its memory is short
ask='g=/mnt/c/ProgramData/jawn-fleet/heavy.json d=$HOME/.cache/campus-site; if [ -e /proc/sys/fs/binfmt_misc/WSLInterop ] && ! tr -d " \r\n" < "$g" 2>/dev/null | grep -q "\"start\":true"; then exit 0; fi
n=$(nproc) all=$(( ($(nproc) + 11) / 12 )); busy=0; for ((k = 1; k <= all; k++)); do [ ! -e "$d/$k/lock" ] || flock -n "$d/$k/lock" true || busy=$((busy + 1)); done
awk -v n="$n" -v busy="$busy" -v all="$all" "/^MemAvailable/ { mem = \$2 / 1e6 } END { getline < \"/proc/loadavg\"; used = \$1 > 8 * busy ? \$1 : 8 * busy; if (mem > 8) printf \"%d %d\\n\", n - used, all - busy }" /proc/meminfo'
says() { if [ "$1" = "$me" ]; then bash -c "$ask"; else printf '%s\n' "$ask" | timeout 20 ssh -o BatchMode=yes -o ConnectTimeout=8 "$1" "$(bash_on "$1") places" 2> /dev/null | tr -d '\r'; fi; }
# sets `host` to the machine with the most free threads; one where every build folder is in use comes last. Not those named after it
choose() {
  local h free places best= most=-100000; host=
  for h in legion2025 halo a4000 shitbox; do case " $* " in *" $h "*) rm -f "$pack/says-$h";; *) says "$h" > "$pack/says-$h" &;; esac; done; wait
  for h in legion2025 halo a4000 shitbox; do
    [ -s "$pack/says-$h" ] && read -r free places < "$pack/says-$h" || continue
    if [ "$h" = halo ] && [ "$free" -le 0 ]; then say "halo has more work than threads"; continue; fi
    say "$h: $free threads free, $places build folders free"; [ "$places" -gt 0 ] || free=$((free - 1000))
    if [ "$free" -gt "$most" ]; then most=$free best=$h; fi
  done
  host=$best; [ -n "$host" ]
}

# ---- the build there ----
work='set -euo pipefail; top=$HOME/.cache/campus-site all=$(( ($(nproc) + 11) / 12 )) d=; mkdir -p "$top"
for ((k = 1; k <= all; k++)); do mkdir -p "$top/$k"; exec 8> "$top/$k/lock"; if flock -n 8; then d=$top/$k; break; fi; done
if [ -z "$d" ]; then echo "waiting for a build folder" >&2; d=$top/1; exec 8> "$d/lock"; flock 8; fi
S=$d/src; [ -d "$S/.git" ] || { git init -q "$S"; git -C "$S" remote add origin "https://github.com/$repo.git"; }; cd "$S"
git reset -q --hard 2> /dev/null || true; git clean -fdqx -e node_modules; git fetch -q --depth 1 origin "$base"; git checkout -q --detach FETCH_HEAD
[ ! -s "$in/patch" ] || git apply --whitespace=nowarn "$in/patch"; [ ! -e "$in/new.tar" ] || tar -xf "$in/new.tar"
lock=$(sha256sum tools/web-export/package-lock.json | cut -c1-16); [ "$(cat "$d/npm" 2> /dev/null)" = "$lock" ] || { npm ci --no-audit --no-fund --silent --prefix tools/web-export >&2; echo "$lock" > "$d/npm"; }
# what another build folder has made is not made again; site.sh takes the parts away that it does not use
mkdir -p "$d/cache"; for o in "$top"/*/cache; do [ "$o" = "$d/cache" ] || cp -aln "$o/." "$d/cache/" 2> /dev/null || true; done
find "$d/cache" -name "*.part" -delete # what another build still writes is not shared
in_place=; [ -z "$place" ] || [ ! -e tools/viewer-test/slot.mjs ] || in_place="node tools/viewer-test/slot.mjs" # on halo a build takes one of the places that the browsers have
LOD_CACHE=$d/cache $in_place bash tools/web-export/site.sh "$d/site" >&2
export LC_ALL=C; cd "$d/site"; find . -type f -print0 | sort -z | xargs -0 sha256sum > "$in/sums"
echo ==sums; cat "$in/sums"; echo ==files
comm -23 <(sort "$in/sums") <(sort "$in/have") | cut -c67- > "$in/send"; tar -cf - --verbatim-files-from -T "$in/send" | base64; echo ==end'
build() {
  local dir=$pack/$1 session; mkdir "$dir"; code=0
  if [ -d "$out" ]; then sums "$out"; fi > "$pack/have"
  {
    echo '{ set -o pipefail; in=$(mktemp -d /tmp/campus-site-XXXXXX); trap "rm -r -- \"$in\"" EXIT; exec 4<&0; base64 -d <<"PACK" | tar -xz -C "$in"'
    if [ -s "$pack/new" ]; then tar -cf "$pack/new.tar" --verbatim-files-from --null -T "$pack/new"; fi
    (cd "$pack" && tar -cz patch have $([ ! -e new.tar ] || echo new.tar)) | base64; echo PACK
    echo '[ $? = 0 ] || { echo "site_on: the changes did not arrive whole" >&2; exit 1; }'
    printf 'cat > "$in/work.sh" <<"WORK"\n%s\nWORK\n' "$work"
    printf 'export in base=%q repo=%q place=%q SHOTS_WORKER=%q; ' "$base" "$repo" "$([ "$host" != halo ] || echo yes)" "$who"
    case $host in halo | shitbox) ;; *) printf 'PATH=/root/.local/lib/jawn-ops/current:$PATH ';; esac
    printf 'setsid '; case $host in halo | shitbox) ;; *) printf 'jawn-ops heavy run --end --worker %q -- ' "$who";; esac
    case $host in halo | shitbox) printf 'nice -n 5 ';; *) printf 'taskset -c 0-$(($(nproc) * 3 / 4 - 1)) nice -n 19 ';; esac # a person sits there: a quarter of the threads stays free
    echo 'bash "$in/work.sh" < /dev/null & run=$!'
    echo '{ cat > /dev/null; kill -TERM -- -$run; } <&4 2> /dev/null & line=$!'
    echo 'code=0; wait $run || code=$?; kill $line 2> /dev/null; echo "==exit $code"; exit $code; }'
  } > "$dir/run.sh"
  mkfifo "$dir/in"; local go=(ssh -o BatchMode=yes -o ServerAliveInterval=15 "$host" "$(bash_on "$host")"); [ "$host" != "$me" ] || go=(bash -s)
  setsid "${go[@]}" < "$dir/in" > "$dir/back" 2> >(sed -u 's/\r$//' | grep --line-buffered -v '^\*\*' >&2) & session=$!
  exec 3> "$dir/in"; { cat "$dir/run.sh" >&3; } 2> /dev/null || true; wait "$session" || code=$?; exec 3>&-
  tr -d '\r' < "$dir/back" > "$dir/text"; local said; said=$(sed -n 's/^==exit \([0-9]*\)$/\1/p' "$dir/text"); code=${said:-$code}; [ "$code" = 0 ] || return 0
  say "built on $host"
  sed -n '/^==sums$/,/^==files$/p' "$dir/text" | sed '1d;$d' > "$dir/sums"; mkdir -p "$(dirname "$out")"; rm -rf -- "$out.site_on-new"
  if [ -d "$out" ]; then cp -al -- "$out" "$out.site_on-new"; else mkdir "$out.site_on-new"; fi # tar puts a new file in the place of a linked one, so OUT itself stays as it was
  comm -13 <(cut -c67- "$dir/sums" | sort) <(cut -c67- "$pack/have" | sort) | (cd "$out.site_on-new" && xargs -d '\n' -r rm -f --)
  sed -n '/^==files$/,/^==end$/p' "$dir/text" | sed '1d;$d' | base64 -d | tar -xf - -C "$out.site_on-new"
  find "$out.site_on-new" -type d -empty -delete
  cmp -s <(sums "$out.site_on-new" | sort) <(sort "$dir/sums") || { rm -rf -- "$out.site_on-new"; echo 'site_on: what came back is not what was built' >&2; exit 1; }
  place "$out.site_on-new"
}
named=$host not=(); [ "$host" != here ] || host=$me
for n in 1 2 3 4; do
  [ -n "$named" ] || choose "${not[@]}" || { echo 'site_on: no machine answers' >&2; exit 69; }
  say "builds on $host"; build "$n"
  # 69 and 143: somebody uses that machine; 255: the line to it is cut
  [ -z "$named" ] && [[ $code = 69 || $code = 143 || $code = 255 ]] || break
  say "$host is in use: another machine builds it"; not+=("$host")
done
exit "$code"
