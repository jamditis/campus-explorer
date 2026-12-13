# ws383 RUNBOOK (Dec 13 2026, Void): CCIS high block north eave west of the step carried out over the wall like the east hip; step cheek dark red
Evidence: insp383a.out (WS375 east trim, WS380 west box, WS379/WS378/WS377 eave-edge vertices), ray383a.out (white strip beside the cheek
= WS379 refit stucco). Architect's 2018 exterior photos (clarkecatonhintz.com project page, saved on the box in refs/cch_mallory/, never
committed): every CCIS eave is a deep overhang with a dark red sloped soffit and fascia over white walls.
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws383.blend (= ws382b, cmp OK).
1. Build: CHAIN="ws383/f383a.py" OUTN=montclair_state_ws383b.blend IDS=none INF=$PWD/montclair_state_ws382b.blend bash scripts/ws383/run383.sh
   then CHAIN="ws383/f383b.py" (ws383b -> ws383c), then CHAIN="ws383/f383c.py" (ws383c -> ws383d). (ws383a = first f383a with a flat soffit.)
   f383a: WS380 box deleted; WS377/WS378 wall-top boxes 154.36 -> 154.15; new WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED
   (tile kick v 55.80 z 154.42 -> v 57.20 z 154.27, u hip line..3.0; fascia v 57.03..57.20; sloped soffit v 56.55..57.03; west end boards).
   f383b: WS378 cheek faces (u 3.0..3.1) -> WS375 dark red. f383c: WS379 refit stucco step faces (u 3.0) -> WS375 dark red.
2. WIPs: TAGM=ws383d_main ONLY=1564 V4=31.2,257.1,158.0,26.62,243.83,154.3,40 CB4X=-20,80,165,310 bash scripts/ws383/wip383.sh
   (extra383.json = extra382 + the WS383 object). Before: F=montclair_state_ws382b.blend TAGM=ws382b_before D=test ONLY=4 (same V4).
3. Tile t_0_1: web/build/main/chunks.json = scripts/ws383/chunks_ws383_used.json (ws381 plan with WS380 replaced by WS383);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws383d GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws383.blend back.
