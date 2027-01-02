#!/bin/bash
# Repeatable web export: a campus .blend -> per-tile GLBs -> optimized (meshopt + webp) -> models/<scene>/
# usage: SCENE=main|north|sw bash tools/web-export/build_web.sh [FILE]
#   One unified campus: north is merged into models/main at its real coordinates (same Blender origin).
#   Run main first; the north run reads main's plan and skips anything main already has.
#   sw is the scripted build (blender/scripted/, every area in one .blend): its tiles carry the sw_ prefix, and every run
#   ends by taking the other sources' ground out of their tiles inside every area's footprint (supersede.mjs).
#   Scripted tile positions stay as floats when compressed so ground boundaries line up across meshes and tiles.
#   SITE   = viewer checkout to publish into (default: this repo); tiles land in $SITE/models/$SCENE
#   ONLY   = "t_0_0 context" to rebuild some tiles; SKIP_PLAN=1 to reuse the last chunk plan
#   REPACK=1 = run this version's compact step on the other sources' published tiles too
#   TREE_INSTANCE=0 leaves trees used 2 to 4 times in a tile to optimize (joined into one plain mesh), as before
#   What several tiles share (detail levels, shared images and geometry, lists of the trees, manifest.json) is not
#   committed: tools/web-export/site.sh makes it when the site is built (.github/workflows/pages.yml, #136).
#   This script leaves each tile final and writes one snapshot label per tile it exported (models/main/labels/<tile>.json)
#   and, for north, the superseded-ground list (models/main/hide.json).
#   Every step works on a copy of models/main (models/.main.stage); the copy replaces models/main only when every step
#   passed, so a failed run publishes nothing (#146).
#   SOURCE_VERSION / SOURCE_SAVED = label shown in the viewer for main (default: file mtime); SOURCE_VERSION_NORTH /
#   SOURCE_SAVED_NORTH label north. Plain SOURCE_* never relabel north
# A host with no /workspace (halo): run this through tools/web-export/workspace.sh, which maps a folder of yours there.
# Read-only on the .blend. One run at a time per work folder and per checkout. Waits for /workspace/nj-scenes/.lock and montclair-state/.lock to be free, and for the
# memory gate, before every Blender process (the hourly modelling sessions use the same rules).
set -u
fail(){ echo "$(date +%T) FAILED: $*" >&2; exit 1; }
W=$(cd "$(dirname "$0")" && pwd); R=/workspace/nj-scenes; SCENE=${SCENE:-main}
SITE=${SITE:-$(cd "$W/../.." && pwd)}; PUB=$SITE/models/main; S=$SITE/models/.main.stage; WORK=$R/web/build/$SCENE; B=$WORK
case $SCENE in
  main) DEF=$R/montclair-state/montclair_state.blend; PREFIX="" ;;
  north) DEF=$R/montclair-state/north/montclair_north.blend; PREFIX=n_; export MERGE_WITH=$R/web/build/main
         [ -f $MERGE_WITH/chunks.json ] && [ -f $MERGE_WITH/source.txt ] || fail "run SCENE=main first (north merges against main's plan)"
         export MAIN_FILE=$(cat $MERGE_WITH/source.txt) ;;  # north terrain is trimmed against main's ground
  sw) DEF=$R/montclair-state/southwest/montclair_southwest.blend; PREFIX=sw_; TEX=4096 ;;  # paint sheets need their full size
  *) fail "unknown SCENE $SCENE" ;;
