# ws306 — Kasser front wide stair + ADA ramp, Segal statue clusters (Joe's Dec 3 photos 01–03)

Start: main ws305b (sha256 0c60543b…). Result ws306c = MAIN (saved 9:02:04 AM ET Dec 3, sha256 330202a9…).
Backup montclair_state_pre_20261203ws306.blend = ws305b. Intermediates: ws306a (axis-aligned first try, not used), ws306b (stair + ramp).

## Evidence
- Joe's photos refs/joe/01_kasser_stairs_ramp_from_W_joe_20261203.jpg, 02_kasser_front_stairs_from_S_joe_20261203.jpg,
  03_statues_arcade_plaza_joe_20261203.jpg (never commit them).
- `las306.py` (= ws297 las297.py over x -214..-176, y -76..-50, run with /workspace/opt/geo/bin/python): upper plaza 130.2,
  a 130.3 -> 131.8 rise over y -61..-57.5 at x -184..-177 (a stair), a ~130.8 plateau at x -189..-185, y -60..-58.
- `probe306a/b/c/d.py` (appended objects only): Kasser is turned ~14.9 deg; in the facade frame P0 = (-187.0, -57.87),
  u = (0.9662, -0.2577), n = (-0.2577, -0.9662) the model had a 1 m-deep, 3.7 m-tall stucco block (d 2.7..3.8, s -3.2..7.1,
  top 132.11) with a guard rail on it in front of the terrace (floor 131.87 out to d 2.5) and no stair: a 1.6 m drop to the plaza.
  The narrow LiDAR-fitted flight (Kasser_step_concrete_cm, 128.85 -> 130.24, rising east) sits at s -2.9..0.2, d 3.7..9.1.
- `probe306e.py`: the five WS89 Segal walkers spread one by one along ~12 m of the ws88 arc (inner side).

## Steps
1. `f306b.py` on ws305b -> ws306b (`CHAIN=ws306/f306b.py OUTN=montclair_state_ws306b.blend IDS=x bash scripts/ws306/run306.sh`):
   over s 0.0..7.14 the block, its coping and the guard rail are cut (bisect + delete: 9 stucco + 56 rail faces). New collection
   WS306_Kasser_front_stair_ramp_JOE20261203: wide stair s 2.2..7.14, d 0 -> 3.33, 10 risers 0.163 m (130.24 -> 131.87), nosings;
   five maroon pipe handrails (two pairs splitting the run + an east end rail) with mid posts; ramp s 0.0..2.2 (1.7 m clear) from
   its mouth at d 9.3 (130.25) at 8.3 % to a landing at 130.82 (d 2.4..0), two parapet walls (top 131.95), a maroon handrail on
   each wall, a drain grate at the mouth.
   (`f306a.py` was the first, axis-aligned try -> ws306a; renders showed it 15 deg off the facade and buried in the block. Not used.)
2. `f306c.py` on ws306b -> ws306c: circle fit of the ws88 arc wall (C (-167.18, -80.18), r 16.71); two copies of walkers A and D
   (F, G) make seven; set into clusters of 3, 2, 2 at f 0.60/0.585/0.57, 0.515/0.505, 0.455/0.445 along the arc, 2.3–3.1 m inside
   the wall, headings mostly along the wall toward its south end and toward the arcade; seated on COLE_plaza_deck_bs by BVH ray.
3. Promote: ws306c -> main 9:07 AM ET.
4. Renders: `cams306.sh` (subrend305.py, terrain GN on; extra306.json = the new objects + walkers only; keep306.json = walkers
   keep their skin modifiers).
5. Tiles: the 18 new objects added to t_-2_-1 in web/build/main/chunks.json (backup /tmp only), then
   `SITE=<clone> SCENE=main SKIP_PLAN=1 ONLY="t_-2_-1" SOURCE_VERSION=ws306c GATE=3000 build_web.sh`.

UNVERIFIED: stair width (4.9 m; the photos read wider), rail spacing, wall heights, the ramp's second run (landing -> terrace)
is not modelled (the model's terrace is only ~1.5 m deep there; needs a plan view or a photo from the terrace), the landing opening
onto the stair; statue facings (walker mesh assumed to face +Y), spots +-1 m, the photo's camera side (inner side kept as ws88 placed them).
