# ws394 runbook (Dec 14 ~2:30-3:30 AM ET)
1. Problem (STATE NEXT 3, "check the old QG pipe tops at u -0.4 v 9.2 and u -3.8 v 55.9"): insp394a (.out) found every old CCIS pipe top
   at z 154.422. At W9 (u -0.40 v 9.21) that is 7 cm above the brick block coping top (154.35; coping underside 154.26), so a red stub
   poked up through the coping (before close-up renders/test/20261214-0234). At NW55 (u -3.77 v 55.88) it was 1 cm above the WS383
   north-eave tile overhang (154.41). W34 sits under the window frames (154.45+) and is fine. insp394b: pixel rays on the before views.
2. Change (f394a.py): the top ring of the W9 and NW55 pipes (12 verts each) moved from 154.422 to 154.27, so each pipe ends just inside
   the coping / under the eave. No new object, chunk plan unchanged.
3. Build: CHAIN="ws394/f394a.py" OUTN=montclair_state_ws394a.blend IDS=none bash scripts/ws394/run394.sh (build394a.log); promoted 2:45:45 AM ET.
   Before (D=test ONLY=12 on ws393b) and trial (D=test ONLY=12 on ws394a): F=<blend> TAGM=... bash scripts/ws394/wip394.sh.
   WIPs: TAGM=ws394a_main ONLY=1345 (wipfinal.log).
4. Tile t_0_1: chunks.json unchanged (= scripts/ws387/chunks_ws387_used.json); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws394a GATE=3000
   bash tools/web-export/build_web.sh (.lock moved aside during the run); paint files restored with git checkout.
New finding (not changed): insp394c, a faceted salmon patch of the raw LiDAR roof mesh (faces 1425, 1426, 1520, 1521 plus skirts) sits
outside the wall line at u -0.87..0, v 6.9..9.6, z 154.0-154.7, next to the W9 coping (visible in the W9 close-up).
Revert: copy montclair_state_pre_20261214ws394.blend (= ws393b) back.
