# ws382 RUNBOOK (Dec 13 2026, Void): CCIS high block north eave west of the step made dark red like the rest of the eave; NW corner sliver closed
Evidence: insp382a.out (north eave band u -6..20, v 54..58: WS375 dark red trim east of the step, WS380 white cap west of it),
ray382a.out (NW corner close-up camera rays: OSM west wall top and QF skin top poking above the refit tile), insp382b.out (their vertices).
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws382.blend (= ws381c, cmp OK).
1. Build: CHAIN="ws382/f382a.py ws382/f382b.py" OUTN=montclair_state_ws382b.blend IDS=none INF=$PWD/montclair_state_ws381c.blend bash scripts/ws382/run382.sh
   f382a: WS380 cap material -> WS375_CCIS_high_block_eave_darkred; one pale 'Roof_tile_or_membrane' face in the QF windows mesh at the NW
   corner tip -> QF_CCIS_bracket_darkred_photo. f382b: OSM 'Center for Computing and Information Science walls' v188 (u -3.35, v 54.83)
   154.672 -> 154.00; QF stucco skin v1, v3 (v 56.30) 154.322 -> 154.17. Trial ws382a (f382a only, test 0042) still showed the sliver.
2. WIPs: TAGM=ws382b_main ONLY=1364 V4=19.27,254.61,160.0,23.54,244.9,154.4,45 CB4X=-20,80,165,310 bash scripts/ws382/wip382.sh
   Before: F=montclair_state_ws381c.blend TAGM=ws381c_before D=test ONLY=4 (same V4).
3. Tile t_0_1: web/build/main/chunks.json = scripts/ws381/chunks_ws381c_used.json (unchanged, no new objects);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws382b GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws382.blend back.
