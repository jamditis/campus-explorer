#!/bin/bash
# The sizes of a built site as a table for the summary of a CI run: tools/ci/site_sizes.sh [SITE] (default _site)
set -euo pipefail
S=${1:-_site}
bytes() { du -sb "$1" | cut -f1; }
echo "### Site build"
echo "| | bytes |"
echo "|---|---|"
echo "| whole site | $(bytes "$S") |"
for d in models/main models/main/levels models/main/land models/main/geo models/main/tex; do echo "| $d | $(bytes "$S/$d") |"; done
echo "| manifest total_bytes | $(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["total_bytes"])' "$S/models/main/manifest.json") |"
