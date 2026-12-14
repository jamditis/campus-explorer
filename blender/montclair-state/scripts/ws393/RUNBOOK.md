# ws393 runbook (Dec 14 ~12:28-2:05 AM ET)
1. Problem (STATE NEXT 3, "red downpipes from the eaves like photo 437"): the CCIS high block east face (u ~17.24, v 20.45..56.55, a 36 m eave)
   had no downpipe. insp393a/b (.out): the existing QG_CCIS_red_downpipes object has five pipes (u -0.4 v 0.4 and 9.2, u 17.3 v 10.1 on the
   east bay, u -3.8 v 34.6 and 55.9), none on the high block east face. insp393c: eave/soffit profile above each existing pipe top.
   Evidence: the architect's Oct 2018 photo 181018_437 (refs/cch_mallory, never commit): high block eaves drained by dark red round downpipes
   that leave the soffit just inside the fascia, run back to the wall in a straight diagonal gooseneck, then drop down the wall with straps.
2. Change (f393a.py): two pipes added into the existing QG object (no new object, web chunk plan unchanged), one near each end of the east face,
   searched along v until clear of windows/brackets and under the eave soffit: v 55.85 (NE end) and v 23.10 (SE end; v 21.6..22.95 has no
   eave soffit above, the SE hip). 11 cm octagonal pipe 10 cm off the wall from z 138.90 to a knee at 152.91, a gooseneck to u ~18.45 z 154.25
   (4 cm into the sloped WS375 soffit, 15 cm inside the last soffit hit), a shoe kicking out 16 cm at the foot, strap boxes at 142.60/146.53/150.47.
   UNVERIFIED: positions and foot height (ground fallback 138.75 + 0.15); no photo of this face.
3. Build: CHAIN="ws393/f393a.py" OUTN=montclair_state_ws393a.blend IDS=none bash scripts/ws393/run393.sh (build393a.log); promoted to main.
   Before (test, before.log, ws392a) and trial (test, trial1.log): F=<blend> TAGM=... D=test ONLY=1|12 bash scripts/ws393/wip393.sh. WIPs: TAGM=ws393a_main ONLY=1234 (wipfinal.log).
4. Tile t_0_1: chunks.json unchanged (= scripts/ws387/chunks_ws387_used.json); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws393a GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339 (.lock moved aside during the run).
Revert: copy montclair_state_pre_20261214ws393.blend back.
