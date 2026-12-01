# ws295 runbook (Tue Dec 1, 2026, ~6:30 AM ET): the Kasser amphitheatre stands on the lawn (#295 spot 2)

Session by a4k-cepickn30 on a4000 WSL (main-file owner after lgn-ce247; coordinator, Dec 1).
- Main before: ws294a (sha256 f9692331...). Main after: ws295a (sha256 46ee342a..., saved December 1, 2026, 6:29 AM ET).

1. Ask: Joe's phone screenshot 2 (Nov 30, 10:43, orbit, N 5°, 40.86004 N, 74.19908 W; model (-159.7, 3.3); #295 spot 2, #247 row 5): a round plaza slab sits above the grass, its brown side edge shows like a layer, and the steps to the left show the same layered edge.
2. Evidence (probe295a.py on ws294a; only the bowl, the terrain and the walks evaluated):
   - `Kasser_amphitheater_bowl_hl` was modelled standing on the LiDAR ground, not set into it. Its outer rim (the stage's edge and the seat rows' ends) stands 0.02 to 2.56 m over the lawn outside: 0.4 to 0.6 m at the stage's east and south rim, up to 1.9 m at the back of the seats.
   - The ground outside is `COLE_lawn_post2020_bs` on `Terrain_LiDAR_DTM_1m`, re-snapped by its geometry-node modifiers, so its vertices can't be edited, and ground is never lowered (AGENTS.md rule 6).
3. `f295a.py` (run295.sh, merge208 CHAIN) → ws295a: a lawn berm `KA_amphi_lawn_berm_UNVERIFIED` (3,034 faces, the lawn's own material) from 1 cm under each rim vertex to the ground outside, 2.5 m out per metre of step (1 to 4 m), stopped 0.2 m short of any walk. A rim vertex is shared by the strips on both sides, so no slit opens between them. Slope and widths are the agent's choice, UNVERIFIED: no photo shows the amphitheatre's surroundings.
   - `apron295.json` (the probe's output, the berm's rows) stays on the box, next to the scripts: `/workspace/nj-scenes/montclair-state/scripts/ws295/`.
4. Tile: t_-2_0 exported from ws295a (`build_web.sh`, `ONLY=t_-2_0`). The run's empty paint.json and paint sheet deletions (#293) and its skirt.glb rewrite were left out.
5. Shots (a4000, --gpu): kasser_stage_east_eye, kasser_bowl_air and Joe's readout (j247_05). After: the lawn rises to the stage edge and the seat rows' ends; the brown side band is gone. A faint hairline remains where the berm's outer edge meets the lawn near the south walk (#228's class).
6. When the PR merges, copy ws295a.blend over montclair_state.blend (the main file stays the copy of the newest session).
