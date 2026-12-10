# ws353 — review of the interrupted ws352 promote (CCIS E bay tan base), record, render, export
Start: main = ws352b (e901707d…670b, promoted 11:00:15 AM ET Dec 10 by the interrupted ws352 session; backup montclair_state_pre_20261210ws352.blend = ws351c, 53f62f3f…9473).
1. Review: ws352b renders (renders/wip 1100/1102/1104/1113) and the four ws353 renders of main, against Joe's photo 09: the bay's ground-floor openings now start at the top of the tan base (sill 139.38, band top 139.30), the base runs along the S return and the bay face (v 9.40-23.6), joints and tone match the ws351 band. Sound; kept. No Blender edits this session, so main stays ws352b (same sha256).
2. WIPs: bash scripts/ws353/wip353.sh (ws352 views on main; extra352.json).
3. Tile t_0_1: chunks.json already holds the WS352 name (450 objects). From the clone, with the scene lock moved aside (build_web.sh waits on /workspace/nj-scenes/.lock):
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws352b GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
   Result: only models/main/t_0_1.glb (6,560,468 -> 6,560,756 bytes) and labels/t_0_1.json changed.
Revert: copy montclair_state_pre_20261210ws352.blend back to montclair_state.blend and drop the WS352 name from chunks.json.
