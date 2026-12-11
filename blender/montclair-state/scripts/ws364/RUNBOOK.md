# ws364 — CCIS: tile to the top of the far ridge north of the first bay; eave along the north wing's east facade (photo 09)
Start: main ws363e (159232b4…9009). Backup montclair_state_pre_20261211ws364.blend = ws363e (cmp checked).
Evidence: Joe's photo 09 (right edge): tile runs to the top of the CCIS roof north of the first bay too, and the deep dark-red eave (fascia, soffit, curved bracket) carries on north.
Probes (all on ws364a, base meshes):
- insp364a: CCIS LiDAR roof has no smooth faces; roofc is POINT/FLOAT_COLOR. 265 slope faces (nz 0.6-0.97) north of the ws363 ring touch a roofc vertex with alpha < 0.02,
  so the alpha gate (Math.003 LESS_THAN 0.02 -> OH_gate03 -> Mix.008) greys part of each such face: that is the far-ridge grey band. Ortho-derived mask at the ridge; photo shows tile.
- insp364b: picks from the close-up camera: the pale band above the north wing's windows is the LiDAR roof's Wall_stucco_mission skirt (nz 0.19) behind the wall top.
- insp364d/e: north wing east facade = QE_CCIS_drape_cover_wall_east_UNVERIFIED, s -3.59..32.37 from the bay, top z 154.02, top-floor heads 152.00, no eave object.
1. Build: CHAIN="ws364/f364a.py ws364/f364b.py" OUTN=montclair_state_ws364c.blend IDS=none bash scripts/ws364/run364.sh   (from ws363e; ws364c = MAIN)
   - f364a: 326 slope faces of 'Center for Computing and Information Science roof (LiDAR)' (Roof_tile_or_membrane, v > 21.6, u >= -1, nz 0.6-0.97) -> WS363_CCIS_roof_tile_ring.
     Old indices in face attr ws364_mi_prev. Flat top (nz > 0.97) keeps the membrane.
   - f364b: new WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED (52 faces, 0 non-manifold): slab along the facade s -3.50..32.30, soffit 153.80, fascia front 153.80-154.12 at 1.10 m out,
     tile top rising back to 154.55 at 2.75 m behind the wall face (covers the stucco trough); curved brackets at both ends (WS356 profile, 1.00 m out).
     Materials: QF_CCIS_bracket_darkred_photo (soffit, fascia, ends, brackets), WS363_CCIS_roof_tile_ring on the top.
   - ws364a = f364a only; ws364b = first f364b with Eave_tile_top_soffit_under on the top (read as a plain band); both deleted.
2. WIPs: TAGM=ws364c bash scripts/ws364/wip364.sh (extra364.json = extra363 + WS364; view 4 is a new close-up of the far ridge and north-wing eave from the E).
3. Tile t_0_1: chunks.json t_0_1 + WS364 (458 -> 459), tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws364c GATE=3000.
UNVERIFIED: north extent of the tile faces, eave overhang/fascia/soffit heights, bracket count beyond the photo frame, tile-top pitch (much flatter than the roof).
Revert: copy montclair_state_pre_20261211ws364.blend back to montclair_state.blend and drop the WS364 name from chunks.json.
