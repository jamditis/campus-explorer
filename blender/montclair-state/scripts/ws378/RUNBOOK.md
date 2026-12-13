# ws378 RUNBOOK (Dec 12 2026, Void): CCIS north hip step moved to u 3.0 north of v 54.5; dark slot by the old cheek closed
Evidence (read-only): insp378a.out (objects + ray grid near the step, main ws377d; WS374 north wall top 154.90 starts at u 3.00, older QF/WS370 wall top 154.32 west of it),
ray378a.out (camera rays through the slot pixels of close-up 1437: old scan roof `Center for Computing...roof (LiDAR)` seen at u ~0.28, v 55..55.9 between the ragged ws368 hip edge and the WS377 strip at u 0.40).
Scan step position from ws377 (lid377a/lid373a): roof west of u ~3.25 is 0.5-1.2 m lower from v ~54.5 north.
1. Build: CHAIN="ws378/f378b.py" OUTN=montclair_state_ws378b.blend IDS=none bash scripts/ws378/run378.sh (from ws377d; ws378b = MAIN 2:44:12 PM ET).
   f378b: bisect + delete WS374 hip and WS375 trim/cheek faces in u 1.10..3.0, v > 54.5; new WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED:
   tile slab on the ws368 hip plane - 4 cm (u -0.30..3.05, v 54.0..56.4), stucco step face at v 54.5 (u 1.15..3.0), cheek u 3.0..3.1 (v 54.45..57.2, top on the WS374 hip plane - 1 cm), coping cap u 1.10..3.0, v 56.2..56.75, top 154.36.
   (f378a = same without the westward slab extension; trial only, test 1437 showed the dark slot still there.)
2. WIPs: TAGM=ws378b_main ONLY=1364 V4=36.09,258.27,166.0,29.63,238.19,155.5,40 CB4X=-20,80,165,310 bash scripts/ws378/wip378.sh (extra378.json = extra377 + WS378 name).
   Before: same with TAGM=ws377d_before D=test ONLY=4 (renders/test/20261212-1436).
3. Tile t_0_1: web/build/main/chunks.json t_0_1 +1 WS378 name (469 -> 470; backup chunks.json.bak_ws378); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws378b GATE=3000
   bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (/workspace/nj-scenes/.lock moved to .lock.ws378aside during it, restored); export378b.log.
Revert: copy montclair_state_pre_20261212ws378.blend back and restore chunks.json.bak_ws378.
