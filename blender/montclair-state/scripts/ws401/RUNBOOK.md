# ws401 runbook (Dec 16 2026, 12:34 PM ET start, interrupted; resumed 2:37-~3:30 PM ET, Void)
Direction (Joe, Dec 14 4:21 PM ET, coordinator log PARENT_NOTES.md on Void's box, not in the repo): judge by "does it look like the real thing" from eye level and from above.
1. Evidence: 2020 NJOGIS ortho (data/ortho2020.png, crop /workspace/ws401tmp/ortho_lh.jpg) shows Life Hall's sloped perimeter band as the same pale
   colour as its flat membrane roof; only two hipped pavilions are red tile: the north pavilion (v > 87.3, u < 13.8) and the west hip
   pavilion (u < -5.6, v 61.5..75.3). The model had red tile on the whole band since ws19 (roofforce em_ringforce=1 on all slopes), with a
   stepped inner edge.
2. f401a (12:45 PM): clear em_ringforce on the pale band's slope faces; drop inner-edge hip/ridge cap tiles outside the pavilions.
   f401b (12:52 PM): Life Hall gets its own copy of Roof_tile_or_membrane (Roof_tile_or_membrane__life_ws401) with the flat-roof bump on non-tile faces.
   f401c (1:16 PM): remove 2,793 duplicate tile faces of WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED that sat on the roof surface.
   (session interrupted here; ws401c still had red blotches on the east band at eye level)
3. Resume: f401d (Mix.007 membrane gate, no visible effect), f401e (vertex-domain clear; attribute is FACE domain, 2 faces), insp401u ray
   probe: the blotches are the Life Hall roof itself. f401f: in the Life Hall material, Mix.008 (tile vs membrane colour) factor =
   max(Math.038, EM_inv), so faces not forced tile always take the membrane. Blotches gone (trial 1445).
   f401g (dropped): force tile on pavilion slope faces; ragged triangle-stepped edge (trial 1448).
   f401h: the tile mask in the Life Hall material comes from world position: sloped (0.3 < normal z < 0.97) AND inside the two pavilion
   boxes in the building's u/v axes. Straight tile/membrane split (trial 1450). Applied on ws401f (not g).
4. ws401h promoted 2:50:46 PM ET, sha256 672b90fe0ed4941b213674c526f8dea62002286dd59ff9c8553edbe499fb7bcb; backup montclair_state_pre_20261216ws401.blend = ws400z (cmp OK).
5. Tiles: t_0_0 (Life Hall roof, caps, WS281) KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_0_0" SOURCE_VERSION=ws401h GATE=3000 build_web.sh in ce-ws339
   (.lock moved aside during the run). The band colour is shader-only (Blender); the viewer gets the cap and duplicate-face removals.
Build: CHAIN=ws401/f401X.py INF=... OUTN=montclair_state_ws401X.blend bash scripts/ws401/run401.sh
Revert: copy montclair_state_pre_20261216ws401.blend (= ws400z) back.
