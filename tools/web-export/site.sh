#!/bin/bash
# Build the site that redhawk.world serves (.github/workflows/pages.yml) from the committed files: the viewer, and
# models/main with everything generated from the tiles. The generated part is what used to be committed by every
# tile PR, so two PRs always collided on it (#136): the lite profile's skirt (lite/, skirt_lite.mjs) with the far
# houses and trees stood on it (ground_far.mjs) and its third of the plain before New York (plain_lite.mjs), the land
# round the campus cut into pieces (land_split.mjs) with lighter levels of its ground (land/, land_levels.mjs), the
# ground taken out of the rough interiors' rooms (rooms_cut.mjs), the walks of several sources joined into one surface (join_walks.mjs), lawns
# modelled too low raised (raise_ground.mjs), slits between road surfaces filled (road_gaps.mjs), loose pieces of the old terrain taken out (loose_ground.mjs), soft ground put under
# the paving it stood over (pave_ground.mjs), faces down from soft ground's open edges (ground_edges.mjs), the ground
# that paving hides taken out (buried.mjs), the light at the ground's edges put right (ground_normals.mjs), slits in the ground closed (ground_seams.mjs), the words of signs fitted to their boards (sign_fit.mjs), a list of the trees in place of their meshes (trees_out.mjs), the detail
# levels of every square (levels/, levels.mjs), the shared images and geometry (tex/, geo/: share_tex.mjs,
# share_geo.mjs), the ground paint for a phone's graphics chip (tex/*.etc, paint_etc.mjs), the list of all lamps (lamps.mjs) and manifest.json (manifest.py), and the interiors' room list and
# walking graph (viewer/rooms.json and viewer/indoor.json, tools/places/build_rooms.py and build_indoor.py, from the
# interior plans and the tiles' object names), and lighter triangle lists in the squares of Bloomfield (town_levels.mjs). Each tile's own steps (compact, tree instances, filters, zero-area triangles)
# stay in build_web.sh, so a committed tile is final; this script only adds what depends on several tiles.
#   tools/web-export/site.sh [--ground] [OUT]          (default OUT: _site in the checkout)
# --ground: only the name of the cache file that holds the ground of this checkout, in some seconds (.github/actions/site asks for it).
# Needs `npm ci --prefix tools/web-export` (Node tools) and python3. LOD_CACHE (default .lodcache in the
# checkout) keeps the ground steps' tiles and each square's detail levels under a hash of the tiles and tools they come
# from, so a run rebuilds only what changed.
set -euo pipefail
only=; if [ "${1:-}" = --ground ]; then only=1; shift; exec 3>&1 1>&2; fi
W=$(cd "$(dirname "$0")" && pwd); R=$(cd "$W/../.." && pwd)
OUT=$(realpath -m "${1:-$R/_site}"); CACHE=$(realpath -m "${LOD_CACHE:-$R/.lodcache}")
S=$OUT/models/main
# ground_edges.mjs needs more heap than Node takes by itself in a 4 GB worker (1.5 GB)
export NODE_OPTIONS="${NODE_OPTIONS:-} --max-old-space-size=3000"
t0=$(date +%s); say() { echo "site: $* ($(( $(date +%s) - t0 )) s)"; }

# 1. the served files: everything in git except sources, tools, tests and notes
rm -rf "$OUT"; mkdir -p "$OUT" "$CACHE"
cd "$R"
# tracked files and new ones not yet committed (an export being looked at before its PR); not ignored ones
git ls-files -z --cached --others --exclude-standard \
  | grep -zvE '^(\.|blender/|tools/|tests/|docs/|notes/|tasks/|[^/]+\.md$|ruff\.toml$)' \
  | while IFS= read -r -d '' f; do if [ -e "$f" ]; then printf '%s\0' "$f"; fi; done \
  | xargs -0 cp --parents -t "$OUT"
