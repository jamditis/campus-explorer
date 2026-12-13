# ws389 RUNBOOK (Dec 13 2026, Void): CCIS high block north wall line checked against the 2017 scan; no model change
Question (PLAN worst-first 1): ws374 noted the north wall at v 56.5 while the 2017 scan put the north eave at ~58.5, so the real north
face might be 1-2 m further north. That note was written when the north eave was only ~0.45 m deep.
Evidence (read-only):
- lid389a.py -> lid389a.out (2017 B17_J5D6 tile, bay frame, 0.5 m rows, 1 m columns, u -6..19, v 50..62): roof returns run to the
  v 57.5-58.0 rows, ground (~138.5) from v 58.5; the roof plane east of the step matches the model within ~0.15 m
  (155.1 / 154.9 / 154.7 / 154.5 at v 56 / 56.5 / 57 / 57.5 vs model 155.25 / 155.05 / 154.86 / 154.66).
- lid389b.py -> lid389b.out (outermost roof returns per strip, 3rd-outermost used as a robust edge): north edge v 57.1-57.9
  (median ~57.55) for u -4..16; model fascia outer face v 57.65 (insp389a.out). East edge u ~18.6-19.0; model fascia u ~18.10.
  West edge u ~-5.0..-5.2; model fascia ~-4.8. Ground returns under the north eave start at v ~58.25.
- insp389a.py -> insp389a.out (main, rays south at 7 heights and down at v 55.5..60): north wall face v 56.55-56.58 for all u
  (WS374 walls, QF stucco skin, WS370 tower top); fascia v 57.65 east of the step, WS383 eave to ~57.65 west of it.
- Architect's Oct 2018 photos (refs/cch_mallory/, never committed): no view of the north face; 181018_404/432/437 show deep eaves
  (~1 m+) on the other faces.
Decision: no change to the wall line. Since ws386 the north eave is ~1.1 m deep and its edge sits on the scan's roof edge
(within ~0.1-0.3 m), so the old ~2 m gap was eave depth, not wall position. Moving the wall north would leave a ~0.5 m eave, which
the photos of the other faces do not support. UNVERIFIED: no photo of the north face.
Side finding for PLAN (3): the scan's east roof edge is ~0.5 m outside the model's east fascia (u ~18.6 vs 18.10), so the east eave
may be ~1.4 m deep (model 0.85); the west edge is ~0.25 m outside. West of the step the scan's eave is ~153.0-153.3 at v 57.5 vs
the model's 154.28 (known: the WS383 kick clears the window heads; the scan may predate the finished roof).
0. Backup: cp montclair_state.blend montclair_state_pre_20261213ws389.blend (= ws388d, cmp OK). Main unchanged (ws388d).
1. WIPs: TAGM=ws388d_main ONLY=4 then ONLY=156 bash scripts/ws389/wip389.sh (1 = high oblique from the NW, 4 = new close-up of
   the north wall and eave from the north lawn, 5 = W lawn eye, 6 = N lawn eye).
   Before: F=montclair_state_pre_20261213ws389.blend TAGM=ws388d_before D=test ONLY=4.
2. No tile export (no model change).
Runs: lid389*.py with /workspace/opt/geo/bin/python (laspy); insp389a.py with blender -b main --python under scripts/ws33/wd.sh
(WD_MIN=1500).
