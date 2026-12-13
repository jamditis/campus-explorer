# ws385 RUNBOOK (Dec 13 2026, Void): CCIS high block west eave: dark red soffit and fascia board
Evidence: architect's Oct 2018 exterior photos (refs/cch_mallory/, never committed): dark red fascias, soffits and brackets on every CCIS eave.
ray385a.out: west wall stucco at u -3.63..-3.70 for v 34.5..56; the eave underside there was the tile roof's own underside
(QF_CCIS_windows... 'Roof_tile_or_membrane'), z 154.33 at u -3.88 sloping -0.398 outward to the edge at u -4.72..-4.80.
f385a found existing QF brackets over the west piers at v ~34.5, 39.7, 45.4, 50.8, so no brackets were added.
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws385.blend (= ws384b, cmp OK).
1. Build: CHAIN="ws385/f385a.py" OUTN=montclair_state_ws385a.blend IDS=none INF=$PWD/montclair_state_ws384b.blend bash scripts/ws385/run385.sh
   then CHAIN="ws385/f385b.py" OUTN=montclair_state_ws385b.blend INF=$PWD/montclair_state_ws385a.blend.
   f385a: new WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED (WS375 dark red): soffit sheet 8 mm under the tile underside,
   v 34.5..56.5, stations every 0.25 m (up-rays every 0.02 m in u); 8 stations cut by brackets or frames take the nearest clean station.
   f385b: dark red fascia board (2.5 cm thick) on the same object, v 34.5..56.9, outer face 2 cm outside the tile edge (straight fit,
   u -4.86..-4.78), from 10 cm below the tile underside to 1 cm above the tile top (154.12).
2. WIPs: TAGM=ws385b_main ONLY=1456 bash scripts/ws385/wip385.sh (view 1 = high oblique from the NW, view 4 = west eave close-up
   from the NW, V4=15.33,253.04,146.5,19.34,234.99,153.6,35; 5 = W lawn eye, 6 = N lawn eye; extra385.json = extra384 + WS385).
   Before: F=montclair_state_ws384b.blend TAGM=ws384b_before D=test ONLY=4.
3. Tile t_0_1: web/build/main/chunks.json = scripts/ws385/chunks_ws385_used.json (ws384 plan + WS385 after WS384 in t_0_1);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws385b GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws385.blend back.
