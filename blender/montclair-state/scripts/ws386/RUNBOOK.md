# ws386 RUNBOOK (Dec 13 2026, Void): CCIS high block north eave made deeper (~1.1 m), north brackets lengthened
Evidence: architect's Oct 2018 exterior photos (refs/cch_mallory/, never committed): CCIS eaves are deep (~1 m or more) with dark red
fascia, soffit and brackets. insp386a.out / insp386b.out: the north eave's fascia outer face was at v 57.20 (wall at v ~56.55), so
~0.65 m to the fascia and ~0.45 m of soffit; the west eave is ~1.1 m deep. No photo of the north eave itself.
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws386.blend (= ws385b, cmp OK).
1. Build: CHAIN="ws386/f386a.py" OUTN=montclair_state_ws386a.blend IDS=none INF=$PWD/montclair_state_ws385b.blend bash scripts/ws386/run386.sh
   f386a: eave vertices outside v 56.95 (WS374 tile edge, WS375 fascia/soffit, WS378 step cheek end, WS383 west part, 4 QF NW corner
   end-piece vertices) move out 0.45 m in v at the same height (fascia outer face now v 57.65); WS384 north brackets stretch in v about
   v 56.6 (fronts at the new soffit edge, v 57.48); WS381 NE hip cap shears in v about v 52.0 onto the moved hip; WS383 west end widened
   to u -4.82; WS385 west fascia north end carried to v 57.48.
   ray386a.out: up-rays under the new eave hit soffit everywhere from u -4.5 to 18.2 (one small existing gap at u -4.70, v 56.70).
2. WIPs: TAGM=ws386a_main ONLY=1456 bash scripts/ws386/wip386.sh (1 = high oblique from the NW, 4 = NE corner close-up from the NE,
   ws384 camera; 5 = W lawn eye, 6 = N lawn eye; extra386.json = extra385). Before: F=montclair_state_ws385b.blend TAGM=ws385b_before D=test ONLY=4.
3. Tile t_0_1: web/build/main/chunks.json unchanged (= scripts/ws385/chunks_ws385_used.json, no new objects);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws386a GATE=3000 bash tools/web-export/build_web.sh in /workspace/repos/ce-ws339
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json (git checkout the paint files).
Revert: copy montclair_state_pre_20261213ws386.blend back.
