# ws395 runbook (Dec 14 ~4:32-6:05 AM ET)
1. Problem (STATE NEXT 1, ws394 finding): a faceted salmon patch of the raw CCIS LiDAR roof mesh outside the high block west wall at the
   W9 corner (u -0.87..0, v 6.9..9.6, z 154.0..154.7), next to the brick block south-end coping (ws394 close-up renders/wip/20261214-0245).
   Before tests renders/test/20261214-0435 (from SSW above), 0437 (profile from the W: the patch is a sloped flap over free air with a
   brown underside/skirt), 0438 (from below, S).
2. Evidence: insp395a.out (down rays: nothing under the flap; it overhangs the wall face u 0.03 by up to 0.87 m), insp395b.out (faces of
   coping, walls, QF skin, roof near the corner), insp395c.out (a 12 x 26 cm QF stucco bar u -0.37..-0.24, v 6.34..9.41, z 154.03..154.29
   floats 0.27 m off the wall under the flap; coping f68 verts), lid395a.out (2017 B17_J5D6 scan: no roof returns south of v ~8.0 at
   u -5..3; only the link roof 145.8 and ground 138.5; roof returns start at v ~8.25). Not the "west-slope shelf" (u -4..-1.5, v 23..30).
3. Change (f395a.py): (a) LiDAR roof faces 1425, 1426, 1520, 1521 (Eave_tile_top_soffit_under) and skirts 1614-1616, 1706-1708
   (Eave_fascia_dark_wood) deleted (+16 loose verts); (b) QF bar faces 2042-2047 deleted (+8 loose verts); (c) coping f68 (east side of the
   brick block S-end coping, u -0.626 v 8.139 to u -0.215 v 9.268) replaced by a closed extension to u 0.06 (3 cm inside the wall face),
   same object/material, top 154.352 / bottom 154.262. No new objects, chunk plan unchanged. UNVERIFIED: no photo of this corner.
4. Build: CHAIN="ws395/f395a.py" OUTN=montclair_state_ws395a.blend IDS=none bash scripts/ws395/run395.sh (build395a.log).
   Backup montclair_state_pre_20261214ws395.blend = ws394a (cmp OK); promoted 4:48:47 AM ET.
   Tests: F=<blend> TAGM=... D=test ONLY=234 bash scripts/ws395/wip395.sh (before.log on ws394a, trial1.log on ws395a: 0442/0444/0446).
   WIPs: TAGM=ws395a_main ONLY=1578 (wipfinal.log; view 6 first try sat in a tree canopy, moved to renders/test) then ONLY=6 with the WSW
   lawn camera (wipfinal2.log).
   Inspections: CHAIN=ws395/inspX.py OUT=/tmp/none.blend [INF=...] WD_MIN=1500 bash scripts/ws33/wd.sh blender -b --factory-startup
   --python-exit-code 1 --python scripts/ws208/merge208.py (scripts end with os._exit(0), nothing saved). lid395a.py with /workspace/opt/geo/bin/python.
5. Tile t_0_1: chunks.json unchanged (= scripts/ws387/chunks_ws387_used.json); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws395a
   GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (.lock moved aside during the run); paint.json and paint_*.webp
   restored with git checkout.
Revert: copy montclair_state_pre_20261214ws395.blend (= ws394a) back.
