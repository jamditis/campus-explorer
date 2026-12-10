# ws349 — UNIFY #38 Chapin S lot: SW corner lawn fill, island N curb along the drive, lawn edge W of it
Start: main ws348c (f61450fe…530b). MemAvailable 13.8 GB.
1. Backup montclair_state_pre_20261210ws349.blend = ws348c. Read-only via scripts/ws344/iwrap.py: insp349a (objects in the SW corner box),
   probe349a (WS129f apron boundary verts vs evaluated ground; S curb W end vs ground), probe349b (island N edge vs WS128 drive S edge).
   LiDAR (scripts/ws129/las129.npy, class 2): 12-19 cm step up from the drive to the island at x -235..-229.5, none at x -237.
2. Builds (scripts/ws349/run349.sh; common349.py = shared helpers):
   CHAIN="ws349/f349a.py" OUTN=montclair_state_ws349a.blend IDS=none bash scripts/ws349/run349.sh
   CHAIN="ws349/f349a.py ws349/f349b.py" OUTN=montclair_state_ws349b.blend IDS=none bash scripts/ws349/run349.sh
   CHAIN="ws349/f349c.py" INF=$PWD/montclair_state_ws349b.blend OUTN=montclair_state_ws349c.blend IDS=none bash scripts/ws349/run349.sh  (= MAIN)
3. Subset renders need scripts/ws349/extra349.json (the 4 new objects are not in bbox205.json). Survey: s349.sh; WIPs: wip349.sh.
4. Tile t_-2_-2: web/build/main/chunks.json t_-2_-2 gets the 4 WS349 names; rm the scene lock while build_web runs
   (SKIP_PLAN=1 ONLY=t_-2_-2 SCENE=main from the clone); ground_check lot box -250,-270 to -180,-225 and tile box -320,-320 to -160,-160 before/after.
Revert: copy montclair_state_pre_20261210ws349.blend back to montclair_state.blend and drop the 4 names from chunks.json.
