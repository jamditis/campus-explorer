# ws379 RUNBOOK (Dec 12 2026, Void): CCIS north hip west part refit to the 2017 scan; step at u 3.0 from v 52.05 north; eave notch
Evidence (read-only): lid379a.out (2017 B17_J5D6 points, 95th pct per 0.5 m cell, u -5..6, v 46..59: west part north hip ~156.6 at v 52.5,
155.6 at v 54, 154.9 at v 55, 154.25 at v 56 = z 156.6 - 0.67 (v - 52.5); east part ~0.45/m; step at u ~3.25 in rows v 53..56),
insp379a.out (main ws378b objects + top-hit grid), insp379b/insp379c.out (trials), ray379a.out (dark seam on the old hip line = old scan roof
through the WS368 tile), ray379b.out (white notch = WS370 stair tower top wall 10 cm above the slab at v 55.95..56.2).
Check render renders/test/20261212-1631 (ws375 close-up camera on ws378b): the grey deck end block over the north hip is gone since ws377.
1. Build: CHAIN="ws379/f379a.py ws379/f379b.py ws379/f379c.py ws379/f379d.py" OUTN=montclair_state_ws379d.blend IDS=none bash scripts/ws379/run379.sh
   (from ws378b; ws379d = MAIN 4:54:19 PM ET). f379a lift WS368 hip + WS377 strip + WS378 slab onto the refit plane, cut WS374 hip/WS375 trim
   in u 1.10..3.0 v > 52.05, delete WS378 step face, new WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED (slab + cheek);
   f379b clamp old scan roof verts under the refit surface; f379c clamp WS368 verts, add hip face patch, hip ridge cap, west slope patch;
   f379d lower the WS370 wall top inside the roof.
2. WIPs: TAGM=ws379d_main ONLY=1364 V4=36.09,258.27,166.0,29.63,238.19,155.5,40 CB4X=-20,80,165,310 bash scripts/ws379/wip379.sh (extra379.json = extra378 + WS379 name).
   Before: F=montclair_state_pre_20261212ws379.blend TAGM=ws378b_before D=test ONLY=4 (same V4).
3. Tile t_0_1: web/build/main/chunks.json t_0_1 +1 WS379 name (470 -> 471; backup chunks.json.bak_ws379); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1
   SOURCE_VERSION=ws379d GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (branch void/ws379-ccis-north-hip-refit).
Revert: copy montclair_state_pre_20261212ws379.blend back and restore chunks.json.bak_ws379.
