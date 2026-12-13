# ws380 RUNBOOK (Dec 12 2026, Void)
Evidence: ray380a.out (camera rays over the north eave band in the ws379 close-up view + extents of the WS370-WS379 CCIS objects),
insp380a.out (OSM CCIS wall faces and old coping strip faces near the NW corner of the high block).
1. Build: CHAIN="ws380/f380a.py" OUTN=montclair_state_ws380c.blend IDS=none INF=$PWD/montclair_state_ws379d.blend bash scripts/ws380/run380.sh
   (from ws379d; ws380c = MAIN). f380a: OSM CCIS wall top verts at v 56.30 (u -0.49, -1.92, -3.34; 154.67) down to 154.28; 6 faces of the
   old diagonal coping strip piece (u -3.64..-1.88, v 56.08..56.57) deleted; new WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED: one
   straight cap u -4.25..3.0, v 56.10..56.76, top 154.365, plus a stub carrying the west coping strip (u -4.11..-3.81) from v 54.86 to the cap.
   Trials: ws380a (same, cap only), ws380b (cap ending 8 cm past the OSM wall corner u -3.34; left the diagonal coping pieces) - deleted.
2. WIPs: TAGM=ws380c_main ONLY=1364 V4=36.09,258.27,166.0,29.63,238.19,155.5,40 CB4X=-20,80,165,310 bash scripts/ws380/wip380.sh
   (extra380.json = extra379 + WS380 name). Before: F=montclair_state_pre_20261212ws380.blend TAGM=ws379d_before D=test ONLY=4 (same V4).
3. Tile t_0_1: web/build/ was lost in the 6:04 PM ET box replacement (no chunks.json, raw/ or objects.json left), so a fresh chunk plan:
   KEEP_RAW=1 ONLY=t_0_1 SOURCE_VERSION=ws380c GATE=3000 bash tools/web-export/build_web.sh (no SKIP_PLAN) in /workspace/repos/ce-ws339
   (branch void/ws380-ccis-north-eave-coping). Commit only the t_0_1 files (paint.py sees only t_0_1's raw sidecar now, so the other
   paint sheets it rewrites/drops in models/main are NOT committed).
Revert: copy montclair_state_pre_20261212ws380.blend back.
