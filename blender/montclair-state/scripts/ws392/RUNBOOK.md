# ws392 runbook (Dec 13 ~10:35 PM-midnight ET)
1. Problem (ws391 STATE NEXT 2): tiny dark speck at the wall top of the CCIS east bay / high block join (ws391a close-up 20261213-2053, px ~220,135).
   Evidence: insp392a.out (rays through the speck: no hit at all at px 220,128-140 = see-through) and insp392b.out (rays along -U through the wall plane u 17.24):
   open at v 20.30..20.40, z ~154.4..154.9 (and above 155.0). WS359 raised bay wall ends at v 20.30 (top z up to 155.76), WS374 high block east wall starts at v 20.45
   (top z 154.9); the stucco skin covers the gap only below z ~154.25. So a ~0.15 x 0.5 m notch where the sky/far objects show through.
2. Change (f392a.py): a closed 6-face stucco box added to the WS374_CCIS_high_block_E_N_walls_LIDAR object (slot 0 WS374_CCIS_high_block_E_wall_stucco): u 17.00..17.235,
   v 20.27..20.48, z 154.20..154.895 (front 5 mm behind neighbours' faces, top 5 mm under the wall top). No new object, so the web chunk plan is unchanged.
   UNVERIFIED: no photo of this joint; only closes the gap between two modelled walls. Not touched: the west part of WS383 / west eave soffits (needs a planned eave line).
3. Build: CHAIN="ws392/f392a.py" OUTN=montclair_state_ws392a.blend IDS=none INF=<main> bash scripts/ws392/run392.sh (build392a.log); promoted to main.
   Before (test, before.log) and trial (test, trial1.log): F=<blend> TAGM=... D=test ONLY=2 bash scripts/ws392/wip392.sh. WIPs: TAGM=ws392a_main ONLY=1234 (wipfinal.log; view 3 killed by the watchdog, rerun ONLY=34 wipfinal2.log; duplicate oblique from the rerun deleted).
4. Tile t_0_1: chunks.json unchanged (= scripts/ws387/chunks_ws387_used.json); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws392a GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (.lock moved aside during the run).
Revert: copy montclair_state_pre_20261213ws392.blend back.
