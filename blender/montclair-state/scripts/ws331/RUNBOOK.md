# ws331 — #243 trees through walls (main-model candidates)
Start: main ws330b (a0be652e…88a9). Backup montclair_state_pre_20261205ws331.blend. Revert: scripts/ws331/ws331_revert_all.sh.
0. Café Diem tulip poplar (the confirmed case): already gone from main (removed ws292, export #294); insp331.py finds no tree within 3.5 m of (-52.9, 69.5).
1. insp331.py / insp331b.py (read-only): every #243 main-model candidate, raycast trunk-to-wall distance at 1.5/4/7 m and crown half-width.
   2020 ortho crops via scripts/ws319/ortho319.py.
2. CHAIN="ws331/f331a.py" INF=$PWD/montclair_state.blend OUTN=montclair_state_ws331a.blend IDS=none bash scripts/ws330/run330.sh
   f331a: deletes the 9 Trees_assets_LiDAR trunks at x=153.5, y 231.5..239.5 (1 m apart, 0.15–3.1 m off Stone Hall's E wall; ortho = roof edge /
   paved strip); moves T_PinOak_L1_0028 (honey locust, Balance Kitchen E wall) 1.5 m E, T_RedMaple_L1_0534 (tulip poplar, Schmitt NW) 3 m off
   Schmitt's wall, T_SugarMaple_L1_0440 (Sprague N side) 1.6 m N; z re-seated by a ground ray.
3. CHAIN="ws331/f331b.py" INF=$PWD/montclair_state_ws331a.blend OUTN=montclair_state_ws331b.blend ... (= main)
   f331b: the same 1 m column runs on south to y 200.5: deletes y>=226.5 (paved strip, crowns reach the wall) and thins the wood-edge part to one
   trunk every 4 m (keeps y 200.5/204.5/208.5/212.5/216.5/220.5 = 0546/0550/0559/0569/0578/0587). 34 names total in deleted331.txt.
4. WIPs: F=montclair_state.blend TAGM=ws331b bash scripts/ws331/wip331.sh. BEFORE: F=montclair_state_pre_20261205ws331.blend TAGM=ws330b_BEFORE D=test ONLY=2.
5. Tiles: web/build/main/chunks.json t_0_1 482 -> 448 names (deleted331.txt; backup /tmp/chunks_pre_ws331.json). From the clone:
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1 t_-1_-2 t_-1_1 t_-1_0" SOURCE_VERSION=ws331b GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
   (.lock moved to .lock.ws331hold during the export).
