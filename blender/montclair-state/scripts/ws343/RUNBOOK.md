# ws343 — Cole addition plinth joints / service panel base + main ground defects from the Streets handoff (#38, PR #390)
Start: main ws342c (e6082dbf…4012). Backup montclair_state_pre_20261209ws343.blend. Balloon probe first (MemAvailable 3.45 -> 7.0 GB).
1. Read-only: iwrap.py (modifiers off at load, run CHAIN, exit) with insp343a.py (objects at the Streets points), insp343b.py (WF_east_dorm edge columns), dump343.py (patch meshes -> /tmp/dump343.npz, analysed with numpy against the USGS 3DEP 10 m DEM data/skirt_dem_10m.npy), insp343c.py (plinth/panel/ground). pick343.py = ray pick of the close-up.
   CHAIN="ws343/insp343a.py" bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws343/iwrap.py
2. f343a + f343b -> ws343a; f343c -> ws343b (= MAIN, promoted 4:46 PM ET):
   CHAIN="ws343/f343a.py ws343/f343b.py" OUTN=montclair_state_ws343a.blend IDS=none bash scripts/ws343/run343.sh
   CHAIN="ws343/f343c.py" INF=$PWD/montclair_state_ws343a.blend OUTN=montclair_state_ws343b.blend IDS=none bash scripts/ws343/run343.sh
3. WIPs: F=montclair_state.blend TAGM=ws343b bash scripts/ws343/wip343.sh (ONLY=1234; V3 re-aim with V3=...)
4. Tiles (no chunks.json change, no new objects): rm the scene lock first (build_web waits on it), then from the clone
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1 t_1_1 t_1_2" SOURCE_VERSION=ws343b GATE=3000 bash tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
   build_web re-runs supersede.mjs (streets cut on t_-1_-1) because sw_ tiles exist.
5. Ground check before/after (dump_tiles.mjs needs @gltf-transform: run a copy from /workspace/nj-scenes/web/tools/):
   node <copy> /tmp/gc343/before_east 270 340 330 530 models/main --no-instances ; python3 tools/evidence/ground_check.py /tmp/gc343/before_east
   areas: east 270,340-330,530; seam 205,215-275,275; cole -115,-100 to -75,-55. No --lidar (no lidar.npz for these areas on the box).
Revert: copy montclair_state_pre_20261209ws343.blend back to montclair_state.blend.
