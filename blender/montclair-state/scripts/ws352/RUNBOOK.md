# ws352 — CCIS east face bay next to the Schmitt-CCIS link (Joe's photo 09): ground-floor sills raised to the base top, tan block base carried along the S return and the bay face
Start: main ws351c (53f62f3f…9473). MemAvailable ~10.8 GB at start. Backup montclair_state_pre_20261210ws352.blend = ws351c (cmp checked).
1. Read-only probes (scripts/ws328/lowload328.py; insp352d/e switch modifiers on near the link): insp352a (= insp351c, frames per v),
   insp352b (CCIS vertex z levels per v bin on the bay, u 13.5-18.8), insp352c (rays at the S return and bay face, modifiers off),
   insp352d (rays with modifiers on: band outermost, ground 138.34-138.38 under the bay), insp352e (S return rays: old white plinth cap).
2. Builds (scripts/ws352/run352.sh = run350.sh printing F352A/F352B):
   CHAIN="ws352/f352a.py" OUTN=montclair_state_ws352a.blend IDS=none bash scripts/ws352/run352.sh
   CHAIN="ws352/f352b.py" INF=$PWD/montclair_state_ws352a.blend OUTN=montclair_state_ws352b.blend IDS=none bash scripts/ws352/run352.sh  (= MAIN)
   f352a: skin sills 139.19 -> 139.38 (8 verts), QF frame verts 139.05-139.30 +0.27 (72), QE glass units < 139.0 +0.70 (160) on the bay
   (u 16.8-17.6, v 9.6-23.6); new WS352_CCIS_E_bay_tan_block_base_PH09_UNVERIFIED (S return v 9.40-9.44 from u 14.71; bay face
   4 cm proud of the old plinth, v 9.40-23.6; top 139.30, bottom 137.90). f352b: old white plinth cap on the S return (4 verts, v 9.33) pulled to v 9.43, hidden in the band.
3. WIPs: F=montclair_state_ws352b.blend TAGM=ws352b bash scripts/ws352/wip352.sh (wip325 views 1-3 + SE close-up; extra352.json = extra351 + WS352 name).
4. Tile t_0_1: /workspace/nj-scenes/web/build/main/chunks.json t_0_1 objects + WS352 name (449 -> 450; backup /tmp/chunks_pre_ws352.json).
   From the clone: SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws352b GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
Revert: copy montclair_state_pre_20261210ws352.blend back to montclair_state.blend and drop the WS352 name from chunks.json.
