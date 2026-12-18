# ws423 — Student Center Plaza & Annex ground-over-paving fix (Issue #241)

## Problem
Visual inspection and 1 m BVH raycasting across Student Center Plaza and the adjacent Annex walks/terrace (`x=[-115, 25], y=[242, 325]`, Issue #241) showed six overlapping ground/terrain meshes poking up to +0.88 m above paving and fighting each other on adjacent lawns:
- `WS60_terrain_edge_apron_LiDAR_to_skirt` (coarse triangles): 114 m^2 over `QXP_pedestrian_area_313024781_paving_UNVERIFIED`, 42 m^2 over `QXP_footway_313026396_UNVERIFIED`, 17 m^2 over `Footpaths_OSM`, plus bridging slivers over `MK lower walk slab`.
- `SA_ground_lower_patch_UNVERIFIED`: 85 m^2 over `MM terrace paving`, 44 m^2 over `ML stepped ramp`, 23 m^2 over `StudentCenter court paving slab`, 20 m^2 over `QXP` plaza, 13 m^2 over `WS24` asphalt.
- `RZ2_SC_LiDAR_ground_patch_UNVERIFIED`, `QW_DTM_north_edge_ramp_UNVERIFIED`, `UG_Partridge_E_seam_fill_lawn_UNVERIFIED`, and `MN lawn bank south of the Annex lower walk (UNVERIFIED)` also poked through walks/paving and z-fought `SA_ground_lower_patch` on the Annex lawn bank.

## Fix (`f423c.py` via `run423.sh` / `merge208.py`)
1. Built world-space BVHs for all 41 paving/walk/plaza/terrace/stair/ramp meshes in `x=[-115, 25], y=[242, 325]`.
2. Clamped exact-interior vertices of the 5 high-res lawn patches at least 0.10 m below any paving surface (keeping exterior lawn edges flush with the plaza rim so no shadow slit forms).
3. Separated stacked lawn layers (`RZ2`, `QW`, and `MN lawn bank` lowered >= 0.08 m beneath `SA_ground_lower_patch` where they overlap), eliminating the two-tone green camouflage blotches on the Annex lawn bank.
4. Clamped coarse `WS60_terrain_edge_apron_LiDAR_to_skirt` both per-vertex and via 21-point barycentric triangle sampling so zero coarse triangles bridge over `QXP` plaza, `MK lower walk`, or `SA`/`QW` lawns.
5. Verified with 4 WIP renders (terrain modifiers ON) against `SELF_REVIEW.md`. University Hall untouched.
