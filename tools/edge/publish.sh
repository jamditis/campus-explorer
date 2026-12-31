#!/bin/bash
# Publish a built site at Cloudflare (README.md): tools/edge/publish.sh SITE [PAST]
# A page that is open during a release asks for files of its own release, and a place that Cloudflare has not reached yet gives the old
# ones. So a release goes out in two steps, and a page finds its files at a place that is one step behind or ahead:
#   1. the site as it is, with the files that are new in this release beside it
#   2. the new site, with the files that the last ten releases dropped beside it
# PAST (default .past in the checkout) holds the last site (0) and what each release before it dropped (1 to 9).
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
if [ -d "$PAST/0" ]; then deploy "$name, step 1: the site before it" "$PAST/0" "$SITE" "$PAST"/{1..9}; fi
deploy "$name" "$SITE" "$PAST"/{0..9}

mkdir -p "$PAST"; rm -rf "$PAST/9"
for i in {8..0}; do if [ -d "$PAST/$i" ]; then mv "$PAST/$i" "$PAST/$((i + 1))"; fi; done
cp -a "$SITE" "$PAST/0"
if [ -d "$PAST/1" ]; then (cd "$SITE" && find . -type f -print0) | (cd "$PAST/1" && xargs -0 rm -f --); fi
