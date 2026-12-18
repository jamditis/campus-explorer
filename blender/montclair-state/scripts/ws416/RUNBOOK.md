# ws416 Runbook — Close Life Hall SE L-shaped Roof Opening (Issue #475)

## Summary
- **Date**: 2026-12-18 (00:28–01:12 AM ET)
- **Base**: `montclair_state_ws415b.blend` (sha256 `3cd745d0592c75d7baddcd2e5dd2e734ea7e319dcb8485e1affba3cdda6955c8`)
- **Output**: `montclair_state_ws416c.blend` promoted to `montclair_state.blend`
- **Target object**: `Life Hall roof (LiDAR)` (mat 0 `Roof_tile_or_membrane__life_ws401`)

## Root Cause (Issue #475)
- Issue #475 reported an L-shaped green opening with exposed edges and scattered fragments next to the flat grey roof at CCOM on the live Explorer.
- Raycasts, diagnostic renders, and 2020 NJ ortho verification (`data/ortho2020.png`) confirmed the defect is on `Life Hall roof (LiDAR)` immediately east of CCOM's east wing (`x=22.8..50.6, y=5.4..39.1`): the LiDAR roof mesh stopped 4–5 m short of the L-shaped eave fascia of `WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED` (`z=145.35 m`), exposing green terrain grass and interior walls.
- Adjacent defects: 119 depressed flat-roof dimple vertices forming a curved dotted arc (`z=147.0..147.74 m`) and crumpled LiDAR triangles on the east-wing SW corner slope.

## Fix (`scripts/ws416/f416a.py`)
- Flattened 119 flat-roof dimple vertices to `z=147.742 m`.
- Removed 3,036 ragged/crumpled mat-0 faces inside the SE replacement zone.
- Added 24 vertices / 14 flat-shaded planar membrane faces closing the L-shaped sloped band (`z=145.34/145.35 -> 147.742 m`) and flat-roof cap, with 6 mm tucked overlap seal skirts along the south, east, and inner flat-roof joins so no butt-joint slits or z-fighting occur.
- Set `roofc = (0.8904, 0.8994, 0.7832, 0.0025)` and `em_ringforce = 0.0` on new geometry.
- Exact slope band geometry marked UNVERIFIED (matches adjacent ws402 Life Hall slope planes; solid roof footprint verified against 2020 NJ ortho).

## Verification
- `merge208.py` clean: `POKE208 restored 1250 notback 0`, peak RAM 2.05 GB.
- 4 WIP renders in `renders/wip/20261218-0108_ws416c_*.jpg` (overview, close-up, eye-level SE, eye-level E) verified clean from aerial and pedestrian views.
