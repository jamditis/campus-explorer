# ws370 RUNBOOK (Dec 11 2026, Void): CCIS north stair tower top closed (dark opening), west eave lip trimmed at the tower; high-block east rebuild planned (PLAN.md)
Evidence (read-only): probe370a/b.out (ray casts from the ws368 north eye camera, wip370.sh view 6, through the dark rectangle) hit the dark red
underside of WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED (z 153.80) inside the high block; insp370a.out: the north wall skin
(QF_CCIS_stucco_skin_recessed_openings_photo, v 56.31..56.58) rises to 154.32 west of u 1.46, but its east column u 1.46..2.96 stops at 150.98
and the QE east cover wall ends at v 56.0, leaving a 1.5 x 3.3 m slot open to the sky. probe370c.out + insp370b.out: the west eave lip
(QF_CCIS_windows_red_frames_spandrels_brackets_photo faces 1028..1033, v 34.19..57.21) ran 0.63 m past the tower's north face.
No photo shows the tower top (Dec 3 set covers the E bay and the link); UNVERIFIED.
1. Build: CHAIN="ws370/f370a.py ws370/f370b.py" OUTN=montclair_state_ws370b.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws370/run370.sh
   (from ws369b; ws370b = MAIN). f370a: WS370_CCIS_N_stair_tower_top_infill_UNVERIFIED, stucco box u 1.46..2.96, v 55.95..56.58, z 150.98..154.32.
   f370b: the eave lip's 4 north-end vertices pulled back to v 56.58. ws370a = f370a only (test 20261211-2237, 2239); deleted.
2. WIPs: TAGM=ws370b ONLY=1564 bash scripts/ws370/wip370.sh (view 4 = new close-up of the tower top from the N/NE, u 8 v 72 z 158).
   Before: TAGM=ws369b F=montclair_state.blend D=test ONLY=4 (renders/test 20261211-2235).
3. Tile t_0_1: chunks.json t_0_1 + WS370 name (463 -> 464); tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws370b GATE=3000
   (.lock moved aside during the export, restored). insp370c.out: roof height grid u -10..4, v 16..36 (west-slope shelf, planning only).
Revert: copy montclair_state_pre_20261211ws370.blend back to montclair_state.blend and drop the WS370 name from chunks.json.
