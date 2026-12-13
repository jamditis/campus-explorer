# ws368 RUNBOOK (Dec 11 2026, Void): CCIS deck north end, tile hip down from it (NJ 2020 ortho)
Evidence: ortho368.py / ortho368.png (2020 ortho resampled in the bay frame next to the ws365 LiDAR roof dump, heights table in the log):
the ortho's white deck runs straight north to v ~50 (u ~0..11) with tile v 51..56; the ws365 deck stopped at the LiDAR plateau's north edge
(world y 231.4 = the line (-6.5,41.1)-(0.86,44.3) in the bay frame) with a 0.5-1 m fascia over a lumpy LiDAR slope with a dark trough.
insp368a (read-only): the model's high block ends on a near world-north line (u ~3 at v 45..50); east of it the LiDAR roof drops to the lower
east roof (141) behind the QE cover wall; walls top 154.7, WS364 north eave 153.1..154.6 at v 55-56.4. insp368b: LiDAR heights at test points.
1. Build: CHAIN="ws368/f368c.py" OUTN=montclair_state_ws368c.blend IDS=none INF=$PWD/montclair_state_ws367c.blend bash scripts/ws368/run368.sh
   (from ws367c; ws368c = MAIN)
   - f368c: new WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED (membrane at 156.96 + coping as ws365) over A(0.3,44.06) B(0.86,44.3) C(2.2,44.88)
     D(2.2,49.5) E(0.3,49.5); 7 old-deck coping faces on A-B removed (now inside the deck); new WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED
     (0.25 m grid, WS363 tile ring material): z = 156.92 - 0.42 * hip distance to the nearer deck, floored at the LiDAR roof + 1 cm; cells
     off the high block (LiDAR < 153.5), inside a deck, at the LiDAR floor or floating > 1.6 m are skipped. The LiDAR roof is not edited.
   - ws368a = f368a (raised 35 LiDAR roof vertices: sawtooth slope, test renders/test 20261211-1834); ws368b = f368b (hip mesh at 0.35 m/m,
     deck east edge u 3.0: gaps where the LiDAR drops faster, tall fascias left, test 1836). Both deleted after promotion.
2. WIPs: TAGM=ws368c ONLY=1364 bash scripts/ws368/wip368.sh (views 1-3 = ws365 cameras; 4 = close-up of the deck north end from the NW, high;
   6 = new north eye-level camera from the lawn N of CCIS, u -12 v 115). Before: TAGM=ws367c F=montclair_state_ws367c.blend D=test ONLY=4.
3. Tile t_0_1: chunks.json t_0_1 + the two WS368 names (460 -> 462); tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws368c
   GATE=3000 (move /workspace/nj-scenes/.lock aside during the export).
UNVERIFIED: deck east edge u 2.2 (model limit; the ortho deck reaches u ~11, but the model's high block ends at u ~3), north edge v 49.5
(ortho +-1 m), hip pitch 23 deg (chosen so the slope lands on the WS364 eave), coping as ws365.
Revert: copy montclair_state_pre_20261211ws368.blend back to montclair_state.blend and drop the two WS368 names from chunks.json.