esac
FILE=${1:-$DEF}; BL=/workspace/opt/blender/blender; LOCKS="$R/.lock $R/montclair-state/.lock"
# objects the main file links from other .blends (plans written before objects.json had "lib")
LIBS=${LIBS:-$R/montclair-state/north/sprague_cafe_src.blend}
export WORK FILE PREFIX SCENE LIBS
mkdir -p $B/raw $SITE/models
# one run at a time per work folder (raw tiles) and per checkout (stage, models/main); the kernel frees both when the run ends
exec 8<$B 9<$SITE/models
for fd in 8 9; do flock -n $fd || { echo "$(date +%T) waiting: another export in $(readlink /proc/self/fd/$fd)"; flock $fd; }; done
# a run stopped between the two renames of the swap (end of this script) left the last good export in models/main.old
[ ! -d $PUB ] && [ -d $PUB.old ] && { echo "restore $PUB from $PUB.old"; mv $PUB.old $PUB; }
mkdir -p $PUB
rm -rf $S; cp -a $PUB $S || fail "stage copy of $PUB"  # same filesystem as models/main, so the swap is a rename
[ -f $WORK/img_avg.json ] || cp $R/scripts/web/img_avg.json $WORK/ 2>/dev/null
locked(){ for l in $LOCKS; do [ -e $l ] && return 0; done; return 1; }
# never start Blender while an hourly session holds either scene lock or below the memory gate (several workers
# export at once on one big host: free memory decides, not who else runs Blender); the watchdog (wd.sh)
# kills the export if MemAvailable drops under 1.5 GB
gate(){
  local why last=
  while :; do
    why=""; for l in $LOCKS; do [ -e $l ] && why="$why lock $l;"; done
    m=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); [ $m -ge ${GATE:-6000} ] || why="$why MemAvailable ${m} MB < ${GATE:-6000};"
    [ -z "$why" ] && return 0
    [ "$why" != "$last" ] && echo "$(date +%T) waiting:$why"; last=$why; sleep 5
  done
}
if [ "${SKIP_PLAN:-0}" != 1 ]; then
  gate; WD_MIN=1500 bash $R/montclair-state/scripts/ws33/wd.sh $BL -b --factory-startup --python-exit-code 1 --python $W/plan_chunks.py 2>&1 | grep -E "^N |MEM|rror"
  [ "${PIPESTATUS[0]}" -eq 0 ] || fail "chunk planning"
  python3 $W/make_chunks.py || fail "make_chunks"
  python3 $W/plan_pins.py || fail "plan pins"  # hand moves between tiles, kept in git (plan_pins.json)
