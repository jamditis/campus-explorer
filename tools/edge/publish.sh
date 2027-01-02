#!/bin/bash
# Publish a built site at Cloudflare (README.md): tools/edge/publish.sh SITE [PAST]
# A page that is open during a release asks for files of its own release, and a place that Cloudflare has not reached yet gives the old
# ones. So a release goes out in two steps, and a page finds its files at a place that is one step behind or ahead:
#   1. the site as it is, with the files that are new in this release beside it
#   2. the new site, with the files beside it that earlier releases dropped: those of the last 24 hours, and of the last ten releases at least
# PAST (default .past in the checkout) holds the last site (0) and what each release before it dropped (1 and up). The time of such a folder is that of the release that dropped it.
set -euo pipefail
W=$(cd "$(dirname "$0")" && pwd); R=$(cd "$W/../.." && pwd)
SITE=$(realpath "$1"); PAST=$(realpath -m "${2:-$R/.past}"); OUT=$R/.release # OUT: `directory` in wrangler.toml
WRANGLER=${WRANGLER:-$W/node_modules/.bin/wrangler}
test -s "$SITE/index.html"

# deploy MESSAGE FOLDER...: of two files with the same name, the one in the folder named first
deploy() {
  local message=$1 d; shift
  rm -rf "$OUT"; mkdir -p "$OUT"
  for d in "$@"; do if [ -d "$d" ]; then cp -a --update=none "$d/." "$OUT/"; fi; done
  cp "$W/_headers" "$OUT/"
  "$WRANGLER" deploy --config "$W/${CONFIG:-wrangler.toml}" --message "$message"
}

name=${GITHUB_SHA:-by hand}
mapfile -t dropped < <(cd "$PAST" 2> /dev/null && ls -d [1-9]* | sort -n) # the newest first
if [ -d "$PAST/0" ]; then deploy "$name, step 1: the site before it" "$PAST/0" "$SITE" "${dropped[@]/#/$PAST/}"; fi
deploy "$name" "$SITE" "$PAST/0" "${dropped[@]/#/$PAST/}"

mkdir -p "$PAST"
for ((n = ${#dropped[@]} - 1; n >= 0; n--)); do
  i=${dropped[n]}
  if ((i >= 9)) && [ -n "$(find "$PAST/$i" -maxdepth 0 -mmin +1440)" ]; then rm -rf "${PAST:?}/$i"; else mv "$PAST/$i" "$PAST/$((i + 1))"; fi
done
if [ -d "$PAST/0" ]; then mv "$PAST/0" "$PAST/1"; fi
cp -a "$SITE" "$PAST/0"
if [ -d "$PAST/1" ]; then (cd "$SITE" && find . -type f -print0) | (cd "$PAST/1" && xargs -0 rm -f --); touch "$PAST/1"; fi
