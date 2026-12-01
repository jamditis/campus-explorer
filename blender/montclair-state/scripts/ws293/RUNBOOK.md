# ws293 runbook (Mon Nov 30, 2026, ~8 PM ET): Cole Hall's north beds (#245)

Session by lgn-ce247. Legion's GPU was held for Joe, so the Blender run, the export and the shots ran on a4000 WSL
(ionice -c3 nice -n19, one Blender job, checked free first).
- Main before: ws292b (sha256 53cb0b96…, copied from Legion and checked there).
- Main after: ws293a on a4000 (/workspace/nj-scenes/montclair-state/montclair_state.blend there). Copy it back to Legion before the next session.

1. Ask: Joe's phone shots 2 to 4 (#247) show Cole Hall's mulch beds as blobs: one across the plaza walk, one raised over the
   lawn as a brown band, and the surfaces lumpy.
2. Evidence:
   - Main ws292b: `COLE_planting_beds_smooth_bu` is one mesh of three blobs about 20 m across (x -165..-78, y -78..-56),
     130.4..134.9 m, with a Solidify. It lies mostly under the lawn and under the building, and pokes up in lumps across the walks.
   - The terrain under it carries the post-2020 lawn material.
   - The 2020 ortho (`/workspace/data/cole`, fetch.py) shows the north side as a construction site: the blobs' source.
   - Post-2020 photos (reference only, not committed): Joe's aerial from the north-west, and the USGBC day aerial
     (usgbc.org/projects/susan-cole-hall; landofjawn ~/campus-refs/susan-cole-hall). They show a planted bed along the east
     block's north facade with a pebble strip at the wall, a strip bed along the west wing's north wall, and beds beside the
     string-light walk east of the round plaza.
   - Wall line: the west wing's and the east block's north faces lie on one line, y = -0.2335 x - 100.72 (fitted to the
     published 'Susan A. Cole Hall walls', 0.1 m).
3. `beds293.mjs` (node, on the published tiles; kept here) writes `beds293.json`.
   - Two bands along that line: east x -99.5..-60.5, 0.6 to 6.6 m out (240.3 m²); west x -159.5..-134.5, 0.6 to 3.1 m out (64.2 m²).
   - A 1 m grid, the top 6 cm over the tiles' top lawn (the old bed left out), and a 10 cm edge face.
   - No grid point lies over paving. Depths and ends are read from the photos: UNVERIFIED.
4. `f293a.py` (run292.sh, merge208 CHAIN) → ws293a.
   - The old bed object goes; it is also dropped from merge208's list of modifiers to restore.
   - WS293_Cole_north_bed_east_UNVERIFIED and _west_UNVERIFIED are added in WS3_Mulch_bark_dark_brown.
   - The beds beside the string-light walk are not drawn: their outline is not readable from the photos.
5. Tile:
   - `SOURCE_VERSION=ws293a SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1" build_web.sh ws293a.blend` on a4000 into a scratch site. The two
     objects went into t_-1_-1's chunk list, and the old bed came out (backup chunks.pre293.json).
   - The export joins the beds into the WS4 sign bed's mesh by material: mulch 1,636 → 1,112 triangles. The tile goes from
     355,514 to 354,990 triangles and from 5,049,216 to 5,036,536 bytes. Only t_-1_-1.glb and its label are kept.
6. Shots (a4000, shot tool `--compare --gpu`): views 2, 3 and 4 of #247 and the east bed from above. The blobs are gone,
   and the two bands lie along the walls. Left for a later session:
   - The shrub rows that stood in the blobs now stand on the lawn beside the walk: the walk-side beds the photos show
     (under those shrubs) are not drawn yet.
   - The east bed follows the main wall line, so along the east block's set-back western part (x -99.5..-88) a lawn strip
     shows between the bed and the wall.
