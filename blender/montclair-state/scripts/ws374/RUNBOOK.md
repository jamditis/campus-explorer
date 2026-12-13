# ws374 RUNBOOK (Dec 12 2026, Void): CCIS high block east rebuild steps 2+3 (first cut): straight east wall, north wall, east slope + north hip, windows
Evidence (read-only): ws373 lid373b.out (2017 LiDAR rows, bay frame), insp374a.out (CCIS objects + extents), insp374b.out (faces east of u 9:
the base walls already stand at u 17.0 but stop at 141.1; the QE cover wall is the diagonal u 16.6/v 22.8 -> u 2.7/v 56).
1. Build: CHAIN="ws374/f374a.py ws374/f374b.py ws374/f374c.py" OUTN=montclair_state_ws374c.blend IDS=none INF=$PWD/montclair_state_pre_20261212ws374.blend bash scripts/ws374/run374.sh
   (from ws373b; ws374c = MAIN). f374a: walls + roof (own material copies with own_mesh). f374b: east wall windows copied from the diagonal
   cover wall windows (turned 23 deg). f374c: north wall windows copied from the east wall windows v 40..51.5 (turned 90 deg).
   ws374b (a+b, no north windows) was main 6:46-6:58 AM ET; replaced because the north wall read as a blank slab from the N lawn.
2. WIPs: TAGM=ws374c ONLY=1364 V4=60.49,239.08,163.0,36.58,226.5,155.0,35 CB4X=-20,80,165,310 bash scripts/ws374/wip374.sh
   (extra374.json = extra371 + the 4 new objects; without it subrend leaves new objects out). Before: TAGM=ws373b_before D=test ONLY=14.
3. Tile t_0_1: chunks.json t_0_1 + 4 WS374 names (465 -> 469; backup chunks.json.bak_ws374); KEEP_RAW=1 build_web.sh SKIP_PLAN=1 ONLY=t_0_1
   SOURCE_VERSION=ws374c GATE=3000 (.lock moved aside, restored); export374c.log.
Revert: copy montclair_state_pre_20261212ws374.blend back and restore chunks.json.bak_ws374.
