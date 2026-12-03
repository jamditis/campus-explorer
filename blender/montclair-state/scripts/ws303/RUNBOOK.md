# ws303 — Student Center north entrance: a doorway in the north notch, and the walk from Quad Road up to it (#348)

Start: main ws302b (sha256 7cecd9a5…). Backup montclair_state_pre_20261203ws303.blend = ws302b. Session by Void, Thu Dec 3,
~2:38 AM ET. Result ws303d = MAIN (ws303a/b/c intermediates).

## Why
#348: the interior plan's north entrance (blender/scripted/studentcenter/interior.json, level 2, (-7.9, 334.1); campus
accessibility map 2026-08-26, automatic door) had no opening in the main model: a ray due south from (-7.9, 346.0, 141.7)
hits `StudentCenter L0_low` three times (y 334.93, 334.71, 333.37), and the model showed lawn up to the wall.

## Evidence
- `probe303a.py` (empty file + the objects of chunks t_-1_1 and t_0_1): within 12 m of the listed point only
  `RZ2_SC_LiDAR_ground_patch_UNVERIFIED`, `StudentCenter L0_low`, `SC wing rhythm L0 piers+recessed ribbon` and roof units.
- `probe303b.py`: L0_low's north face (facing 23, towards Quad Road) runs from (-24.26, 341.84) to a re-entrant corner at
  (-7.82, 334.89). There the outline (the OSM outline too) steps in 1.4 m (a wall facing 113), runs 1.54 m across (facing 23)
  and back out along a 5.85 m side wall (facing 293) of the block to the east, whose north face stands ~3.5 m further out.
  The listed point (-7.92, 334.11) is on the notch's 113-facing side wall.
- 2020 NJ ortho (maps.nj.gov Basemap/Orthos_Natural_2020_NJ_WM, x -40..20, y 305..365; not committed): the walk from the Quad
  Road curve runs straight SSW (bearing ~21°) into the dark slot between the two roof blocks, i.e. into that notch. No ground
  photo of the north face was found this session.
- `probe303c.py` (evaluated): the ground patch is 140.50 at the notch's back wall, falling to ~140.0 12 m out.
- `probe303e.py`: `SF_footway_313028550_UNVERIFIED` (OSM walk, 0.3 m slab) has a 5.4 m stub into the notch (y 332.9..338.2)
  lying 0.15-0.73 m under the ground patch, and the walk from the north stops at y ~350: an 11 m gap the ortho shows paved.

## Steps
1. `doors303.json` = ws279's door list with studentcenter2 at the notch's back wall: centre (-7.67, 333.28), facing 23,
   sill 140.55 (5 cm over the ground there; the ground patch rises to 140.59 just inside), din 0.64 (outline + wall 0.5 +
   lining 0.15, as door 1). Earlier tries, kept as intermediates: ws303a (on the north face 1.5 m west of the corner, sill
   140.46: 0.3 m step up from the lawn, head into the ribbon windows), ws303b (same place, sill 140.22: clean, but the ortho
   puts the walk in the notch and the spot west of it is a planting bed).
2. `run303.sh` (merge208 CHAIN, 1.5 GB watchdog) with `W2=0.7 CHAIN=ws303/f303a.py` (= ws279 f279a with the half width from
   the environment) on ws302b → ws303c: a 1.4 m x 2.4 m opening that stays inside the notch's 1.54 m back wall (a 2 m one
   pulled DOUT out to the north face 1.4 m forward and cut the corner). L0_low loses 3.36 m² of wall; jambs, head and concrete
   threshold on L0_low in its ribbed white. `probe303d.py` (= probe279d with rays at u -0.5/0/0.5): CLEAR.
3. `CHAIN=ws303/f303b.py` on ws303c → ws303d = MAIN: the footway stub and the walk's end (x -16..6, y 328..351) lifted to the
   ground patch + 3 cm (14 vertex pairs, max 0.73 m; bottoms keep the 0.3 m slab), and the gap bridged with the same slab
   (8 sections, 32 faces, top = the larger of the straight line between the ends and ground + 3 cm). No other vertex moved.
