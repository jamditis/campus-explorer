# ws297 — Kasser plaza stair meets a lower and an upper plaza (#313)

Start: release model-20261202 (main ws294a, stripped; sha256 8652adb4…), handed back on #38 by a4k-cehandback. Last fleet ws = 296.

## Evidence
- 2023 USGS LiDAR, classes 1+2 (`las297.py` prints a 1 m min-z grid; `grid297.py` saves a 0.5 m grid to data/ws297_grid.npz, not committed):
  lower plaza ~128.6–128.8 m west of x −191, a ~1.4 m rise over x −191…−188 (y −67…−61), upper plaza ~130.1–130.2 m east of it.
- The Kasser theater mesh already carries a LiDAR-fitted flight there (`Kasser_step_concrete_cm` / `_nosing_cm`, 10 risers 128.85→130.24 m, rails, cheek wall).
- `COLE_plaza_deck_bs` was a smooth ramp: 0.3–0.4 m high west of the stair and 0.4–0.7 m low east of it, so in the viewer the flight stood on a slope and seemed to go nowhere.

## Steps
1. `f297a.py`: deck vertices in x −198…−178, y −70.5…−61.2 move to the 3×3-median LiDAR. Under the flight (x −192…−188.3) they go to 128.75 m, and east of it they are capped at 130.25 m. Feathered over 2 m at the south and east edges. DTM vertices under the lowered west plaza are clamped 8 cm under the deck. Writes ws297a.
2. `f297b.py`: BVH ray-down clamp of every DTM vertex in the box to 8 cm under the deck (grass showed through at the stair foot in ws297a). Writes ws297b.
3. `f297c.py`: 8 z-only Laplacian passes on the deck in x −191…−181, y −71.5…−66.8 (crease south of the cheek wall), then step 2 again. Writes ws297c = main.
4. `cams297.sh`: four WIPs (subrend234, terrain GN on, crop259).

UNVERIFIED: the slope south of the cheek wall (LiDAR shows a ramp-like rise there; its form is not confirmed by a photo); the deck tile pattern is unchanged.
