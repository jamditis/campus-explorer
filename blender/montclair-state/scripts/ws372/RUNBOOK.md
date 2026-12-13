# ws372 RUNBOOK (Dec 12 2026, Void): CCIS south section west eave end, drapes removed (the W-lawn "coping notch" at the brick block's south end)
Evidence (read-only): insp372a.out (faces u -3..1, v 6.5..10.5, z > 152.8); before close-up renders/test 20261212-0239 (ws371a, new camera
wip372.sh view 4, u -12 v -2 z 158 looking at u -1 v 9); probe372a.out: the salmon wedge under the junction is the roof mesh's eave-end soffit
(evaluated faces 25362/25363, Eave_tile_top_soffit_under, base faces 2366/2481) and the dark strip its end fascia (base 2596/2711): LiDAR drapes
from the eave (z 154.3..154.67) down to z ~147 at u -0.87..0.03, v 6.9..8.3.
1. Build: CHAIN="ws372/f372a.py" OUTN=montclair_state_ws372a.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws372/run372.sh
   (from ws371a; ws372a = MAIN). f372a: low verts (z < 153.9) of the 4 drape faces raised to the fascia bottom 153.98; 2 verts only used by
   eave faces moved, the 1 vertex shared with the stucco walls (v70) split off the 2 soffit faces (bmesh face_vert_separate) and the copies raised.
2. WIPs: TAGM=ws372a ONLY=1564 bash scripts/ws372/wip372.sh. Before: TAGM=ws371a D=test ONLY=4 (renders/test 20261212-0239).
   Probe runner: scripts/ws372/runprobe372.sh (CAM, CULL, PIX, OUT).
3. Tile t_0_1: no new objects, chunks.json unchanged; build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws372a GATE=3000 (.lock moved aside, restored).
Open: the coping line still dips where the brick block's coping (top 154.85) meets the south section's lower eave (154.30) and the old
'el coping strips' (154.35); a brown fascia stub at v 9.0 runs to u -1.84 under the coping corner. Real junction detail UNVERIFIED (no photo).
Revert: copy montclair_state_pre_20261212ws372.blend back to montclair_state.blend.
