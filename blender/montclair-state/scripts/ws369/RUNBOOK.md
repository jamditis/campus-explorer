# ws369 RUNBOOK (Dec 11 2026, Void): release model-20261211; CCIS deck west edge cut straight on u = 0.3, west tile slope as one plane (LiDAR + NJ 2020 ortho)
0. Release: byte copy of main (ws368c, a767f099...70ed) -> exports/model-20261211/montclair_state_20261211.blend; ver369.py (= ver357.py) in Blender 4.5:
   F=<copy> WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws369/ver369.py -> ver369.out
   (10,613 objects, 5,979 meshes, 184/184 images packed, libs [], strip hits []). gh release create model-20261211 --target 47ba664; staging copy deleted.
Evidence: insp369a.out (read-only, ws368c): the ws365 deck (world-axis LiDAR plateau) ran west of u 0.3 on a diagonal and at v 33..44 past the
west wall (u ~-4.2) by up to ~2.3 m with a 1 m fascia over nothing. LiDAR west slope for v 35..53: z = 154.42 + 0.447 (u + 4.0) from the eave
(u -4.0) to ~156.0 at u -0.5, then a ~0.7 m step to the 156.92 deck within one LiDAR post. The 2020 ortho (ws365/ws368 overlays) puts the deck at u ~0..11.
1. Build: CHAIN="ws369/f369b.py" OUTN=montclair_state_ws369b.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws369/run369.sh (from ws368c; ws369b = MAIN)
   - f369b: ws365 deck bisected on u = 0.3, west part removed (579 -> 429 faces, cut v 25.30..44.02); LiDAR roof verts capped at the plane
     (region A v 35..50.5, u -4.3..1.5; region B v 26.5..35, u -1.5..1.5 at plane + d(v) so it meets the slope at u -1.5; 30 verts, only lowered);
     48 Roof_tile_or_membrane faces west of u 0.3 -> WS363 tile ring (attr ws369_mi_prev); ws368 hip tile mesh west of u 0.3 capped at the plane,
     464 faces lying on the LiDAR dropped; ws368 strip's west coping removed (34 faces); new WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED:
     straight coping (ws365 profile, grey) + stucco parapet face along u = 0.3 from v 25.30 to 49.5, bottom = LiDAR - 0.10 (155.76..156.66).
   - ws369a = f369a (LiDAR capped only west of u 0.3 in v 35..50.5: teeth of LiDAR triangles in front of the parapet, test 20261211-2039). Deleted.
2. WIPs: TAGM=ws369b ONLY=1354 bash scripts/ws369/wip369.sh (view 4 = new close-up of the deck west edge from the W/NW, u -15 v 46, high).
   Before: TAGM=ws368c F=montclair_state_ws368c.blend D=test ONLY=4 (renders/test 20261211-2041).
3. Tile t_0_1: chunks.json t_0_1 + WS369 name (462 -> 463); build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws369b GATE=3000 (.lock moved aside during the export).
UNVERIFIED: parapet height (LiDAR step, no photo), plane fit, stucco parapet face; region B (v 26.5..35) keeps a soft LiDAR hump next to the deck.
Revert: copy montclair_state_pre_20261211ws369.blend back to montclair_state.blend and drop the WS369 name from chunks.json.
