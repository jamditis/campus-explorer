# ws396 runbook (Dec 14 ~6:31-8:05 AM ET)
1. Problem (STATE NEXT 1, ws395 finding): at the south end of the CCIS high block the raw LiDAR roof mesh draped from z ~154 down to the link
   roof (146.2) between v 8.5 and 6.5 (insp395d), with a zigzag-topped "cover wall" standing at v 5.7-6.0 in front of it. From the SSW above
   (renders/test/20261214-0632) the wall top was ragged with white sheets and black gaps behind it.
2. Evidence: lid395a.out / lid396a.out (2017 scan B17_J5D6, CCIS frame): roof-edge returns (z 153.1-153.3) start at v 8.0-8.3; link-roof returns
   (145.8, incl. second returns) run to v ~8.1-8.5 at u 0-10; nothing between 146 and 153 at v 6-8. So the south face stands at about v 8.3
   (+-0.3), eave front ~8.05. The old cover wall (v 5.9) came from the 2020 ortho, which leans. insp396a-e.out: wall/roof/link geometry.
   The walls object had wedge faces (west f50/f104, east f49) running to v 6.9 with sloped tops (the drape).
3. Change (f396a.py, one chain): (a) roof (LiDAR) drape faces (mats 1,2,3, 63 faces) deleted; (b) roof faces south of v 9.0 rebuilt as a ruled tile
   apron from a flat north row (v 9.0, z 154.30) through a mid row to a straight eave line (v 8.05, z 153.15) + fascia (152.95-153.15) + soffit
   (v 8.05-8.30); (c) QE south cover wall rebuilt in place at v 8.30 (z 146.1-152.95, 14 panels); (d) its window object moved +2.3 m north
   (same offsets from the wall plane); (e) walls object wedge faces replaced by flat link side walls to z 146.17; (f) link roof membrane
   (WS324) and its side fascia (WS322) extended from v 6.92 to 8.30 so the link roof meets the new wall; WS323 corner box south end moved;
   (g) 80 coping faces (el coping strips / ek coping caps, u 0.8-10.9, v 7.9-9.2) that followed the old zigzag edge removed.
   UNVERIFIED: the wall line (+-0.3 m), eave height and overhang, no photo of the south face.
4. Build: CHAIN="ws396/f396a.py" OUTN=montclair_state_ws396a.blend IDS=none bash scripts/ws396/run396.sh. Backup montclair_state_pre_20261214ws396.blend = ws395a.
   Tests/WIPs: F=<blend> TAGM=... D=test|wip ONLY=<digits> bash scripts/ws396/wip396.sh. Inspections: CHAIN=ws396/inspX.py OUT=/tmp/none.blend
   WD_MIN=1500 bash scripts/ws33/wd.sh blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py (scripts end with os._exit(0)).
   lid396a.py with /workspace/opt/geo/bin/python.
5. Tile t_0_1 export as in ws395 (chunks.json = scripts/ws387/chunks_ws387_used.json, SOURCE_VERSION=ws396a).
Revert: copy montclair_state_pre_20261214ws396.blend (= ws395a) back.