4. Renders (`cams303.sh`): the #348 camera before (ws302b) and on each try (renders/test), WIPs on ws303d (renders/wip).
5. Tiles: `SCENE=main SKIP_PLAN=1 ONLY="t_-1_1 t_-1_2" SOURCE_VERSION=ws303d build_web.sh`; skirt.glb restored. t_0_1 is not
   touched by ws303c/d. colcmp276: t_-1_1 114 same, t_-1_2 10 same. `ray303.mjs`: nine rays along the door's normal (u -0.5/0/0.5,
   z 140.65/141.5/142.8) hit L0_low in the published t_-1_1 and nothing in the re-export; due south at x -7.5 1 → 0 hits; at
   x -7.9 (8 cm west of the notch's mouth) 3 → 2, the corner itself.
6. interior.json: the north entrance moves to (-7.67, 333.28) (0.05 m from the OSM outline's notch back wall).
7. Interior tile (Codex P2 on PR #359: the published interior still had its lining opening at the old point, so a wall stood
   0.25 m behind the new doorway): `blender -b --factory-startup --python blender/scripted/build.py -- <empty dir>
   /tmp/ws303/sc_in.blend --areas studentcenter`, then `SCENE=sw ONLY=sw_in_studentcenter_t_-1_1 build_web.sh
   /tmp/ws303/sc_in.blend`; skirt.glb restored. Same build from origin/main's interior.json gives F2 walls 1234 tris, the new
   one 1222 (the lobby moves). Rays along the door's normal (u -0.5/0/0.5, z 141.0/141.7/142.8, from 3 m out to 4 m in): 2-3
   hits on SW_STCT_F1_walls in the published tile, 0 in the re-export. colcmp276: 4/4 same. The tile now ships with float
   positions like the other sw_in tiles exported since #333 (54,648 → 68,920 B).

UNVERIFIED: the door's width (1.4 m, the notch's width) and position across the notch; the threshold (the plan's level-2 floor
stays 140.8, so the interior is 0.25 m above the threshold: a step or ramp inside is not modelled); whether the walk's last
11 m is a ramp with a side wall (the ortho shows a pale strip along its east side); the walk's slope follows the LiDAR ground
patch. No door leaf or glass (an opening, as the other ws279 doors).

# Part 2 — Student Center north lawn: hole in the ground patch at the west wing's foot (UNIFY W73)

Start: main ws303d. Result ws303e = MAIN (saved 3:09:43 AM ET, sha256 7e626a0a…).

## Evidence
- ws303 self-review: from NW the lawn along the west wing's north face drops into a stair-stepped pit at the wall foot
  (renders/test/20261203-0300_ws303_oblique_SC_N_west_wing_foot_from_NW_high_ws303d_main_sub.jpg).
- `probe303f.py` (2 m grid, evaluated near the box): `RZ2_SC_LiDAR_ground_patch_UNVERIFIED` has a hole at x ≈ −24…−16,
  y ≈ 332…346, partly under the wing; outside the wing `Context_skirt_3DEP_ortho_4km` shows there, 0.1–0.2 m below the patch.

## Steps
1. `f303c.py` (merge208 CHAIN) on ws303d → ws303e: on a 0.25 m grid over x −30…−8, y 328…350, every cell whose centre misses
   the patch and is not under the Student Center's L0/L1 roofs gets a quad added to the patch mesh itself (582 quads, x −25…−8,
   y 338…349), corners at the patch height (its ray hit, else inverse distance from the 8 nearest patch vertices) − 1 cm;
   'ortho' UVs from an affine fit of the patch's own UVs (residual 0.0). Nothing else changes.
2. Renders: eye from NW at the wing foot, before (ws303d) and after (ws303e), and the NW oblique (renders/test/20261203-0309_*).
3. Tile: `SKIP_PLAN=1 ONLY=t_-1_1 SOURCE_VERSION=ws303e`; skirt.glb restored; colcmp276 114/114 same; the patch grows
   14,019 → 14,543 triangles. Vertical ray at (−20, 341): 0 hits → the patch. The exported patch stops at y ≈ 343 (as before),
   so the fill north of that is in the .blend only.

UNVERIFIED: the filled ground's height (interpolated from the patch, no LiDAR used); the 2020 ortho shows a planting bed with
trees north of the wing, which is still lawn.
