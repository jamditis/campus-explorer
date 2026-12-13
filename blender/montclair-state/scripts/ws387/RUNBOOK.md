# ws387 RUNBOOK (Dec 13 2026, Void): CCIS high block north and east soffits sloped; dark slot at the NE corner gone
Evidence: architect's Oct 2018 exterior photos (refs/cch_mallory/181018_404, 181018_437; never committed): CCIS soffits rise from the
fascia to the wall along the roof pitch and meet at the corners in a diagonal crease; bracket tops follow the slope.
insp387a.out: the NE corner dark slot is not the hip cap end (WS381 cap end is closed); insp387b.out (pixel rays from the close-up
camera) and insp387c.out: the slot is the flat WS375 corner soffit square at z 154.18, where the north and east soffit slabs overlap
(both flat 6 cm slabs at 154.18; tile underside 154.80 at the wall, ~154.48 at the fascia).
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws387.blend (= ws386a, cmp OK).
1. Build: CHAIN="ws387/f387a.py" OUTN=montclair_state_ws387a.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws387/run387.sh
   then CHAIN="ws387/f387b.py" OUTN=montclair_state_ws387b.blend INF=$PWD/montclair_state_ws387a.blend.
   f387a: fills the open bottom of the WS381 NE hip cap shell (46 triangles, cap tile material, facing down). Not the slot, kept as
   a harmless closure.
   f387b: WS375 north/east soffit slab inner (wall-side) vertices rise 0.40 m (bottom 154.58, top 154.64); outer edge unchanged;
   WS384 bracket tops (z > 154.10; north u > 3.0, east) rise with the slope; new WS387_CCIS_high_block_soffit_wall_strip_UNVERIFIED
   (WS374 wall stucco, 1 cm proud of the north and east wall faces, z 154.10..154.62).
2. WIPs: TAGM=ws387b_main ONLY=1346 bash scripts/ws387/wip387.sh (1 = high oblique from the NW, 3 = eye from the NE lawn,
   4 = NE corner close-up from the NE, 6 = N lawn eye; extra387.json = extra386 + WS387).
   Before: F=montclair_state_ws386a.blend TAGM=ws386a_before D=test ONLY=4.
3. Tile t_0_1: web/build/main/chunks.json = scripts/ws387/chunks_ws387_used.json (ws385 plan + WS387 after WS385 in t_0_1);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws387b GATE=3000 bash tools/web-export/build_web.sh in the repo clone
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws387.blend back.
