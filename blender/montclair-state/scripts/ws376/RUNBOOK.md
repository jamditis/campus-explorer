# ws376 RUNBOOK (Dec 12 2026, Void): CCIS high block north hip step + open hole west of the WS374 deck fill
Evidence (read-only): ray376b.out (per-object BVH ray grid; the only roof over u ~2.5..6.7, v ~32..56 is the QE_ref hip ring, hide_render True),
insp376b/e.out (the ws368 hip has no verts east of u 1.25 north of v 47), ws373 lid373a.out (2017 LiDAR: sunken strip ~154.1 at u ~1..9.5,
v 23..51.5; 23 deg hip plane north of v ~52 west to u ~3). Before close-up: renders/test/20261212-1042 (camera u 2, v 74, z 166 -> u 4, v 53, z 155.5).
1. Build: CHAIN="ws376/f376a.py" OUTN=montclair_state_ws376a.blend IDS=none INF=$PWD/montclair_state_pre_20261212ws376.blend bash scripts/ws376/run376.sh
   (from ws375d; ws376a = MAIN 10:58:15 AM ET). f376a: WS374 hip west edge u 6.70 -> 1.25 (4 verts); WS375 trim: old cheek removed, north
   soffit/fascia start u 6.70 -> 1.25, new cheek u 1.15..1.245 (154.1 -> max(ws368, WS374)); new WS376_CCIS_high_block_sunken_strip_floor_walls_LIDAR_UNVERIFIED
   (floor 154.00-154.10 u 1.25..12.6 v 22.7..56.3; stucco walls 154.1 -> deck underside at u 6.6..6.7, v 30.9..31, u 12.45..12.55, v 51.92..52.02).
2. WIPs: TAGM=ws376a_main ONLY=1364 V4=36.09,258.27,166.0,29.63,238.19,155.5,40 CB4X=-20,80,165,310 bash scripts/ws376/wip376.sh (extra376.json = extra375 + WS376 name).
   View 4 file name still says "E_edge_from_NE" but the camera is the north hip close-up from the N (high).
3. Tile t_0_1: chunks.json t_0_1 +1 WS376 name (467 -> 468; backup chunks.json.bak_ws376); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws376a GATE=3000
   bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (.lock moved to .lock.ws376aside, restored); export376a.log.
Revert: copy montclair_state_pre_20261212ws376.blend back and restore chunks.json.bak_ws376.
