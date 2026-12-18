# ws415 RUNBOOK (Dec 17, 2026, 10:29–11:03 PM ET)

## Goal
Resolve the two visual issues flagged to Joe at the end of ws414 (wavy/faceted Speech/Memorial East Lawn and dark/sunken West Court from the west lawn), plus clean up remaining floating undraped footpath joint polygons around Speech Building.

## Root causes found
1. **West Court crater (f414c.py bug)**: In ws414c, WS414_west_court_terrain_smooth raycasted a 1 m grid over x 45..93, y 101..141 onto Terrain_LiDAR_DTM_1m without checking Is Hit. Eight single-vertex raycast misses (at x=52, 61, 70, 93) returned Hit Position Z = 0.0, and 25 iterations of BlurAttribute bled 0.0 into 1.5 m-deep craters inside the West Court, dragging draped Footpaths_OSM down (max dz = 1.53 m) and leaving 1,115 steep interior terrain faces (|nz| < 0.7).
2. **East Lawn faceting**: All 4,579 polygons of QM_terrain_band_underlay_UNVERIFIED were flat-shaded (use_smooth = False), producing visible diagonal triangle bands across the Speech/Memorial East Lawn slope, plus 186 dihedral edges > 15 deg.
3. **Floating footpath joints**: 270 more polygons of 'Footpath control + expansion joints (3h)' just north/west of ws414's y <= 140 cutoff (x 37..71, y 140..154) floated 0.35–3.76 m in midair above evaluated Terrain_LiDAR_DTM_1m, appearing as black horizontal stripes across Speech Building's west wall when walkways are draped.

## Changes (built on ws414c via merge208.py, POKE208 restored 1250 notback 0, peak RAM 2.06 GB; University Hall untouched)
- f415a.py: Replaced WS414_west_court_terrain_smooth node group in-place with normalized weighted-blur WS415_west_court_terrain_smooth_GN (blur(is_hit * z) / max(blur(is_hit), 1e-4), 25 iterations on uniform 1 m grid, 4 m smoothstep feather in x 50..88, y 106..136, grade UNVERIFIED). Interior West Court (x 54..84, y 110..132) steep terrain faces (|nz| < 0.7) dropped from 1,115 (1,881 pre-ws414) to 167; Footpaths_OSM max dz dropped from 1.53 m to 0.67 m (crater eliminated).
- f415b.py: Set use_smooth = True on all 4,579 polygons of QM_terrain_band_underlay_UNVERIFIED and applied 6 passes of gentle clamped Laplacian smoothing (lambda=0.35, z clamped to [orig_z - 0.05, orig_z + 0.20]) to 2,600 interior East Lawn vertices (x 98..126, y 98..146, grade UNVERIFIED).
- f415c.py: Removed 285 undraped polygons from 'Footpath control + expansion joints (3h)' in x 37..95, y 100..155 (where OZ_walk_joints_auto_GN_UNVERIFIED already draws properly draped joints on Footpaths_OSM).

## Outputs & verification
- Main promoted: montclair_state.blend = montclair_state_ws415b.blend (11:00 PM ET, 339,343,182 B, sha256 3cd745d0592c75d7baddcd2e5dd2e734ea7e319dcb8485e1affba3cdda6955c8).
- Backup: montclair_state_pre_20261217ws415b.blend = ws414c (5f372314...75a2, cmp OK).
- WIP renders (visually checked against SELF_REVIEW.md):
  - renders/wip/20261217-2257_ws415_oblique_overview_Speech_Memorial_from_SE_high_ws415b_sub.jpg
  - renders/wip/20261217-2257_ws415_eye_Speech_from_W_lawn_ws415b_sub.jpg (rendered with KEEPMOD for draped walkways)
  - renders/wip/20261217-2259_ws415_eye_Speech_E_front_from_NE_lawn_ws415b_sub.jpg
  - renders/wip/20261217-2259_ws415_closeup_Speech_NE_ws415b_sub.jpg
- Note on viewer tiles / PR #479: PR #479 (ws413-speech-walls-corners-joints) is 100% green (mergeStateStatus: CLEAN, both Codex threads resolved) and awaiting merge; left its branch untouched so ws415 tiles can export cleanly onto main after PR #479 merges.
