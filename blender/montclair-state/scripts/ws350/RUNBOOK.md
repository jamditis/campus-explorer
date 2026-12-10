# ws350 — UNIFY #38 Chapin S lot: open lip under the island fan-fill S edge (dark line from the SE), island N-half lawn tone (ridge overlay tried, dropped)
Start: main ws349c (d74a6f01…a179). MemAvailable 13.2 GB.
1. Backup montclair_state_pre_20261210ws350.blend = ws349c. Read-only:
   p350.sh + subprobe350.py/rayprobe350.py (subset-render setup, camera rays through pixels instead of a render);
   probe350b-g via scripts/ws344/iwrap.py (drive coverage, per-object hits along camera rays, top-surface map, surfaces along the
   slipping ray, SW corner height map, WS113 material at the dark patch). Finding: WS113 fan fill S edge y -249.0 sits 1-20 cm over
   WS110, which dips under it (x -238.6..-230.2); rays from the SE slip under the lip and hit WS110 under the drive.
2. Builds (scripts/ws350/run350.sh = run349 with F350 tags; f350a/b reuse scripts/ws349/common349.py):
   CHAIN="ws350/f350a.py" OUTN=montclair_state_ws350a.blend IDS=none bash scripts/ws350/run350.sh
   CHAIN="ws350/f350b.py" INF=$PWD/montclair_state_ws350a.blend OUTN=montclair_state_ws350b.blend IDS=none bash scripts/ws350/run350.sh  (NOT KEPT)
   CHAIN="ws350/f350c.py" INF=$PWD/montclair_state_ws350a.blend OUTN=montclair_state_ws350c.blend IDS=none bash scripts/ws350/run350.sh  (= MAIN, from ws350a)
   f350b (raise-only lawn overlay over the dip S of the SW corner) softened the close-up but left a dark fleck in the eye view
   from the SW (renders/wip 20261210-0656/0700 vs test 0702); dropped. ws350b on disk is that try.
   DRY=1 with f350a via iwrap prints the lip per x without building.
3. Subset renders need scripts/ws350/extra350.json (4 WS349 + 1 WS350 name). Survey: s349.sh with EP=extra350.json; WIPs: wip350.sh.
4. Tile t_-2_-2: web/build/main/chunks.json t_-2_-2 gets the WS350 lip-ramp name (302 -> 303); rm the scene lock while build_web runs
   (SKIP_PLAN=1 ONLY=t_-2_-2 SCENE=main from the clone); ground_check lot box -250,-270 to -180,-225 and tile box -320,-320 to -160,-160 before/after.
Revert: copy montclair_state_pre_20261210ws350.blend back to montclair_state.blend and drop the WS350 name from chunks.json.