fi
[ $SCENE = main ] && echo "$FILE" > $WORK/source.txt  # the north run trims its terrain against this file
CHUNKS=$(python3 -c "import json;print(' '.join(json.load(open('$WORK/chunks.json'))))") || fail "read chunks.json"
if [ -z "${ONLY:-}" ]; then
  # Full build: drop raw and published tiles that are no longer in the chunk plan,
  # so removed or moved geometry doesn't linger in the manifest.
  for f in $B/raw/*.glb $S/*.glb; do
    [ -e "$f" ] || continue
    c=$(basename "$f" .glb)
    [[ $c == far_* || $c == skyline || $c == plain ]] && continue  # far-field houses come from town.py, the skyline and the plain before it from tools/skyline, not the chunk plan
    if [ -n "$PREFIX" ]; then [[ $c == ${PREFIX}* ]] || continue; else [[ $c == n_* || $c == sw_* ]] && continue; fi
    [[ " $CHUNKS " == *" $c "* ]] || { echo "prune stale $f"; rm -f "$f" "$f".leaf.json "$f".paint.json "$S/labels/$c.json" "$S/doors/$c.json"; }
  done
fi
# the colour each material has in the published tiles, read before this run replaces any: export_web.py gives the
# stand-ins of a release copy (materials whose ortho image the release strip dropped) those colours
(cd $R/web/tools && cp $W/published_colours.mjs ./ && node published_colours.mjs $S "$PREFIX" > $WORK/published_colours.json) \
  || fail "published colours"
for C in $CHUNKS; do
  [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $C "* ]] && continue
  # REUSE_RAW=1 resumes an interrupted build: tiles whose raw export already exists are not re-exported
  [ "${REUSE_RAW:-0}" = 1 ] && [ -s $B/raw/$C.glb ] && { echo "reuse raw $C"; continue; }
  gate; echo "$(date +%T) export $C"
  rm -f $B/raw/$C.glb
  DEC=0.5; case $C in *context) DEC=0.3 ;; skirt) DEC=0.6 ;; esac
  DECIMATE=$DEC CHUNK=$C OUT=$B/raw/$C.glb WD_MIN=1500 bash $R/montclair-state/scripts/ws33/wd.sh $BL -b --factory-startup --python-exit-code 1 --python $W/export_web.py 2>&1 | grep --line-buffered -E "WEB (appended|from libraries|missing library|trimmed|main ground|WARNING|materials|decal|baked|bake failed|unflattened|WROTE|MEM|stand-in)|rror|Trace|WATCH"
  [ "${PIPESTATUS[0]}" -eq 0 ] && [ -s $B/raw/$C.glb ] || fail "export $C (no new GLB; not publishing)"
done
for C in $CHUNKS; do  # a reused raw tile too
  [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $C "* ]] && continue
  python3 $W/plan_pins.py --check $B/raw/$C.glb || fail "pinned object in $C"
done
EXPORTED=""  # the tiles this run writes, labelled at the end
cd $R/web/tools
# geometry the published tiles share (geo/, share_geo.mjs) goes back into them first: gltf-transform writes a GLB
# with one buffer only, so every tool below that reads a published tile needs it inside; the last step shares it again
cp $W/share_geo.mjs $W/geoshare.mjs $W/tex.mjs ./
node share_geo.mjs $S --embed || fail "embed shared geometry"
compression=meshopt
if [ "$SCENE" = sw ]; then
  compression=false
  cp "$W/meshopt-float.mjs" ./ || fail "stage scripted compression tool"
fi
for f in $B/raw/*.glb; do
  C=$(basename $f .glb); [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $C "* ]] && continue
  echo "$(date +%T) optimize $C"
  node $W/tint_leaves.mjs $f || fail "tint $C"
  # optimize instances a mesh only from 5 uses and joins the rest: make trees used 2 to 4 times instances first
  # (tree_instance.mjs: Tree_* meshes only; fixtures stay joined, with collision)
  if [ "${TREE_INSTANCE:-1}" != 0 ]; then
    cp $W/tree_instance.mjs $W/pack.mjs ./; node tree_instance.mjs $f || fail "tree instances $C"
  fi
  # no palette: materials keep their names and the 'cat' extras the viewer textures by
  npx gltf-transform optimize $f $S/$C.glb --compress "$compression" --texture-compress webp --texture-size ${TEX:-1024} \
     --simplify false --palette false --join true --instance true --flatten true 2>&1 | grep -iE "error|warn" | head -3
  [ "${PIPESTATUS[0]}" -eq 0 ] || fail "optimize $C"
  if [ "$SCENE" = sw ]; then
    node meshopt-float.mjs "$S/$C.glb" || fail "compress $C"
  fi
  # wires and rails so long that optimize's grid is coarser than they are thick get their exact points back (lines.mjs)
  cp $W/lines.mjs $W/pack.mjs $W/tex.mjs ./; node lines.mjs put $f $S/$C.glb || fail "thin parts $C"
  # optimize leaves an unused second copy of every instance transform in the file: drop it
  cp $W/compact.mjs $W/pack.mjs $W/tex.mjs ./; node compact.mjs $S/$C.glb || fail "compact $C"
  # fixes kept as scripts on the exported tile (tile_scripts.json, #542) run on every fresh export of that tile;
  # a missing or failing script stops the export, so a fix cannot drop out of a published tile
  TS=$(python3 -c "import json,sys;print(' '.join(json.load(open(sys.argv[1])).get(sys.argv[2],[])))" $W/tile_scripts.json $C) \
    || fail "read tile_scripts.json"
  for t in $TS; do
    [ -f "$W/../../$t" ] || fail "tile script $t for $C missing"
    NM=$R/web/tools/node_modules node "$W/../../$t" $S/$C.glb || fail "tile script $t on $C"
  done
  # the doors this tile carries (export_web.py, doors_index.py), committed beside it; none, no file
  mkdir -p $S/doors
  python3 - $f.doors.json $S/doors/$C.json <<'PY' || fail "doors $C"
import json, os, sys
d = json.load(open(sys.argv[1]))
if d:
    json.dump({"doors": d}, open(sys.argv[2], "w"), indent=1)
elif os.path.exists(sys.argv[2]):
    os.remove(sys.argv[2])
PY
  # disk is tight: raw exports are large and rebuilt every run; a kept one keeps its door list for REUSE_RAW
  [ "${KEEP_RAW:-0}" = 1 ] || rm -f $f $f.doors.json
  EXPORTED="$EXPORTED $C"
done
# paint layers are drawn from the lot mask tiles (montclair-state/data); a box without them keeps the published layers
# instead of writing empty ones
if [ $SCENE = main ] && [ -d ${DATA:-$R/montclair-state/data} ]; then
  OUT=$S python3 $W/paint.py || fail "paint"
elif [ $SCENE = main ]; then echo "paint: no mask tiles, published layers kept"; fi
# the far field's colour map (landcover.py) and the town's houses and trees (town.py), from OpenStreetMap, Microsoft's
# building footprints and the height grids of the LiDAR (needs pyproj and shapely: GEO_PY). town_fetch.py and ndsm_ept.py
# fetch these inputs into $TOWN once: osm/*.osm, footprints.geojsonl, ndsm_b17.npz, ndsm_b14.npz. The tones of the roofs near
# the campus come from the 2020 aerial: DATA=$TOWN python tools/evidence/fetch.py ortho . -900 -480 430 1050 0.5
GEO_PY=${GEO_PY:-/workspace/opt/geo/bin/python}; TOWN=${TOWN:-$R/web/build/town}; OSM=${OSM:-$TOWN/osm}
if [ $SCENE = main ] && [ -x "$GEO_PY" ] && ls $OSM/*.osm >/dev/null 2>&1; then
  OSM=$OSM OUT=$S $GEO_PY $W/landcover.py || fail "landcover"
  [ -s $TOWN/ortho2020.png ] || fail "town: no $TOWN/ortho2020.png, so the roofs would lose their tones"
  OSM=$OSM ORTHO=$TOWN/ortho2020 FOOTPRINTS=$TOWN/footprints.geojsonl NDSM=$TOWN/ndsm_b17.npz,$TOWN/ndsm_b14.npz OUT=$S RAW=$WORK $GEO_PY $W/town.py || fail "town"
  rm -f $S/far_houses.glb
  (cd $R/web/tools && npx gltf-transform optimize $WORK/far_houses.raw.glb $S/far_houses.glb --compress meshopt --simplify false --palette false --join false) \
    || fail "far houses optimize (not publishing)"
  [ -s $S/far_houses.glb ] || fail "far houses"; rm -f $WORK/far_houses.raw.glb; EXPORTED="$EXPORTED far_houses"
fi
# The southwest build owns the ground inside its footprint: take the other sources' ground out of their tiles
# there (once per tile: a done tile is marked).
if ls $S/sw_*.glb >/dev/null 2>&1; then
  python3 $W/../../blender/scripted/supersede.py $WORK/supersede.json ${SW_AREAS:+--areas $SW_AREAS} || fail "supersede rules"
  cp $W/supersede.mjs $W/claim.mjs $W/cut.mjs $W/volume.mjs $W/glbcut.mjs $W/mat4.mjs $W/pack.mjs $W/tex.mjs ./
  node supersede.mjs $WORK/supersede.json $S > $WORK/supersede.out 2>&1; RC=$?; grep -E "^supersede|rror" $WORK/supersede.out
  [ $RC -eq 0 ] || fail "supersede (see $WORK/supersede.out)"
fi
# REPACK=1: the other sources' published tiles get this version's compact step too (packed instance rotations)
# without their .blend: it works on a published tile.
if [ "${REPACK:-0}" = 1 ]; then
  cp $W/compact.mjs $W/pack.mjs $W/tex.mjs ./
  for f in $S/*.glb; do
    C=$(basename $f .glb); [ -n "$PREFIX" ] && [[ $C == ${PREFIX}* ]] && continue
    [[ $C == skyline || $C == plain ]] && continue  # their faces are drawn in the order they are stored (skyline_pack.mjs)
    node compact.mjs $f || fail "repack compact $C"
  done
fi
# Far field and empty triangles, on the published tiles (no .blend needed), so every run applies them again:
# buildings past 10 km and the boxes for houses past the campus square go where skyline.glb and plain.glb stand in their
# place (tools/skyline), and the filler the viewer hides is dropped (farcut.mjs), the skirt is simplified to 5 cm once
# (skirt.mjs), and triangles of zero area are dropped everywhere (drop_zero.mjs)
cp $W/farcut.mjs $W/farcut_rules.mjs $W/skirt.mjs $W/drop_zero.mjs $W/zero.mjs $W/tex.mjs ./
for f in $S/*context.glb $S/far_houses.glb; do node farcut.mjs $f || fail "far cut $(basename $f)"; done
if [ -e $S/skirt.glb ]; then node skirt.mjs $S/skirt.glb || fail "skirt"; fi
# the skirt where it is the campus's only ground: re-heighted from the 1 m LiDAR with graded roads and paths, on a
# 1.5 m mesh, wherever no other tile's ground covers it, once per exported skirt (skirt_ground.mjs; a skirt that has
# had it, the published one included, is left alone). Only a skirt that still needs it needs the grid: skirt_dem.py
# makes it once into $SKIRT_DEM (needs numpy, and laspy and pyproj to fetch the LiDAR and OpenStreetMap the first time)
SKIRT_DEM=${SKIRT_DEM:-$R/web/build/skirt_dem}
cp $W/skirt_ground.mjs $W/volume.mjs $W/cut.mjs $W/glbcut.mjs $W/mat4.mjs ./
if [ -e $S/skirt.glb ]; then
  # --pending: 0 the step is due, 10 it is done; anything else (a crash, a missing file) fails the run
  pend=0; node skirt_ground.mjs --pending $S/skirt.glb || pend=$?
  if [ $pend -eq 0 ]; then
    [ -s $SKIRT_DEM/skirt_dem.json ] || python3 $W/skirt_dem.py $SKIRT_DEM || fail "skirt grid (skirt_dem.py)"
    node skirt_ground.mjs $S/skirt.glb $SKIRT_DEM $S $W/../../blender/scripted/ground_patterns.json || fail "skirt ground"
  elif [ $pend -ne 10 ]; then fail "skirt ground check (exit $pend)"; fi
fi
node drop_zero.mjs $S/*.glb | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || fail "zero-area triangles"
# instance transforms through the meshopt filters made for them (inst_filter.mjs: every vertex within 1 mm), after
# the last step that writes tiles through gltf-transform, which stores them unfiltered
cp $W/inst_filter.mjs $W/geoshare.mjs $W/pack.mjs $W/tex.mjs ./
node inst_filter.mjs $S/*.glb | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || fail "instance filters"
# far trees under 4 px wide: fewer, wider crowns, same covered area (far_thin.py; a second run changes nothing)
if [ -e $S/far_trees.bin ]; then python3 $W/far_thin.py $S/far_trees.bin || fail "far trees"; fi
# Images and geometry stay inside each tile; site.sh shares them, builds the detail levels and the manifest.
# Here only the exported tiles' snapshot labels (labels/<tile>.json) and north's superseded ground (hide.json).
LABEL_TILES="$EXPORTED" OUT=$S python3 $W/manifest.py || fail "labels"
# no small piece in the air: a node or GPU instance under 15 m across needs other geometry within 3 m that reaches
# to within 5 m of its bottom (check_floating.mjs; a pane linked into an instanced collection flew 34 copies ~130 m
# up in Dec. 2026). It reads one tile at a time (about 2 GB, under a minute). FLOAT_CHECK=0 skips it.
if [ "${FLOAT_CHECK:-1}" != 0 ]; then
  cp $W/check_floating.mjs ./
  node check_floating.mjs $S || fail "floating pieces (check_floating.mjs)"
fi
cp $W/check_rooftile.mjs ./
node check_rooftile.mjs $S | tail -20; [ "${PIPESTATUS[0]}" -eq 0 ] || fail "grey roof tile (check_rooftile.mjs)"
find $S -size +95M | grep . && fail "file over 95 MB"
# every step passed: the stage becomes models/main (two renames on one filesystem)
rm -rf $PUB.old; mv $PUB $PUB.old && mv $S $PUB && rm -rf $PUB.old || fail "swap $S into $PUB"
ls -la $PUB; du -sh $PUB
