# ws421 — Seal Memorial Auditorium SE terrain barcode holes

## Problem
`QM_terrain_band_to_DTM_cut` on `Terrain_LiDAR_DTM_1m` cut 4 parallel strips (269 m^2 across x=69..97, y=64..99) plus two stray pockets north of Memorial/Speech ((61,128) and (57,146)) outside `QM_terrain_band_underlay_UNVERIFIED`'s coverage, leaving pitch-black void holes visible in aerial and eye-level views.

## Steps
1. `dump_holes.py`: read-only pass with `Terrain_LiDAR_DTM_1m` terrain modifiers enabled; writes `memorial_holes.json` (evaluated terrain & QM Z grids).
2. `f421a.py` via `run421.sh` (`merge208.py`): fits local affine `ortho` UVs from nearby `QM_terrain_band_underlay_UNVERIFIED` loops (max err ~2.8e-3), solves 2D discrete Laplace interpolation over all 274 hole grid points, emits 605 smooth quads in `QM_terrain_band_underlay_UNVERIFIED` (slot 0 = `Ground_ortho_grass`) with -0.015 m rim tuck and -0.06 m outer skirt tuck.
3. `rend421.py`: verifies 0 holes remain in all 3 regions and renders 4 WIP views with terrain modifiers ON.
