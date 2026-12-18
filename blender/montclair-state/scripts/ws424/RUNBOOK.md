# ws424 — Kasser Plaza free-standing stair removal (#313) & Cole Hall east walk plinth trim

Date: 2026-12-18 (ET)
Input: `montclair_state.blend` (`ws423c`, sha256 `59814601fbf12d1300a8f18d55b0dba979cfff33be40ea282a4ec69dacc3e58c`)
Output: `montclair_state_ws424b.blend` -> promoted to `montclair_state.blend` (sha256 `1f970208d674baf9b109ef5a161012fdd66b926078ec205546c624e10127a470`)

## Problems fixed
1. **Issue #313 — Free-standing stair in Kasser/Cole plaza (`t_-2_-1.glb`)**:
   - `Alexander Kasser Theater roof (LiDAR)` still contained 32 orphaned components (264 faces) from an early superseded stair (`Kasser_step_concrete_cm`, `Kasser_step_nosing_cm`, south cheek wall `Arcade_stucco_white_ck`, and two `Arcade_rail_maroon_ck` handrails + posts) at `x=[-192.5, -183.9], y=[-68.0, -60.8], z=[128.35, 131.16]` sticking out of the flat plaza deck (`COLE_plaza_deck_bs`) and leading into the blank retaining wall.
   - After removing the 32 orphaned components, self-review caught a ~2 m x 6 m strip of `Terrain_LiDAR_DTM_1m` green grass poking 2–15 cm through `COLE_plaza_deck_bs` in the newly exposed footprint (`x=[-190,-188], y=[-67,-61]`). Graded 168 vertices of `COLE_plaza_deck_bs` in `x=[-192.5,-186.5], y=[-68.5,-59.5]` to at least `+0.08 m` above the DTM (max `+0.291 m`) so the paved plaza is continuous with zero grass poke-through.
2. **Cole Hall east walk protruding plinth (`t_-1_-1.glb`)**:
   - `WS339_Cole_addition_E_plinth_UNVERIFIED` extended ~3.5 m north past the NE corner of Cole Hall's north addition (`(-93.695, -65.556)`), slicing through the round shrub bed and blocking the concrete sidewalk.
   - Deleted 9 protruding components (54 faces) north of the NE corner plane (building axis `-13.2121 deg`) and clamped 8 overhanging corner vertices flush to the NE corner face (zero gap, zero protrusion).

## Replay command
```bash
cd /workspace/nj-scenes/montclair-state
CHAIN="ws424/f424b.py" OUTN="montclair_state_ws424b.blend" bash scripts/ws424/run424.sh
```

## Verification
- `merge208.py`: `POKE208 restored 1250 notback 0`, peak RAM 2.04 GB; University Hall untouched.
- 4 WIP renders verified with terrain modifiers ON against `SELF_REVIEW.md`:
  - `renders/wip/20261218_1656_ws424b_1_aerial_kasser_plaza.jpg`
  - `renders/wip/20261218_1656_ws424b_2_eye_kasser_plaza.jpg`
  - `renders/wip/20261218_1656_ws424b_3_eye_cole_walk.jpg`
  - `renders/wip/20261218_1656_ws424b_4_closeup_cole_corner.jpg`
