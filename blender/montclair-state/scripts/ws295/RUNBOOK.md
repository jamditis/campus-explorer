# ws295 runbook (Tue Dec 1, 2026, ~6:30 AM ET): the Kasser amphitheatre stands on the lawn (#295 spot 2)

Session by a4k-cepickn30 on a4000 WSL (main-file owner after lgn-ce247; coordinator, Dec 1).
- Main before: ws294a (sha256 f9692331...). Main after: ws295a (sha256 f5b1e63c..., saved December 1, 2026, 7:44 AM ET).

1. Ask: Joe's phone screenshot 2 (Nov 30, 10:43, orbit, N 5°, 40.86004 N, 74.19908 W; model (-159.7, 3.3); #295 spot 2, #247 row 5): a round plaza slab sits above the grass, its brown side edge shows like a layer, and the steps to the left show the same layered edge.
2. Evidence (probe295b.py on ws294a; only the bowl, the terrain, the WS60 edge apron and the walks evaluated):
   - `Kasser_amphitheater_bowl_hl` was modelled standing on the LiDAR ground, not set into it. Its outer rim (the stage's edge and the seat rows' ends) stands 0.02 to 2.56 m over the lawn outside: 0.4 to 0.6 m at the stage's east and south rim, up to 1.9 m at the back of the seats.
   - The ground outside is `COLE_lawn_post2020_bs` on `Terrain_LiDAR_DTM_1m`, re-snapped by its geometry-node modifiers, so its vertices can't be edited, and ground is never lowered (AGENTS.md rule 6). `WS60_terrain_edge_apron_LiDAR_to_skirt` lies over the terrain in places; the ground is the higher of the two.
3. `probe295b.py` writes `berm295.json`, a height field on a 0.25 m grid round the bowl. Every rim vertex casts a cone down at 1 in 2.5, and the berm takes the highest cone where it stands over the ground. Under the bowl it stays 5 cm below the bowl's surface. Within 1 m of a walk it lies on the ground, so it never meets a path.
4. `f295a.py` (run295.sh, merge208 CHAIN) → ws295a: one continuous mesh `KA_amphi_lawn_berm_UNVERIFIED` in the lawn's own material. It holds the berm cells, the under-bowl cells within two cells of them (the joint at the rim never opens) and one ring of cells at the ground (the outer edge lies on the lawn). Slope, reach and the walk clearance are the agent's choice, UNVERIFIED: no photo shows the amphitheatre's surroundings.
   - A first build from per-edge strips (probe295a) left 0.4 m seams where the seat rows step (review of the first PR head); the height field replaced it.
   - `berm295.json` stays on the box with the scripts: `/workspace/nj-scenes/montclair-state/scripts/ws295/`.
5. Tile: t_-2_0 exported from ws295a (`build_web.sh`, `ONLY=t_-2_0`). The run's empty paint.json and paint sheet deletions (#293) and its skirt.glb rewrite were left out.
6. Shots (a4000, --gpu, before = the #306 tiles): kasser_stage_east_eye, kasser_back_seats, kasser_bowl_air and Joe's readout (j247_05). After: the lawn rises to the stage edge and to the seat rows' ends; the brown side band and the black line beside the seats are gone. Faint hairlines remain where the berm's outer edge meets the 1 m terrain (#228's class).
7. When the PR merges, copy ws295a.blend over montclair_state.blend (the main file stays the copy of the newest session).
