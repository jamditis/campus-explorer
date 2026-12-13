# ws388 RUNBOOK (Dec 13 2026, Void): CCIS high block west eave reads as tile; plain salmon band gone
Problem: every high oblique from the NW since ws37x showed a flat, plain salmon band about 1 m wide along the high block's west eave
(and a light slab at the brick block corner), looking like a board laid on the tile (renders/wip 20261213-1051; close-up
renders/test 20261213-1259). proj388.py places it on the west slope at the eave, not the north eave.
Evidence: insp388d.out (near-flat and up-facing faces on the west slope by material), insp388e.out (QF west eave slab faces and the
LiDAR tile heights), insp388f.out (rays through the band pixels of the close-up camera): the band is the LiDAR roof object's own eave
strip, material Eave_tile_top_soffit_under (plain salmon, no tile texture), lying within 1-2 cm of the QF west eave slab
(Roof_tile_or_membrane); the two fight and the plain strip wins. Architect's Oct 2018 exterior photos (never committed): tile runs
to the fascia on every CCIS eave.
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws388.blend (= ws387b, cmp OK).
1. Build (each step: CHAIN="ws388/<f>.py" OUTN=montclair_state_ws388<x>.blend IDS=none INF=<previous> bash scripts/ws388/run388.sh):
   f388a (main -> ws388a): copy of the tile material with Geometry Normal Z clamped to 0.90 (the shader paints faces with normal z
   above ~0.93 as flat roof); put on the two near-flat tile tops of the WS383 north eave overhang W of the step (small tone change at
   the north eave edge in close-ups).
   f388b (-> ws388b): same clamp on near-flat tile faces of the LiDAR west slope (u < 0.30; 103 WS363 + 8 Roof_tile_or_membrane + 1
   eave face); no visible change in the oblique (kept: these are tile, not flat roof).
   f388c (-> ws388c): the QF west eave and brick block diagonal eave slabs had inward normals; 11 faces flipped. No visible change.
   f388d (-> ws388d): the fix. LiDAR roof up-facing Eave_tile_top_soffit_under faces west of u -3.4 (52) and QF Roof_tile_or_membrane
   slab faces (10) get WS388_63_CCIS_roof_tile_ring_eave_no_flatmask (f388b's copy of the slope's own tile). Material only.
2. WIPs: TAGM=ws388d_main ONLY=1456 bash scripts/ws388/wip388.sh (1 = high oblique from the NW, 4 = close-up of the west slope from
   above the NW, 5 = W lawn eye, 6 = N lawn eye). Before: F=montclair_state_pre_20261213ws388.blend TAGM=ws387b_before D=test ONLY=4.
3. Tile t_0_1: chunk plan unchanged (no new objects): web/build/main/chunks.json = scripts/ws387/chunks_ws387_used.json;
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws388d GATE=3000 bash tools/web-export/build_web.sh in the repo clone
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws388.blend back.
