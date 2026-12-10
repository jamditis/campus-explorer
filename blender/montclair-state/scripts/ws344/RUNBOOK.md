# ws344 — Cole pebble strip as gravel + edging, panel head sliver, court plant leaf clumps; east-edge ground_check check
Start: main ws343c (6b519cee…451b). Backup montclair_state_pre_20261209ws344.blend. Balloon probe first (3.5 -> 5.6 GB).
1. Read-only: CHAIN="ws344/insp344a.py" bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws344/iwrap.py
   (pebble strip / plants / panel materials, strip verts, WF_east_dorm grid near the two findings, ray pick of the panel head).
2. f344a + f344b -> ws344a; f344c -> ws344b; f344d -> ws344c (= MAIN, promoted 6:50:44 PM ET):
   CHAIN="ws344/f344a.py ws344/f344b.py" OUTN=montclair_state_ws344a.blend IDS=none bash scripts/ws344/run344.sh
   CHAIN="ws344/f344c.py" INF=$PWD/montclair_state_ws344a.blend OUTN=montclair_state_ws344b.blend IDS=none bash scripts/ws344/run344.sh
   CHAIN="ws344/f344d.py" INF=$PWD/montclair_state_ws344b.blend OUTN=montclair_state_ws344c.blend IDS=none bash scripts/ws344/run344.sh
3. WIPs: F=montclair_state_ws344b.blend bash scripts/ws344/wip344.sh (ws344c only joins the edging into the strip object).
4. Tile t_-1_-1: rm the scene lock, then from the clone
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1" SOURCE_VERSION=ws344c GATE=3000 bash tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
5. Ground check before/after, Cole box -115,-100 to -75,-55 (copy of tools/evidence/dump_tiles.mjs in /workspace/nj-scenes/web/tools/).
East-edge findings: DEM check with data/skirt_dem_10m.npy (d3(x,y)=D[int((2000-y)/10), int((x+2000)/10)]); no change.
Revert: copy montclair_state_pre_20261209ws344.blend back to montclair_state.blend.
