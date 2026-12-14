# ws391 RUNBOOK (Dec 13 2026, Void): release model-20261213; dark sliver at the CCIS east bay / high block east wall join removed
0. Release: byte copy of main ws390a (52c78c53...f5510) -> exports/model-20261213/montclair_state_20261213.blend; ver391.py (= ver381.py):
   F=<copy> WD_MIN=1500 bash scripts/ws33/wd.sh blender -b --factory-startup --python scripts/ws391/ver391.py -> ver391.out (10,627 objects,
   5,993 meshes, 184/184 images packed, libs [], strip hits []). gh release create model-20261213 --target 53a04ef (full sha) with
   exports/model-20261213/NOTES.md + SHA256SUMS.txt; uploaded digest verified; staging copy deleted.
1. Problem (ws390 STATE NEXT): thin dark sliver under the high block's east eave end at the join with the east bay wall (visible in the
   ws390 close-up 20261213-1720 and the ws388d before).
   Evidence: insp391a.out/insp391b.out list the faces there; insp391c.out ray-casts from the ws390 close-up camera: the first hit at
   u 17.36-17.57, z 153.96-154.79 is a BACKFACE of the "Center for Computing and Information Science roof (LiDAR)" object
   (Eave_tile_top_soffit_under tris (16.95,21.71,146.17)-(16.95,20.21,155.02)-(17.68,20.21,155.29) A 3.3 m2 and
   (16.95,21.71,146.17)-(17.68,20.21,155.29)-(17.47,21.71,145.95) A 2.5 m2 + Eave_fascia_dark_wood slivers), a nearly vertical 9 m sheet that
   pokes up to 0.44 m east of the wall face (u 17.24) at the top and renders dark. The real eave there is WS374/WS375.
   Change (f391a.py): delete those 4 faces (2 soffit tris, 2 fascia slivers). Nothing else touched. UNVERIFIED: stray LiDAR-derived eave end.
2. Build: CHAIN="ws391/f391a.py" OUTN=montclair_state_ws391a.blend IDS=none INF=<main> bash scripts/ws391/run391.sh (build391a.log); promoted ws391a -> main.
   Trial (test, trial1.log) and before (before.log): TAGM=... D=test ONLY=2 bash scripts/ws391/wip391.sh. WIPs: TAGM=ws391a_main ONLY=1234 (wipfinal.log, wipfinal2.log; one
   watchdog kill on view 3, rerun).
3. Tile t_0_1: chunks.json unchanged (= scripts/ws387/chunks_ws387_used.json); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws391a GATE=3000 bash tools/web-export/build_web.sh
   (export391a.log). Commit only models/main/t_0_1.glb and labels/t_0_1.json; paint files restored with git checkout.
Revert: copy montclair_state_pre_20261213ws391.blend back.
