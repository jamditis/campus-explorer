# ws330 — Cole Hall beds (#245 follow-up: walk-side beds under the shrub rows; the east block's set-back; wall pebble strip)
Start: main ws329a (72da5a3e…0f50). Backup montclair_state_pre_20261205ws330.blend. Revert: scripts/ws330/ws330_revert_all.sh.
1. Bed meshes from the published tiles' lawn (repo clone, node): cd /workspace/repos/ce-ws330/blender/montclair-state/scripts/ws330 &&
   ln -sfn ../../../../tools/web-export/node_modules node_modules && node beds330.mjs /workspace/nj-scenes/montclair-state/scripts/ws330/beds330.json \
   ../../../../models/main/t_-1_-1.glb ../../../../models/main/context.glb ; rm node_modules
   east 325.8 m² (ws293 band + set-back fill, W end 0.6 m short of the addition's E face), walkN 20.5 m², walkS 20.4 m²,
   pebble strips 42.3 m² (4 pieces); 0 cells over paving.
2. CHAIN="ws330/f330a.py" INF=$PWD/montclair_state.blend OUTN=montclair_state_ws330b.blend IDS=none bash scripts/ws330/run330.sh  (= main)
   f330a: WS293_Cole_north_bed_east_UNVERIFIED -> WS330_Cole_north_bed_east_recess_UNVERIFIED; + WS330_Cole_walk_bed_N/S_under_shrubs_UNVERIFIED
   (WS3_Mulch_bark_dark_brown, collection COLE_plaza_edge_20261016bu); + WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED (new material
   WS330_Pebble_strip_grey_UNVERIFIED, noise grey); 407 Lawn_grass_instanced (3g) points inside the beds deleted. ws330a = same without pebbles.
3. WIPs: F=montclair_state.blend TAGM=ws330b bash scripts/ws330/wip330.sh (keep330.json keeps the WS13/WS7 shrub + grass GN on; extra330.json
   adds the new names). BEFORE: F=montclair_state_pre_20261205ws330.blend TAGM=ws329a_BEFORE D=test ONLY=23.
4. Tiles: web/build/main/chunks.json t_-1_-1: WS293 east name -> 4 WS330 names (619; backup /tmp/chunks_pre_ws330.json). From the clone:
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1" SOURCE_VERSION=ws330b GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
   (.lock moved to .lock.ws330hold during the export). t_-1_-1 5,157,976 -> 5,166,188 B.
