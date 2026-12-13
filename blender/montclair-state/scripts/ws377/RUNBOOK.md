# ws377 RUNBOOK (Dec 12 2026, Void): CCIS high block roof well shaped from the 2017 LiDAR; step-cheek gap closed
Evidence (read-only): ../ws373/lid373a.out (2017 LiDAR, v 20..60), lid377a.out (2017, v 6..24), ray377a.out (main ws376a ray grid, render-visible only),
ray377b.out (trial ws377a), insp377a.out (objects near the cheek foot). Before close-up: renders/test/20261212-1233 (camera u 2, v 74, z 166 -> u 4, v 53, z 155.5).
1. Build: CHAIN="ws377/f377a.py" OUTN=montclair_state_ws377d.blend IDS=none bash scripts/ws377/run377.sh (from ws376a; ws377d = MAIN 12:46:12 PM ET).
   f377a: cut WS365 deck, old CCIS LiDAR roof, WS368 hip tile, WS368 deck north end and the WS374 deck fill in u 1.25..12.55, v 22.7..52;
   WS376 object -> floor only; new WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED (4 deck blocks, walls, step-gap tile strip, coping cap).
2. WIPs: TAGM=ws377d_main ONLY=1364 V4=36.09,258.27,166.0,29.63,238.19,155.5,40 CB4X=-20,80,165,310 bash scripts/ws377/wip377.sh (extra377.json = extra376 + WS377 name).
3. Tile t_0_1: chunks.json t_0_1 +1 WS377 name (468 -> 469; backup chunks.json.bak_ws377); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws377d GATE=3000
   bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (.lock moved to .lock.ws377aside, restored); export377d.log.
Revert: copy montclair_state_pre_20261212ws377.blend back and restore chunks.json.bak_ws377.
