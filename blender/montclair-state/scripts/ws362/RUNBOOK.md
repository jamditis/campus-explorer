# ws362 — CCIS E face first bay: barrel tiles down to the left fascia, ridge caps on the ws360 hip, air terminals at the rail ends (photo 09)
Start: main ws361b (69c8dadc…b5a1). Backup montclair_state_pre_20261211ws362.blend = ws361b (cmp checked). PR #415 (ws361) merged 6:39 AM ET first.
Evidence: photo 09 (/tmp/ws356/p09_top.jpg; roof zoom /tmp/ws362/p09_roofzoom.png): barrel tiles run down to the fascia with rounded ends on the left eave
(the model had a flat slab with a tile tint); thin silver spikes stand at the snow-guard rail ends; hips carry rounded cap tiles.
Probe: insp362a (materials, WS356 verts): Roof_tile_or_membrane has a normal-Z gate (flat faces read as membrane), so the near-flat eave top was modelled as geometry instead of re-materialled.
1. Build: CHAIN="ws362/f362a.py" OUTN=montclair_state_ws362b.blend IDS=none bash scripts/ws362/run362.sh   (from ws361b; ws362b = MAIN)
   ws362a = first pass (f362a_pass1.py: one long barrel per row, lighter tone); not promoted. Revised f362a: lapped 0.36 m tiles, darker tone.
   New object WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED (3510 faces, 0 non-manifold), new material WS362_CCIS_barrel_tile_terracotta:
   35 rows of barrel tiles every 0.22 m (v 8.50-15.98), 4 lapped tiles per row from u 18.58 (3 cm past the fascia) back to u 17.26, crest <= 5.3 cm (rail tube bottom 5.8 cm);
   half-round caps r 0.085 m on both front hips and the ridge of the ws360 hip; 4 galvanised air terminals (r 8 mm, 0.45 m, 8 cm base plates) at the rail ends.
   NOTE: object names over 63 chars get truncated by Blender (the first try lost "ERIFIED" and dropped out of the extras list).
2. WIPs: TAGM=ws362b bash scripts/ws362/wip362.sh (extra362.json = extra361 + WS362).
3. Tile t_0_1: chunks.json t_0_1 + WS362 (456 -> 457), tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws362b GATE=3000.
UNVERIFIED: tile pitch 0.22 m and length 0.36 m, cap radius, rod height and count (photo shows rods at the rail ends; the left section's hip apex rod is outside this bay).
Revert: copy montclair_state_pre_20261211ws362.blend back to montclair_state.blend.
