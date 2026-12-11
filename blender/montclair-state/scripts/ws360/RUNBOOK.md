# ws360 — CCIS E face first bay: hipped cross-roof over the tall red group (photo 09)
Start: main ws359a (2cee1a65…fb03). Backup montclair_state_pre_20261211ws360.blend = ws359a (cmp checked). PR #413 (ws359) merged 2:29 AM ET first.
Evidence: photo 09 shows tiles with a snow-guard rail rising behind the upper fascia and the roof's dark-red side triangle over the left eave; ws359 left a flat slab.
1. Build: CHAIN="ws360/f360a.py" OUTN=montclair_state_ws360a.blend IDS=none bash scripts/ws360/run360.sh   (ws360a = MAIN)
   f360a: new WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED, a closed hip roof over v 16.155-20.295: eaves 155.60 (upper fascia top), pitch 0.5 (= main LiDAR roof),
   front hip from u 18.545, ridge 156.63 back to u 12.6; bottom 155.21; front face 5 mm behind the ws359 fascia, sides 5 mm inside its ends (no coplanar faces). 0 non-manifold edges.
2. WIPs: TAGM=ws360a bash scripts/ws360/wip360.sh (extra360.json = extra359 + WS360).
3. Tile t_0_1: chunks.json t_0_1 + WS360 (454 -> 455), build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws360a GATE=3000.
UNVERIFIED: pitch, hip front, ridge length. Not done: snow-guard rail.
Revert: copy montclair_state_pre_20261211ws360.blend back to montclair_state.blend.
