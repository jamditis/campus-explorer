# ws366 — CCIS west slope north of the tan brick block: grey to tile (NJ 2020 ortho)
Start: main ws365c (17301947…c0d3). Backup montclair_state_pre_20261211ws366.blend = ws365c (cmp checked).
Evidence: insp365c / insp366a (read-only): the tan brick walls (photos 10/11) stop at v 22.0 (top 154.7) in the bay frame, but ws326 had
recoloured the CCIS LiDAR roof grey out to v 33.2. North of v 22.5 those faces are one slope rising from u -9 (z ~154) to a shelf at ~156.2
(u -3..0) under the ws365 deck edge (z 157). The NJ 2020 ortho shows red tile on that strip.
1. Build: CHAIN="ws366/f366a.py" OUTN=montclair_state_ws366b.blend IDS=none bash scripts/ws366/run366.sh   (from ws365c; ws366b = MAIN)
   - f366a: bisects the 25 roof faces crossing v = 22.5 (u -11..1.5) so the edge is straight at the block's north end, then moves 184 WS326 grey
     faces, 12 WS326 coping faces and 31 gated Roof_tile_or_membrane slope faces (u -11..0.5, v 22.5..34, z > 153) to WS363_CCIS_roof_tile_ring
     (old index in face attr ws366_mi_prev). Faces over the brick block (v <= 22.5) keep the ws326 grey.
   - ws366a = same without the bisect (stair-step grey/tile edge, test renders/test 20261211-1441); deleted after promotion.
2. WIPs: TAGM=ws366b CB4=-20,70,165,240 bash scripts/ws366/wip366.sh (views 1-3 = ws365 cameras; view 4 = new close-up from the west of the slope
   meeting the deck; ONLY=5 = high oblique from the west, check only).
3. Tile t_0_1: no new objects, chunks.json unchanged; tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws366b GATE=3000
   (move /workspace/nj-scenes/.lock aside during the export).
UNVERIFIED: the ortho's separate white flat roof at about u -12..-5, v 20..30 (no LiDAR roof there above the terrain; not built); the ortho also
shows tile over the brick block itself (u -4..0, v 10..22), photo 11 shows only the block's flat grey-coped top: left grey; the jagged east edge of
that grey patch (u ~0) is from ws326/ws365 and not changed.
Revert: copy montclair_state_pre_20261211ws366.blend back to montclair_state.blend.
