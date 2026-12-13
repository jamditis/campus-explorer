# ws367 RUNBOOK (Dec 11 2026, Void): CCIS brick block top levelled to the wall top with coping (photo 11)
Evidence: insp367a (read-only, insp367a.out): the tan brick wall tops on the CCIS west facade (photos 10/11) run (0.04,9.63) -> (-1.2,9.63) ->
(-1.2,12.02) -> (-3.23,12.02) -> (-3.21,19.0) -> diagonal -> (-7.82,22.01), top 154.67 (153.92 at the NW end of the diagonal). The ws326 grey
over the block followed the LiDAR shed: 154.4 at the west wall rising to ~156.2 at u ~0, with a jagged grey/tile east edge between u -0.5 and 1.
Photo 11 (Joe, Dec 3) shows the block's top as a flat line with a light grey coping and no eave.
1. Build: CHAIN="ws367/f367b.py" OUTN=montclair_state_ws367c.blend IDS=none bash scripts/ws367/run367.sh   (from ws366b; ws367c = MAIN)
   - f367b: bisects the LiDAR roof on u = 0 (straight east edge, v 8.8..22.6); drops 53 roof/eave overhang faces just outside the block's west/south
     walls (v < 21.9); levels the 113 roof faces over the block footprint (u <= 0, v 9.6..22.5) to 154.62 as WS326 grey, split from the rest;
     the outer roof edges on u = 0 and v = 22.5 get a least-squares straight line, closed by 44 vertical stucco faces (the step up to the taller
     CCIS roof); a mitred coping strip (0.12 out / 0.40 in, top 154.85, fascia to 154.45, tan brick below it on the low NW end) on the wall chain;
     28 grey/coping faces east of u = 0 -> WS363 tile ring. The WS325 brick material was added to the roof's slots. Old index in face attr ws367_mi_prev
     (-1 closure, -2 coping).
   - ws367a = f367a (first try: coping as separate quads with black joints, wavy step tops, overhang eave left; test renders/test 20261211-1643);
     ws367b = f367b with the overhang drop to v 22.5 (left a slit at the NW end, test 1645). Both deleted after promotion.
2. WIPs: TAGM=ws367c ONLY=1452 CB4=-20,70,165,240 bash scripts/ws367/wip367.sh (views 1-3 = ws365 cameras; 4 = close-up of the block top from
   the SW; 5 = new west eye-level camera from the lawn W of the block, u -30, v 8).
3. Tile t_0_1: no new objects, chunks.json unchanged; tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws367c GATE=3000
   (move /workspace/nj-scenes/.lock aside during the export).
UNVERIFIED: the step wall from the block top up to the taller roof (u = 0 and v = 22.5) is inferred from the LiDAR heights, not seen in a photo;
the ortho hints tile over the block (photo 11 wins: flat grey-coped top); coping size.
Revert: copy montclair_state_pre_20261211ws367.blend back to montclair_state.blend.
