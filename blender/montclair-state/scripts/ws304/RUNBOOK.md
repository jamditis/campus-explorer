# ws304 — Student Center north lawn: walk, door threshold, planting beds (UNIFY W73 rest)

Start: main ws303e (sha256 7e626a0a…). Result ws304d = MAIN (saved 4:54:32 AM ET Dec 3, sha256 f4f6b499…).
Backup montclair_state_pre_20261203ws304.blend = ws303e. Intermediate ws304c (53de5e85…) kept. First build ws304a/b (door walk lowered,
yew modifiers saved viewport-off) superseded after the Codex review of #361 and removed.

## Evidence
- 2020 NJ ortho (maps.nj.gov Basemap/Orthos_Natural_2020_NJ_WM export, x -40..10, y 315..365; not committed): the diagonal walk
  past the W wing's NW corner runs unbroken from SW to the Quad Road walk junction at (-15, 360); the two triangles between that
  walk, the walk from the junction SE to the notch walk, the notch walk and the north face are dark mulch planting beds, not lawn;
  the south bed holds a dark green (evergreen, the photo is leaf-off) mass about 6 x 5 m at x -15..-9.5, y 341.5..346.5.
- `probe304a.py` / `probe304b.py` (1 m top-surface grids, appended subset): RZ2_SC_LiDAR_ground_patch covers
  SF_footway_313028552 from y ~347 to ~353 (the "pale wedge" in the ws303 self-review is that walk cut off by the lawn); the bed
  triangles are ground patch with the ortho-toned grass material. `probe304c.py`: base-mesh vertices of footways 552/553 at the
  gap and of 550 at the door: its end section is 140.592 on the E side vs the 140.55 threshold.
- No ground photo of the north face (as ws303).

## Steps
1. `f304a.py` (merge208 CHAIN via ws303/run303.sh, `CHAIN=ws304/f304a.py INF=…pre_20261203ws304.blend OUTN=montclair_state_ws304c.blend IDS=x`)
   on ws303e: footway 552 pairs in x -30..-12, y 336..358 lifted to ground + 3 cm (48 of 65, max 0.117 m; slab kept); new `WS304_SC_N_planting_beds_mulch_ortho2020_UNVERIFIED` (two beds bounded by
   the walk centrelines and the face, constrained Delaunay on a 0.4 m grid, draped 1.5 cm over the ground patch, 3,664 tris,
   282 m², material WS87_median_mulch_dark_JOEphoto).
2. `f304b.py` on ws304c → ws304d: nine copies of the asset Shrub_Yew core object (shared mesh, lumps + leaf-card modifiers),
   scale 1.1–1.5, seeded jitter, on the ground + 1.5 cm. Copies, not collection-instance empties: the core sits at (18, -90, 0)
   inside its collection, so an empty would have to sit ~100 m away and bbox culls (cutrend189, chunk planning) drop or misfile it.
   The copies' modifiers are added to merge208's _OFF list so poke_restore() turns their viewport bits back on (POKE208 1198).
3. Promote: main → montclair_state_pre_20261203ws304.blend, ws304d → main.
4. Renders: `cams304.sh` (EXTRA/KEEPMOD carry the new objects; the yews need their modifiers on). WIPs 20261203-045[45]_ws304_*_ws304d_*.
5. Tile: the ten new objects were added to t_-1_2 in web/build/main/chunks.json (SKIP_PLAN reuses the plan; their centres are in
   t_-1_2), then `SITE=<clone> SCENE=main SKIP_PLAN=1 ONLY=t_-1_2 SOURCE_VERSION=ws304d build_web.sh`; skirt.glb restored.
   colcmp276: 10 same, 3 new (WS87 mulch, ShrubCore_Yew, Leaf_Shrub_Yew). Tile 91 KB → 2.1 MB (115k yew leaf-card instances).

UNVERIFIED: bed outlines (walk centrelines from OSM/the ortho, ±0.5 m), mulch (no ground photo), the shrubs' species, count and
size (the ortho blob could be one or two small conifers); deciduous trees/shrubs the beds may hold are not modelled.
