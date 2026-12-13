# ws390 RUNBOOK (Dec 13 2026, Void): CCIS high block east eave deepened to ~1.4 m
Problem (ws389 PLAN 1): the east eave was ~1.0 m from the wall face (u 17.25) to the fascia outer face (u 18.27; soffit to u 18.10),
while the 2017 scan's east roof edge is further out.
Evidence:
- ws389 lid389b.out (2017 B17_J5D6, 3rd-outermost roof return per 4 m strip, v 24..56): u 18.56 / 18.72 / 18.66 / 18.66 / 18.96 /
  19.14 / 18.69 / 18.59, median ~18.67. The same method put the north edge at ~57.55 vs the model's fascia face 57.65, so it reads
  true to ~0.1 m.
- insp390a.out (main before): east eave = WS374 E roof slope tile (outer edge u 18.22..18.30, only 6 edge verts east of the wall),
  WS375 fascia (u 18.10..18.27) and sloped soffit (u 17.26..18.10, ws387), WS384 brackets (to u 18.10), WS381 NE hip cap
  (ridge end u 12.75 v 51.93 to the corner). East bay (WS359-WS362) is at v 18.0..20.4 and reaches u ~18.55; east eave runs
  v 23.0..57.65.
- Architect's Oct 2018 photos (refs/cch_mallory/181018_404, 432, 437, never committed): ~1 m+ eaves on other faces; no east eave view.
Change (f390a.py): fascia outer face u 18.27 -> 18.65 (eave ~1.40 m from the wall). Map for verts with u > 17.25, v 22.9..57.8:
u in [17.25, 18.10] stretched to [17.25, 18.48], u > 18.10 shifted +0.38; z unchanged (fascia stays level with the north eave; east
tile plane runs from the hip/ridge to the new edge, slightly flatter). Soffit stays linear in u, so the ws387 slope and the NE
diagonal crease carry over; bracket arms lengthen. WS381 hip cap shifted along its length (0 at the ridge end, +0.38 u at the
corner) so the hip line stays straight. UNVERIFIED: no photo of the east eave; depth from the scan only.
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws390.blend (= ws388d, cmp OK).
1. Build: CHAIN="ws390/f390a.py" OUTN=montclair_state_ws390a.blend IDS=none INF=<main> bash scripts/ws390/run390.sh (build390a.log).
   Trial renders (test, trial1.log): TAGM=ws390a_trial D=test ONLY=12 F=montclair_state_ws390a.blend bash scripts/ws390/wip390.sh.
   Promoted ws390a -> main.
2. WIPs: TAGM=ws390a_main ONLY=1234 bash scripts/ws390/wip390.sh (1 NE corner close-up from below, 2 SE end and east bay join
   close-up, 3 NE lawn eye, 4 high oblique over the NE corner). Before: F=montclair_state_pre_20261213ws390.blend TAGM=ws388d_before
   D=test ONLY=12.
3. Tile t_0_1: chunk plan unchanged (no new objects; web/build/main/chunks.json = scripts/ws387/chunks_ws387_used.json);
   KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws390a GATE=3000 bash tools/web-export/build_web.sh in the repo clone
   (.lock moved aside during the run). Commit only models/main/t_0_1.glb and labels/t_0_1.json.
Revert: copy montclair_state_pre_20261213ws390.blend back.
