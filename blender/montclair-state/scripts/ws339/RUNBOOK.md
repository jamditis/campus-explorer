# ws339 — Cole east block set-back planting + 2020 addition east face + SC north door (#348)
Start: main ws333b (8a907460…f407). Backup montclair_state_pre_20261206ws339.blend. Revert: scripts/ws339/ws339_revert_all.sh.
0. Blender was blocked ~14 h by balloon reclaim; scripts/ws339/probe_balloon.py (allocates up to 3 GB in 100 MB steps, stops at 1.3 GB avail) deflated it (MemAvailable 2.8 -> 7.4 GB at 10:38 AM ET).
1. insp339*.py (read-only): addition east face TZ_Cole_north_addition_UNVERIFIED = 4 bays (glass x -97.1..-94.6, y -79.7/-76.1/-72.5/-68.9), all quads square (insp339g: 0 leaning quads in TZ_Cole_windows_EN); the LiDAR 'Cole Hall 2020 north addition' mesh with the ground-following glass is hide_render=True. So no skew to fix on that face (it was perspective + the wall's 13 deg rotation).
2. f339a.py (CHAIN, ws339a): court rows (444 plants first pass), mulch strip + 11 round shrubs + black globe lamp along the walk (fit of the paving mesh's S edge), plinth, bay-1 stucco infill (4 -> 3 windows), extra horizontal mullions, framed louvre/door service panel + concrete threshold.
   f339b.py (ws339b): court plants smaller/denser (784 plants, 33 rows, r 0.2 m, ~0.4 m high).
   f339c.py (ws339c = MAIN): #348 door pair (dark frame, glass, transom, concrete threshold) in the ws303 1.4 x 2.4 m doorway (-7.67, 333.28).
   run: CHAIN="ws339/f339X.py" INF=<prev> OUTN=montclair_state_ws339X.blend IDS=none bash scripts/ws339/run339.sh
3. WIPs: F=montclair_state.blend TAGM=ws339c bash scripts/ws339/wip339.sh ; SC views: bash scripts/ws339/wipsc339.sh (extra339.json lists the new names for the subset renderer).
4. Tiles: web/build/main/chunks.json: new WS339_Cole_* names -> t_-1_-1, door -> t_-1_1 (backup /tmp/chunks_pre_ws339.json); from the clone SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1 t_-1_1" SOURCE_VERSION=ws339c GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
