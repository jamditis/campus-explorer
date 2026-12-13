# ws381 RUNBOOK (Dec 12 2026, Void): release model-20261212; CCIS NE hip ridge cap; leftover coping strip on the west slope removed
0. Release: byte copy of main ws381c (c8f336f0...7299) -> exports/model-20261212/montclair_state_20261212.blend; ver381.py (= ver369.py):
   F=<copy> WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws381/ver381.py -> ver381.out
   (10,624 objects, 5,990 meshes, 184/184 images packed, libs [], strip hits []; zstd header). gh release create model-20261212
   --target c5886fc (campus-explorer main) with exports/model-20261212/NOTES.md + SHA256SUMS.txt; staging copy deleted after the digest check.
Evidence: insp381a.out (hip edges of the CCIS roof objects; WS374 NE hip (18.3,57.2,154.6)->(12.6,52.0,157.0) is the only uncapped
high block hip), insp381b.out (everything along the west eave near the NW corner; 'el coping strips' faces lying on the tile).
1. Build: CHAIN="ws381/f381b.py ws381/f381c.py" OUTN=montclair_state_ws381c.blend IDS=none INF=$PWD/montclair_state_ws380c.blend bash scripts/ws381/run381.sh
   (from ws380c; ws381c = MAIN). f381b: WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED, half-round (r 0.15 m, crown ~12 cm above
   the hip line), 24 stations ray-cast onto the WS374 roof, own mesh + material copy WS381_CCIS_NE_hip_cap_tile.
   f381c: 13 'el coping strips' faces on the west slope (u -4.45..-3.75, v 22.6..56.2) and the 6-face WS380 stub to the north cap deleted.
   Trials: ws381a (f381a, 6 cm crown, barely visible, test 2036), ws381b (f381b only, test 2038), ws381d (+f381d: cap west end to
   u -4.62 to cover the corner tile; read as a box end past the corner, test 2046; not used). NW corner checks test 2040 (ws381b), 2044 (ws381c).
2. WIPs: TAGM=ws381c_main ONLY=1346 V4=55.76,239.59,164.0,40.79,235.14,155.6,45 CB4X=-20,80,165,310 bash scripts/ws381/wip381.sh
   (extra381.json = extra380 + WS381 name). Before: F=montclair_state_pre_20261212ws381.blend TAGM=ws380c_before D=test ONLY=4 (same V4).
3. Tile t_0_1: web/build/main/chunks.json = ws380's corrected plan + WS381 object in t_0_1 (copy chunks_ws381c_used.json);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws381c GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (branch void/ws381-ccis-ne-hip-cap). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261212ws381.blend back.
