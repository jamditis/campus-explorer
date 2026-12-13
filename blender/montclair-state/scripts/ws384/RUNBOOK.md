# ws384 RUNBOOK (Dec 13 2026, Void): CCIS high block eave brackets (north and east eaves); white fleck at the foot of the step cheek
Evidence: architect's Oct 2018 exterior photos (clarkecatonhintz.com, saved on the box in refs/cch_mallory/, never committed):
181018_432 and 181018_437 show large dark red scrolled brackets under every CCIS eave, a few metres apart, one near each side of a corner.
ray384b.out: the white fleck = WS374 E/N walls face f11 (west-facing wall end at u 3.00, v 56.35..56.55, up to 154.90, stucco).
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws384.blend (= ws383d, cmp OK).
1. Build: CHAIN="ws384/f384a.py" OUTN=montclair_state_ws384a.blend IDS=none INF=$PWD/montclair_state_ws383d.blend bash scripts/ws384/run384.sh
   then CHAIN="ws384/f384b.py" OUTN=montclair_state_ws384b.blend INF=$PWD/montclair_state_ws384a.blend (ws384a deleted after).
   f384a: new WS384_CCIS_high_block_eave_brackets_UNVERIFIED (WS375 dark red), 19 corbels 0.20 m wide x 0.80 m tall, as deep as the
   soffit (0.45-0.48 m north, 0.80-0.85 m east): north u -3.4, 1.6, 4.4, 7.2, 10.0, 12.8, 15.6, 16.85; east v 24.0..56.0 every 3.2 m
   (43.2 included). Positions skip glass/window-frame hits (no bracket over the big window at u -1.2). West of the step the top follows
   the WS383 sloped soffit (154.12 at v 56.55, slope -0.375). f384b: dark red cover plate u 2.985..2.998, v 56.28..56.62, z 154.28..154.91
   in the same object, over the WS374 wall end f11.
2. WIPs: TAGM=ws384b_main ONLY=1564 bash scripts/ws384/wip384.sh (view 4 = NE corner close-up, V4=55.90,241.05,150.5,41.05,234.37,153.4,35;
   extra384.json = extra383 + WS384). Before: F=montclair_state_ws383d.blend TAGM=ws383d_before D=test ONLY=4.
   Fleck check camera (ws383 close-up): V4=31.2,257.1,158.0,26.62,243.83,154.3,40.
3. Tile t_0_1: web/build/main/chunks.json = scripts/ws384/chunks_ws384_used.json (ws383 plan + WS384 after WS383 in t_0_1);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws384b GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws384.blend back.
