# ws365 — CCIS: flat roof deck with a straight edge, tile up to it (2020 ortho)
Start: main ws364c (00c12364…4d40). Backup montclair_state_pre_20261211ws365.blend = ws364c (cmp checked).
Evidence: NJ 2020 ortho (data/ortho2020.png, sampled in the bay frame and overlaid with the roof faces by overlay365.py / overlay365b.py / fit365.py):
the CCIS north block is a white flat deck with a straight outline, ringed by red tile on all four slopes.
Probes:
- insp365a: CCIS LiDAR roof materials by slope class and side; flat faces at z 156.92 (365), 146 and 141 (lower parts).
- insp365b: dumps the roof faces (local json, not committed) for the overlays. The LiDAR flat top is a world-axis-aligned plateau at z 156.92,
  x 15.3..23.3, y 198.4..231.4 (min-area fit), about 22 deg off the building, so the membrane/tile boundary was a stair-step with grey tongues.
1. Build: CHAIN="ws365/f365a.py" OUTN=montclair_state_ws365c.blend IDS=none bash scripts/ws365/run365.sh   (from ws364c; ws365c = MAIN)
   - f365a: 175 Roof_tile_or_membrane slope faces (nz 0.3-0.97, z > 153.5) outside the deck outline -> WS363_CCIS_roof_tile_ring (old index in face attr ws365_mi_prev);
     new WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED: flat membrane n-gon at z 156.96 over the plateau rectangle clipped by u <= 11.0 (keeps the ws363 bay ring)
     and v >= 14.5, light grey membrane (faint 3 m lap seams, slight mottling), 0.25 m light grey coping 8 cm up with a fascia down to the LiDAR surface - 0.10 (0.30-1.0 m).
   - ws365a (deck = ortho rectangle in the bay frame, sheet draped on the LiDAR) covered the east tile slope and hung a deep skirt: dropped.
   - ws365b = ws365c without the seams/mottling; both trials deleted after promotion.
2. WIPs: TAGM=ws365c bash scripts/ws365/wip365.sh (extra365.json = extra364 + WS365; view 4 = same camera as ws364's close-up for before/after).
3. Tile t_0_1: chunks.json t_0_1 + WS365 (459 -> 460), tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws365c GATE=3000.
UNVERIFIED: deck outline (follows the LiDAR plateau, not the ortho rectangle, which is wider in the north-east; the model's north-east roof is lower there),
coping size, membrane tone, seam spacing. Not changed: WS326 grey faces over the brick block (photos 10/11), the north part of the roof beyond y 231.4.
Revert: copy montclair_state_pre_20261211ws365.blend back to montclair_state.blend and drop the WS365 name from chunks.json.
