# ws429: white and cream stucco that read charcoal in shade; Kasser stair band clear of the paving

Date: 2026-12-19 (ET). Applied by sbx-cebase; authors named per script.

## Why
The coordinator saw Partridge Hall's east wall go charcoal in shade (ws427 pictures). The mesh is not the cause: its
faces render from both sides (`doubleSided`). The cause is its colour, exported at (0.53, 0.44, 0.41), a luminance of
0.46, where the campus's white stucco exports at 0.79. A sweep of every main tile's plaster materials, darkest first,
found two more white or cream stucco materials below 0.5; everything else named white or cream is 0.6 or brighter.

## Main model
Input `montclair_state_ws428c.blend` (see ws428). Chain, one run, in this order:
1. `f429a_kasser_stair_band.py` (sbx-cesouth S04): the brick band at the foot of the Kasser Theater's east stair
   (`WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED`) is lifted to 12 mm clear of the paving, so the
   paving no longer pokes through it in patches (555 vertex and face lifts).
2. `f429b_stucco_brightness.py` (sbx-cebase): flat base colours, by eye from photos (UNVERIFIED):
   - `WS25_Partridge_stucco_cream_JoePhoto` (Partridge Hall) (0.53, 0.44, 0.41) -> (0.80, 0.74, 0.62), cream, from
     Joe's Dec. 1 photo of the east facade;
   - `North_wall_CELS_stucco_UNVERIFIED` (CELS) (0.45, 0.45, 0.45) -> (0.80, 0.78, 0.72), from the CELS courtyard photos;
   - `MSU_Stucco_White` (Children's Center bell-cote, NJ Transit clock tower) (0.45, 0.45, 0.45) -> (0.80, 0.79, 0.75),
     the campus white.
   The procedural noise that fed each Base Color is unlinked (the bump stays), so the exporter writes the colour as is.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws428c.blend CHAIN="ws429/f429a_kasser_stair_band.py ws429/f429b_stucco_brightness.py" OUTN="montclair_state_ws429a.blend" bash scripts/ws429/run429.sh
```
On halo, prefix with `WORKSPACE=<folder> <repo>/tools/web-export/workspace.sh`.

Export: `ONLY="t_-2_-1 t_-1_1 t_0_1 t_-2_5" SOURCE_VERSION=ws429a bash tools/web-export/build_web.sh <that file>`.
