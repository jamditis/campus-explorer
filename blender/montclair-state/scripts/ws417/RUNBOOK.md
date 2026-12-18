# ws417 — Schmitt Hall Mansard/Hip Roof, Flat Deck & Coping Cap Rebuild

## Summary
Replaced the crumpled LiDAR roof mesh and stair-stepped membrane deck / coping cap on Schmitt Hall with clean, planar architectural geometry matching 2020 NJ ortho and existing eaves:
- **`OG_Schmitt_roof_membrane_deck`**: Rebuilt from a jagged 21-vertex polygon (which had a 5-step south Tetris tongue jutting into the south hip pavilion and a 5 m × 1.2 m east finger stabbing into `OI_Schmitt_pavilion_hip_roof_tile`) into a clean 8-vertex rectilinear flat deck (`z = 151.370 m`).
- **`OG_Schmitt_mansard_coping_cap`**: Rebuilt as a uniform 0.36 m wide dark-bronze coping cap (`z = 151.28..151.47 m`, 32 faces) around the 8 deck edges.
- **`Schmitt Hall roof (LiDAR)`**: Replaced all 3,950 crumpled/lumpy mat-0 faces with 19 crisp, flat-shaded planar red-tile mansard/hip faces (`Z_EAVE = 149.057 m`, `Z_TOP = 151.340 m`, SE east main and south-bridge eaves extended down-slope to tuck behind `Schmitt Hall barrel tile eave course`, closing both dark overhang slots). Set terracotta `roofc = (0.2991, 0.1950, 0.1395, 1.0)` and `em_ringforce = 1.0` on all sloped faces (zero grey patches, Issue #419). Exact south pavilion / bridge ridge heights marked UNVERIFIED.
- **`ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED`**: Clamped 48 top vertices (`z = 149.11..149.25`) down to `149.02 m` so the white wall tucks cleanly under the south bridge roof.
- **`Schmitt Hall hip + ridge cap tiles`**: Removed 471 redundant horizontal coping-line (`z > 150.95`) and stale south-tongue / east-finger cap-tile components (3 hip components kept).

## Replay
```bash
cd /workspace/nj-scenes/montclair-state
CHAIN="ws417/f417a.py" OUTN="montclair_state_ws417b.blend" bash scripts/ws417/run417.sh
```

## Self-Review
4 WIP renders (`renders/wip/20261218-0254_ws417b_{overview_Schmitt,closeup_Schmitt_S,eye_E_Schmitt,eye_NE_Schmitt}.jpg`) inspected visually:
- First trial (`ws417a`) caught white wall infill poking 5–19 cm through the south bridge roof and dark overhang gaps along the south bridge east/west eaves and SE east eave.
- `ws417b` fixed both cleanly; all 4 views show crisp planar red-tile slopes, clean coping, flat membrane deck, and sealed eave transitions.
