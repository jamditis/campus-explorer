# ws403 runbook (Dec 16, 6:37-~7:00 PM ET)
Goal: Life Hall's west tile pavilion as a clean hip roof (rule from Joe, Dec 14 4:21 PM ET, source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE"), plus white bars seen on the tile above the eave.
Findings: the white bars were Life Hall window reveal head pieces (Stucco_plain_white) reaching 145.0-145.7, above the eave joint at 145.37 (488 verts above 145.0).
1. Dump ws402c Life Hall meshes in world coords: /workspace/ws403tmp/d403.py -> d403.json.
2. geo403.py (SNAP=0.42): outline from material-0 faces (closing 0.6 m, simplify 0.15). Distance to outline = Euclidean to segments and convex corners; at reflex corners the larger of the two adjacent edge-line distances (straight valleys, not cones). Verts with two nearest features within SNAP moved onto the bisector, verts near d=W moved onto the crease, z = 145.37 + K*min(d,W) (fit402). Region u<1, 55<v<82 (W pavilion + valleys + main band beside it; a smaller region left steep seams at its edge). 964 verts, move p95 0.24 m. chk403.py counts steep faces (1 left).
   Failed tries: ws403a-d (edges extended 4 m / no corner terms gave a trench through the pavilion and fins at the valleys).
3. f403a.py: applies lh403_xyz.json, flat-shades touched membrane faces, clips reveal verts above 145.0 to 145.0, and switches the W pavilion tile mask in Roof_tile_or_membrane__life_ws401 to u + 6.5 < min(v - 62.44, 73.42 - v) (nodes LH403_*), feeding LH401_w1 instead of LH401_uW.
Build: SNAP=0.42 python3 scripts/ws403/geo403.py; CHAIN="ws403/f403a.py" INF=$PWD/montclair_state.blend OUTN=montclair_state_ws403e.blend bash scripts/ws401/run401.sh
Main = ws403e, sha256 437f9e3c83c2dc74aeb312f4155713410c4e4d615e9359955d3d9781017df785, 339,435,164 B, promoted 6:48:46 PM ET; backup montclair_state_pre_20261216ws403.blend (= ws402c, cmp OK).
Renders: scripts/ws403/r403.sh (ws402 shots 1-4 plus 5 = close-up of the W pavilion from W). WIPs: r401.sh ONLY=178b and r403.sh ONLY=45.
Tiles: t_0_0 (export403.log EXIT 0), branch ws403-life-hall-west-pavilion (fe07449c) pushed in ce-ws339; PR left to the parent.