# the committed tiles this site was built from (site.sh rewrites them below), so a render can tell a stale build
(cd "$OUT/models/main" && sha256sum ./*.glb) | python3 -c 'import json, sys
print(json.dumps({l.split()[1][2:]: l.split()[0] for l in sys.stdin}, indent=0, sort_keys=True))' > "$OUT/models/main/sources.json"
say "copied $(find "$OUT" -type f | wc -l) files"
# the rooms of every interior whose objects the committed tiles carry; before the shell step, which lists it
python3 tools/places/build_rooms.py --out "$OUT/viewer/rooms.json"
# the doors the committed tiles carry (models/main/doors/<tile>.json, written by their export), merged for the viewer;
# the per-tile files stay, for tools that read them
python3 - "$OUT" <<'PY'
import json, pathlib, sys
out = pathlib.Path(sys.argv[1])
doors = [d for f in sorted((out / "models/main/doors").glob("*.json")) for d in json.loads(f.read_text())["doors"]]
(out / "viewer/doors.json").write_text(json.dumps({"doors": doors}, separators=(",", ":")) + "\n")
print(f"site: doors.json {len(doors)} doors")
PY
# the walking graph inside each building, from the interior plans and the same door files
python3 tools/places/build_indoor.py --out "$OUT/viewer/indoor.json"
# the style sheets of the areas (styles/), all in style.css
node "$W/join_styles.mjs" "$OUT"
# the stills of the loading screen, very small and in style.css, for the first paint
node "$W/tiny_stills.mjs" "$OUT"
# every script of the start in the page's head, so that the browser asks for all of them at once
node "$W/preload.mjs" "$OUT"

# 2. tiles as committed, with any shared images and geometry back inside them
cd "$W"
node share_tex.mjs "$S" --embed | tail -1
node share_geo.mjs "$S" --embed | tail -1

# 2b to 2h change the ground of the tiles as a whole (minutes of one CPU), so their result is kept in the cache under a
# key of everything they read: the tiles, the rooms, the doors, the routes and the ground patterns that the steps are
# given, the steps as they stand here, the code that their scripts use, the files those open beside them and the Node
# version (tool_files.mjs, which stops the build when it cannot follow one), and the pinned packages
tool_files() { node --experimental-vm-modules --no-warnings tool_files.mjs "$@"; }
# the files named on standard input (a zero byte after each), dealt out to one process for each core: Node takes as long to start as a tile
# takes to change. The names come in the order of the folder, where tiles of one size stand together, so the processes get them in turn
each_core() {
  local n files k pids=(); n=$(nproc); mapfile -d '' files
  for ((k = 0; k < n && k < ${#files[@]}; k++)); do
    local own=() i; for ((i = k; i < ${#files[@]}; i += n)); do own+=("${files[i]}"); done
    "$@" "${own[@]}" & pids+=($!)
  done
  for k in "${pids[@]}"; do wait "$k" || return 1; done
}
# a step that changes each tile by itself, on up to four cores (share.mjs). Each process holds an index of all tiles, up to 2 GB
spread() {
  local n k parts="$S/.share" pids=(); n=$(nproc); if ((n > 4)); then n=4; fi
  rm -rf "$parts"
  for ((k = 1; k <= n; k++)); do mkdir -p "$parts/$k"; SHARE=$k/$n SHARE_TO=$parts/$k node "$@" & pids+=($!); done
  for k in "${pids[@]}"; do wait "$k" || return 1; done
  find "$parts" -name '*.glb' -exec mv -t "$S" {} +; rm -rf "$parts"
}
ground_steps() {
  # 2b. no ground inside a rough interior's rooms (the viewer/rooms.json built in step 1), so none shows through a floor
  node rooms_cut.mjs "$OUT/viewer/rooms.json" "$R/blender/scripted/ground_patterns.json" "$S"
  # 2c. one walking surface: where two sources' walks stop short of each other, stand apart or lie on one another
  node join_walks.mjs "$S" "$OUT/viewer/paths.json" | grep '^walks: '
  # 2c2. lawns modelled lower than the real ground come up to it (raise_ground.json)
  node raise_ground.mjs "$S" | grep '^raise ground: '
  node level_curbs.mjs "$S" --roads | grep '^level curbs: '  # 2c2b. one road: older leftovers in a new road go, sheets meet level
  # 2c3. a slit of lawn between two road surfaces that stop short of each other is filled with asphalt
  node road_gaps.mjs "$S" | grep '^road gaps: '
  # 2c4. what the old terrain left hanging in the air goes: threads, sheets that stand free, the old edge's apron
  node loose_ground.mjs "$S" | grep '^loose ground: '
  # 2d. paving is the surface: soft ground standing a little over any tile's walk, plaza, lot or road goes under it
  node pave_ground.mjs "$S" terrain | grep '^pave ground: '
  spread pave_ground.mjs "$S" soft | grep '^pave ground: '
  # 2e. an open edge of soft ground with lower ground beside it, or none, gets a face down from it, so it reads as a bank
  spread ground_edges.mjs "$S" | grep '^ground edges: '
  # 2f. ground that paving of its own tile hides whole goes, so a phone does not load it
  printf '%s\0' "$S"/*.glb | each_core node buried.mjs
  spread level_curbs.mjs "$S" "$OUT/viewer/doors.json" | grep '^level curbs: '  # 2f2. ground and what stands on it up to the curbs' tops; 2d and 2e would undo it
  # 2g. lying ground is lit as lying ground up to its edges, so a seam between two areas shows no dark line
  spread ground_normals.mjs "$S" | grep '^ground normals: '
  # 2h. ground that stops a little short of its neighbour, a wall or a flight of steps runs on to it; what stays open is listed.
  # It holds all tiles at once: with 3 GB a fifth of its time went into the search for free memory
  node --max-old-space-size=6000 ground_seams.mjs "$S" | grep '^ground seams: '
  node covers.mjs "$S" | grep '^covers: '  # 2h2. iron covers and grates lean as the ground they lie in
}
# shellcheck disable=SC2046 # a list of file names
ground_tools=$(tool_files $(declare -f ground_steps | grep -oE '[A-Za-z0-9_-]+\.mjs' | LC_ALL=C sort -u))
# set -e again: a command substitution drops it, and a file that cannot be read would leave a key without it
ground=$CACHE/ground-$(set -e; (cat "$OUT/viewer/rooms.json" "$OUT/viewer/paths.json" "$OUT/viewer/doors.json" "$R/blender/scripted/ground_patterns.json" package-lock.json; declare -f each_core spread ground_steps; echo "$ground_tools"; cd "$S"; sha256sum ./*.glb) | sha256sum | cut -c1-32).tar
if [ -n "$only" ]; then basename "$ground" >&3; exit; fi
if [ -e "$ground" ]; then
  tar -xf "$ground" -C "$S"
  touch "$ground"
  say "ground steps from the cache"
else
  ground_steps
  rm -f "$CACHE"/ground-*.tar  # one is enough: 140 MB
  (cd "$S" && tar -cf "$ground.part" ./*.glb) && mv "$ground.part" "$ground"
  say "ground steps built"
fi

# 2i. words on signs: the signs of sign_fit.json get their margin, and a word past its board stops the build. After the ground,
# which does not read them: before it, a changed sign had all of the ground built again
node sign_fit.mjs "$S"

# 2j. the shapes of all letters of the campus and of Bloomfield on one sheet, from the cache where no tile changed, and Bloomfield's
# words flat from it (flat_words.mjs; the campus's in 4c2)
word_tools=$(tool_files flat_words.mjs)
words=$CACHE/words-$(set -e; (cat package-lock.json; echo "$word_tools"; grep -h "^RAISED" "$R"/blender/scripted/*/*.py; cd "$OUT/models"; sha256sum main/*.glb bloomfield/*.glb) | sha256sum | cut -c1-32).tar
if [ -e "$words" ]; then tar -xf "$words" -C "$S"; say "sheet of words from the cache"
else
  node flat_words.mjs sheet "$OUT" "$R/blender/scripted"; rm -f "$CACHE"/words-*.tar
  tar -cf "$words.part" -C "$S" words.webp words.json && mv "$words.part" "$words"; say "sheet of words built"
fi
node flat_words.mjs town "$OUT" "$R/blender/scripted"
# lighter triangle lists for the distance in Bloomfield's squares (town_levels.mjs), with their new sizes and hashes in
# viewer/bloomfield.json: before the shell step, which takes the hash of that file; from the cache where nothing changed
town=$CACHE/town-$( (cat "$OUT/viewer/bloomfield.json" "$W"/{town_levels,tridist,tex}.mjs "$W/package-lock.json"; cd "$OUT/models/bloomfield"; sha256sum ./*.glb) | sha256sum | cut -c1-32).tar
if [ -e "$town" ]; then tar -xf "$town" -C "$OUT"; say "town levels from the cache"
else
  node "$W/town_levels.mjs" "$OUT"; rm -f "$CACHE"/town-*.tar
  (cd "$OUT" && tar -cf "$town.part" viewer/bloomfield.json models/bloomfield/*.glb) && mv "$town.part" "$town"; say "town levels built"
fi
# a name with the hash for each script, style sheet and data file of the page, so that a page gets them all from one release
node "$W/release_names.mjs" "$OUT"
# the offline cache (sw.js): the list of the page's files, every served file outside models/ (not the licences, the social card or
# the ending pictures of the trip film, which only a long download shows; without them a blur comes),
# each with a hash of what is in it: a page that opens gets the files of this list, and downloads only those that changed
# a file that has a name with its hash stands under that name alone: the plain one is for pages of earlier releases
python3 - "$OUT" <<'PY'
import hashlib, json, pathlib, re, sys
out = pathlib.Path(sys.argv[1])
skip = re.compile(r"^(models/|viewer/ending-|(sw\.js|shell\.json)$|LICENSE|social-card\.png$)|\.md$")
files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
hashed = re.compile(r"\.[0-9a-f]{12}(\.\w+)$")
named = {hashed.sub(r"\1", f) for f in files if hashed.search(f)}
shell = {f: hashlib.sha256((out / f).read_bytes()).hexdigest()[:12] for f in files if not skip.search(f) and f not in named}
(out / "shell.json").write_text(json.dumps(shell, separators=(",", ":")))
print(f"shell.json: {len(shell)} files, {sum((out / f).stat().st_size for f in shell)} bytes")
PY

# 3. what nobody sees from where the walk starts leaves the start square's tiles (start_cut.mjs: rest_t_x_y.glb), so a
# phone stands there sooner
start=$(node start_cut.mjs "$S" "$OUT/app.js" --files); read -ra start_files <<< "${start#* * }"
start_tools=$(tool_files start_cut.mjs)
start=$CACHE/start-$(set -e; (echo "$start"; cat package-lock.json; echo "$start_tools"; cd "$S"; sha256sum "${start_files[@]}") | sha256sum | cut -c1-32).tar
if [ -e "$start" ]; then tar -xf "$start" -C "$S"; say "start cut from the cache"
else
  node start_cut.mjs "$S" "$OUT/app.js" | sed -n '/^start cut /p'  # not grep: a cut that moves nothing prints no line
  rm -f "$CACHE"/start-*.tar
  read -ra start_files <<< "$(node start_cut.mjs "$S" "$OUT/app.js" --files | cut -d' ' -f3-)"  # with the files that it made
  tar -cf "$start.part" -C "$S" start.json "${start_files[@]}" && mv "$start.part" "$start"; say "start cut built"
fi

# 3b. the viewer grows its own trees: a list of them takes the place of the tree meshes (trees_out.mjs), so nobody loads
# meshes that the viewer throws away. The land's own files (context.glb) have some too; before the light versions are made of
# them, and before the town's trees are asked whether one of these stands there already (ground_far.mjs)
find "$S" -maxdepth 1 -regextype posix-extended -regex '.*/(([a-z0-9]+_)*t_-?[0-9]+_-?[0-9]+|(n_)?context)\.glb' -print0 | each_core node trees_out.mjs > "$S/trees_out.txt"
awk '/^trees out: /{n+=$4; a+=$6; b+=$8} END{printf "trees out: %d trees of %d tiles, %.1f -> %.1f MB\n", n, NR, a, b}' "$S/trees_out.txt"; rm "$S/trees_out.txt"
# a tree whose foot hangs over the ground gets it onto the ground (trees_ground.mjs): the ground may be another tile's,
# and one on a street, a lot or a curb goes to the soil beside it
node trees_ground.mjs "$S"

# 4. the lite profile's far ground (skirt_lite.mjs: the skirt as one light mesh, lite/skirt.glb) and campus ground
# (terrain_lite.mjs, lite/context.glb), then the far houses and far trees (ground_far.mjs): those that a tile has built too
# go, the others stand on the lower of the two grounds, so on the ground in both profiles
rm -rf "$S/lite"
# the town's lakes first (lakes.mjs): the skirt cut at their shores, with their banks, and lakes.glb with the water
node lakes.mjs "$S" | tail -1
[ -e "$S/skirt.glb" ] && node skirt_lite.mjs "$S/skirt.glb" "$S/lite/skirt.glb" | tail -1
# the lite profile's campus ground: context.glb with its LiDAR terrain thinned by distance from the paths (terrain_lite.mjs)
node terrain_lite.mjs "$S/context.glb" "$S/lite/context.glb" "$OUT/viewer/paths.json"
# the town's ground for a phone's opening view (town_lite.mjs, lite/town.glb), in before the opening picture fades
node town_lite.mjs "$S" | tail -1
node ground_far.mjs "$S" | tail -1
node farlite.mjs "$S"  # the town's trees packed, and a share of them, wider, for a phone (lite/far_trees.bin)
node paint_lite.mjs "$S" | tail -1  # the lot markings at half size (lite/paint_*.webp)
node plain_lite.mjs "$S" | tail -1  # the plain before New York, a third of it (lite/plain.glb)
# 4a. the land round the campus in pieces (land_split.mjs), so what lies behind the visitor is not drawn: after the last
# step that reads these files whole
node land_split.mjs "$S"
# and lighter levels of its ground for the full profile (land_levels.mjs, land/): the viewer takes the one whose error
# is under half a pixel. levels.json goes into the manifest
rm -rf "$S/land"
node land_levels.mjs "$S"

# 4c. the detail levels (levels.mjs: levels/<k>_<x>_<y>.glb): all tiles of a square as one light file for each distance.
# After the trees left the tiles and got their feet on the ground (3b), because level 3 carries their lists, and before the
# shrubs' leaves leave them; from the cache where the square's tiles and the tools are unchanged. A level too far from
# its tiles stops the build.
rm -rf "$S/levels"; mkdir -p "$S/levels"
node levels.mjs "$S" --squares > "$S/levels/squares.txt"
# the key: the code that levels.mjs uses (tool_files.mjs), the viewer's own rules for a surface among it, the pinned packages and the list of what the viewer hides.
# In place of the rules for lamps, what they say of the square's own materials (levels.mjs --squares): a new lamp has its own square made again, not all
level_tools=$(tool_files --apart=../../viewer/lamp-math.js:lampKind,litSurface levels.mjs)
tools=$(set -e; (echo "$level_tools"; cat package-lock.json; if [ -e "$S/hide.json" ]; then cat "$S/hide.json"; fi) | sha256sum | cut -c1-16)
built=0 cached=0 made=() kept=()
while read -r x y lamps files; do
  # shellcheck disable=SC2086 # a list of file names
  key=$CACHE/level-$tools-$( (cd "$S"; echo "$x $y $lamps"; sha256sum $files) | sha256sum | cut -c1-32).tar; kept+=("$key")
  if [ -e "$key" ]; then tar -xf "$key" -C "$S/levels"; cached=$((cached + 1)); else made+=("$x" "$y" "$key"); built=$((built + 1)); fi
done < "$S/levels/squares.txt"
if [ $built != 0 ]; then
  printf '%s\0' "${made[@]}" | S=$S xargs -0 -n 3 -P "$(nproc)" bash -c '
    node levels.mjs "$S" "$S/levels" "$1" "$2" || exit 255
    tar -cf "$3.part" -C "$S/levels" "1_$1_$2.glb" "2_$1_$2.glb" "3_$1_$2.glb" && mv "$3.part" "$3"' levels > "$S/levels/log.txt"
  awk '/^levels /{for (i = 2; i <= NF; i++) { if ($i == "triangles") t += $(i-1); if ($i == "parts") p += $(i-1); if ($i == "s") s += $(i-1) }}
    END{printf "levels: %d triangles in %d parts, %d s of one CPU\n", t, p, s}' "$S/levels/log.txt"
fi
rm -f "$S/levels/squares.txt" "$S/levels/log.txt"
# the levels of earlier tiles and tools leave the cache: a whole set is 60 MB
for f in "$CACHE"/level-*.tar; do [[ " ${kept[*]} " == *" $f "* ]] || rm -f "$f"; done
say "detail levels: $built squares built, $cached from the cache, $(du -sh "$S/levels" | cut -f1)"

# 4c2. the campus's words flat (2j), after the levels: those are made from the raised letters
node flat_words.mjs campus "$OUT" "$R/blender/scripted"

# 4d. the shrubs' leaf cards in files of their own (leaves.mjs: leaves_<tile>.glb), which the viewer takes after
# the rest of their square, so a phone can walk in before the hedges fill in
node leaves.mjs "$S" | tail -1
# 4d2. the joints of the concrete walks: each point of a walk gets the way along it (walk_ways.mjs); the levels above
# have no use for it, for no joint shows at their distance
node walk_ways.mjs "$S" "$OUT/viewer/paths.json"
# 4d3. points that the cuts of the ground left twice, alike to the last bit, become one (one_point.mjs); no triangle changes
printf '%s\0' "$S"/*.glb "$S"/lite/*.glb | each_core node one_point.mjs \
  | awk '{n += $2; of += $4; f += $9} END{printf "one_point: %d of %d points stood twice, in %d files\n", n, of, f}'
# 4e. instance transforms through meshopt's filters again (inst_filter.mjs, every vertex within 1 mm): the steps above
# write tiles through gltf-transform, which stores them as plain floats (leaf files included)
node inst_filter.mjs "$S"/*.glb | tail -1
# 4f. positions on a grid of 2^-11 m (pos_grid.mjs): a quarter fewer bytes to download, no point moves over 0.25 mm
printf '%s\0' "$S"/*.glb "$S"/lite/*.glb "$S"/land/*.glb | each_core node pos_grid.mjs \
  | awk '{n += $2; a += $4; b += $6; if ($14 > m) m = $14} END{printf "pos_grid: %d views, %.1f -> %.1f MB gzip, no point moved more than %.3f mm\n", n, a, b, m}'
# 4g. no wire or rail on a grid coarser than half its thickness (lines.mjs): it would be a blade here and gone there
node lines.mjs check "$S"/*.glb "$S"/lite/*.glb "$S"/land/*.glb
# and the viewer finds the far land in both versions of the file that holds it
node land_check.mjs "$S/context.glb" "$S/lite/context.glb"

# 5. what several tiles share, the lamps, the manifest
node share_tex.mjs "$S" | tail -1
node paint_etc.mjs "$S" "$CACHE/etc"  # the ground paint in files of its own, and in the format of a phone's graphics chip (tex/*.etc)
node share_geo.mjs "$S" | tail -1
node flat_words.mjs done "$OUT"  # the sheet lies where the files of both places look for it
node lamps.mjs "$S"  # every lamp of the campus, for the light after dark
OUT=$S TZ=America/New_York python3 manifest.py  # its times are written as ET
rm -rf "$S/labels" "$S/hide.json" "$S/start.json" "$S/lamps.json" "$S/land/levels.json" "$S/etc.json"  # read into manifest.json; the viewer never fetches them
find "$OUT" -size +25M | grep . && { echo "site: a file over 25 MiB, which Cloudflare does not take" >&2; exit 1; }
say "done: $(du -sh "$OUT" | cut -f1), models/main $(du -sh "$S" | cut -f1)"
