# Bloomfield (2026-12-29)

The maintainer asked for the Bloomfield College campus of Montclair State University, and later for the whole town. His choices ([#741](https://github.com/jamditis/campus-explorer/pull/741)): a visible button and the train lead there; the campus and the town center in detail; public photographs first; both stations, Bloomfield and Glen Ridge.

## Facts

- The college quad lies at about (108, -7229) in the model's frame, Bloomfield station at (-212, -7465), 0.4 km from it, Glen Ridge station at (-603, -6632), 0.9 km from it. Both are on the Montclair-Boonton Line.
- First box: x -760 to 620, y -7600 to -6480. OpenStreetMap names 25 college buildings; the 2023 LiDAR has 13 points per m2; the 2020 aerial is there.
- The Newark kit (`tools/newark/`) makes streets, walks, crossings, lots, trees and buildings with flat roofs from the scan and the map. Only `ORIGIN` and `BOX` tie the plan to Newark.

## Design

- `tools/town/` is the shared kit (moved from `tools/newark/`), `tools/town/<place>/` holds what belongs to one place: `place.json` (origin, box), `plan.json`, `looks.json`, `far.json`, its own buildings.
- Bloomfield stands at its true coordinates, cut into squares of 160 m with a manifest of its own (`models/bloomfield/manifest.json`), so a new part of the town is new squares and nothing old is built again. The viewer's tile loader takes the folder. The campus's manifest and first load do not change.
- New in the kit: pitched roofs fitted to the scan (gable, hip, cross gable, dormers), wood siding and porches, lawns told from paving by the aerial's colour.
- One look per building in `looks.json` with its source; a guess is UNVERIFIED. No interiors.

## Steps, one pull request each

- [ ] 1. Kit: `tools/town/`, place file, Newark's model byte for byte the same
- [ ] 2. Kit: roofs, siding, porches, lawns, squares (done); the first plan of Bloomfield (state: docs/HANDOVER.md, "Now: Bloomfield")
- [ ] 3. (code written, not seen in a browser) Viewer: Bloomfield as a place (loader, limits, map, labels, search), the button; opens to visitors when the campus looks right
- [ ] 4. College buildings in detail: Seibert, Knox, Richards, Voorhees, Jarvie, Schweitzer, Talbott, Clee, College Hall, library, Westminster Arts Center, gymnasium, Franklin Street hall, the offices in houses
- [ ] 5. Town center in detail: Town Green, churches, public library, Broad Street, Bloomfield Avenue
- [ ] 6. Bloomfield and Glen Ridge stations, their tracks, the train's stops there
- [ ] 7. The rest of the town, part by part

---

# Streets as one network (2026-12-09)

Joe's ask ([record](https://github.com/jamditis/campus-explorer/pull/390#issuecomment-7560914642)), after the Valley Road and Normal Avenue junction came out as a mess in #388: "part of the problem is you're trying to create individual roads and then connect them all instead of treating the road system itself as an individual unit". In the question dialog he chose one `streets` area (every public street from centre lines and cross sections, junctions from one union, one owner; the other areas give up their street parts) and a junction-first rollout (first PR: the network code and the Valley Road and Normal Avenue corridor; later PRs add streets one by one).

What the junction shows (tiles at f8fbc36): a 2,400 m2 gap between the `valley`, `normal` and `core` footprints that no area owns, with the skirt (114.9 m), valley asphalt (115.1 m), the main model's WS110 Normal Avenue (115.5 m) and a WS134 lawn patch (116.2 m) in it.

Constraint found: the scripted areas cannot be rebuilt here as they were. Terrain heights come from LiDAR grids aligned to each area's fetch box, and the boxes were not recorded (only `southwest`'s is in the README). A full rebuild from new fetches would shift heights by small amounts in every `sw_` tile.

## Design

- `blender/scripted/network.py` (pure, system Python, tested): reads `streets/network.json` (streets as centre lines with true-arc corners, cross sections by stretch: lanes, curbs, walks, verges; junction curb-return radii) and writes the plan surfaces, curbs and markings in the existing plan format. Carriageway = union of the streets' carriageway ribbons, then a closing by each junction's curb-return radius (true arcs at the corners). Walks and verges the same way, outside the carriageway. Lane lines from the sections, stopped at junctions; crosswalks and stop bars per junction.
- `streets/` is an `own_tiles` area. Its footprint is the corridor (carriageway, walks, verges).
- Where the corridor crosses another scripted area, that area gives its ground up: a `claim` rule (areas named in `streets/footprint.json`) lets `supersede.mjs` cut the named areas' ground meshes (`SW_ground_<area>_`, `SW_curbs_<area>_`) inside the footprint in the `sw_` tiles, the same exact cut it makes in the main tiles. `edge.py` samples those `sw_` tiles too, so the streets ground meets theirs at the same height. Their plan files are left as they are (UNVERIFIED until moved: a later clean-up takes the claimed parts out of their plans).
- `valley` is retired: `streets` replaces it. Its tiles go.

## Steps (first PR)

- [x] 1. `network.py` with tests (union, closing fillets as true arcs, sections, lane lines stopped at junctions)
- [x] 2. `claim` in `supersede.py`, `supersede.mjs` and `edge.py`, with tests
- [x] 3. `streets/network.json`: Valley Road from the junction to the descent (replaces `valley`), the junction whole (Valley Road both legs, Normal Avenue west to the end of WS110 at x -61 and its east leg, the triangle island, crosswalks), from the 2020 ortho
- [x] 4. Build (paint.py first), export, the same poses before and after plus junction views, read every view for road-likeness
- [ ] 5. Tests, docs (README, CLAUDE.md index, ROADMAP), review, PR, merge

---

# Edge streets: Valley Road, Normal Avenue, Clove Road (2026-12-09)

Joe's ask: "let's work on the roads and surfaces surrounding the campus like valley road and normal ave etc". Scope note: `notes/BOUNDARY.md` already puts Normal Avenue, Clove Road and Valley Road in scope as edge streets (Joe, 2026-11-29).

Survey (published tiles at `9b75fd0`, top surface on the OpenStreetMap centre line every 4 m):

| Street, stretch | Length | What is on top now |
|---|---|---|
| Valley Road, Normal Ave junction to y 392 | about 600 m | the context `Roads_OSM` ribbon on draped terrain (520 m), main LiDAR patches, skirt |
| Valley Road, y 392 to the descent area (y 619) | 236 m | the 4 km skirt (ortho drape, no road) |
| Valley Road, descent area to US 46 (y 806 to 1290) | about 500 m | the 4 km skirt |
| Clove Road, Upper Mountain Ave to the TV Tower block (y 6 to 436) | 444 m | the 4 km skirt |
| Upper Mountain Avenue (west of the station) | 592 m | the 4 km skirt |
| Normal Avenue east of Valley Road | 260 m | the 4 km skirt (residential, off campus) |
| Normal Avenue x -256 to -61 | 192 m | main hand work `WS110` (bumpy class, #218) |

Already graded by the scripted build: Valley Road in `normal` (south) and `descent` (Yogi Berra Drive mouth), Normal Avenue west of x -256, Clove Road through the Village, Carlisle, Webster, Yogi Berra Drive.

Joe chose (2026-12-09, in the session that opened [#388](https://github.com/jamditis/campus-explorer/pull/388); his two answers are quoted in its description): Valley Road along the campus edge first; on the far side, model the walk, curb, verge and the first metres of each driveway and side-street mouth; houses stay far-field houses.

## Plan: one scripted area per stretch, stacked PRs

Each area: list existing meshes in the footprint first (lesson 2026-11-19), evidence (ortho 2020, LiDAR, OSM), plan files with straight runs and true arcs, carriageway with curbs, walks, paint (centre lines, lane lines, stop bars, crosswalks), side-street mouths, the strip of ground between the road and the neighbours' edges; seams shared vertex for vertex with `normal` and `descent`; houses stay far-field houses (no invented buildings). Then build, export (`SW_AREAS=<area>`), before/after shots of the same views, tests, docs, an independent review, a PR.

- [x] 1. `valley` area (#388): Valley Road from the `normal` area's north cut to the `descent` area's south cut, with the east walk and the side-street mouths on the east side (the west verge is an open roadmap item)
- [ ] 2. Valley Road north of `descent` to US 46
- [ ] 3. Clove Road from Upper Mountain Avenue to the TV Tower block
- [ ] 4. Normal Avenue `WS110` stretch (x -256 to -61): supersede the main model's bumpy paving
- [ ] 5. Upper Mountain Avenue and Normal Avenue east of Valley Road (off campus; lowest priority)

---

# Model fidelity and completeness, southwest corner first

Joe's ask (2026-11-19): better fidelity, realism and completeness of the models, with optimized geometry and level of detail kept. Start at the southwest corner (Sprague Field, Montclair Heights station) and work toward the College of Communication and Media. Use any free public source.

What the survey found (viewer at `74a6a95`): the campus is 36.1 million triangles (16.7 million plain, 19.3 million instanced; tree trunks and branches are 38% of it). In the southwest corner the station exists, but Normal Avenue, the grade crossing, the station lot, Carlisle Road, the west half of Sprague Field and its west grandstand are missing, and three grounds (4 km skirt, north terrain, main terrain) overlap there.

Method: a scripted build, `blender/scripted/`, makes its own `.blend` from public evidence (2025 drone and station photographs, NJ 2020 ortho, 3DEP LiDAR 2017 and 2014, OpenStreetMap). It is a third export source (`sw_` tiles). Inside its footprint it owns the ground: the export takes the other sources' ground out of their tiles there (`tools/web-export/supersede.mjs`).

## Phase 1: station to Sprague Field

- [x] Evidence tools: `tools/evidence/` (fetch ortho, LiDAR, OSM; plan of the published tiles; gridded overlay)
- [x] Plan format with true-arc corners (`blender/scripted/geom.py`, `README.md`)
- [x] Seamless ground builder: one triangulation for terrain, paving, turf; curbs (`ground.py`)
- [x] Paint sheets: lane lines, stalls, football markings drawn into textures (`paint.py`)
- [x] Digitised plan: roads, station, field (`plan/*.json`), checked against the ortho
- [x] Objects: west grandstand, press box, east bleachers, light poles, goalposts, scoreboard, fences, crossing gates, lot lamps (`stand.py`, `fixtures.py`, `place.py`)
- [x] Trees from the LiDAR canopy (the main model's tree asset) and the hedge row
- [x] Export: `sw` scene in `build_web.sh`, supersede step, manifest, far versions
- [x] Viewer: turf category, see-through fences, paint colour kept on painted sheets
- [x] Before/after screenshots of the same views; triangle and size budget recorded
- [x] Tests, lint, docs (VIEWER.md, ROADMAP.md, README.md, AGENTS.md index, CLAUDE.md index)
- [x] Independent review pass before the PR

## Phase 2: the rest of the map, worst gaps first (Joe, 2026-11-19: all three areas, stacked PRs)

A survey of OpenStreetMap against the published tiles ranks the gaps: the north half of the campus (y above 420) is mostly bare ground; the south half is mostly modelled.

- [x] Engine serves several areas: one plan folder per area under `blender/scripted/`, one `.blend`, one supersede mark per area
- [x] Buildings from measured parts (`massing.py`, `building.py`); trees from the LiDAR canopy (`tools/evidence/trees.py`)
- [x] North-east district (`northeast/`, PR #53, merged 2026-11-19): CarParc Diem, Dinallo Heights, Machuga Heights, Student Recreation Center, District Energy Plant, softball stadium, tennis courts, lots and roads
- [x] Stadium district (`stadium/`, y 826 to 1105; PR #54, merged 2026-11-19): Yogi Berra Stadium, the soccer field, the Village residences, Clove Road and its lots
- [ ] South-west remainder: Pittser Field, Carlisle Road north, Lot 30, the Maintenance Building
- [x] The Village west of the railway (`village/`): Clove Road, Hawk Crossings, Sinatra Hall, the four Village halls, nine lots
- [x] Overlook Corporate Center block and the quarry ground north of the stadium district (`overlook/`; first planned under the wrong name "Floyd Hall Arena block", see lessons)
- [x] West strip (`west/`): the start of the corridor. A survey showed Kasser Theater, Cole Hall, Morehead Hall and the College of Communication and Media are detailed and sound; the gap was Carlisle Road north and the College Avenue junction, which were bare terrain
- [ ] Red Hawk Deck to Cole Hall, and the College of Communication and Media (further work needs Joe's photos: the 2020 ortho shows a construction site between Kasser Theater and Cole Hall): scripted additions for what the main model lacks, box scripts (tested on the released `.blend`) for corrections to it
- [ ] Southwest leftovers: midfield logo (the university's artwork: needs Joe's file or permission), lacrosse and field hockey lines, turn arrows, the east platform's brick band, the east canopy

Each area: evidence, plan files (digitised against the ortho and LiDAR, checked by overlay), build, export, before/after screenshots, an independent review, a PR stacked on the one before.

## Review

What was built and how it was checked:

- **Result in the viewer** (same views before and after, `tools/viewer-test/shoot.mjs` views `sw_top`, `sw_station`, `sw_field`, `eye_crossing`): Normal Avenue with centre lines, medians and the gated crossing; the station lot with 63 stalls, islands, lamps, a ticket machine and the mini-high platforms; Carlisle Road; the whole of Sprague Field with rule-book lines, numerals and the 2025 lettering; the west grandstand (22 rows, 5 sections) with its press box; the east bleachers (7 units); five light poles, goalposts, scoreboard, fences, netting, team benches, the hedge and nine trees.
- **Budget.** The southwest tiles are 96,151 plain triangles, 47,226 instanced (trees), 1.8 MB, 12 paint sheets. The whole campus went from 207.5 MB to 174.6 MB and from 16.74 to 16.37 million plain triangles, because the superseded ground left the other tiles (433,162 triangles of the 4 km skirt alone) and `compact.mjs` dropped 33.5 MB of unused instance data.
- **Plan accuracy.** The football field frame fits the four white boundary lines in the 2020 ortho to 0.15 m. Road, lot and stand outlines were drawn over the ortho and corrected until they sat on the image edges (about 0.5 m; the ortho is 0.3 m per pixel).
- **Seams.** After the supersede step, 184 m² of the skirt and 75 m² of the north terrain remain inside the 36,000 m² footprint: thin tucked strips along its 1.2 km edge. Before the cut-in-four rule it was 3,662 m², and one old triangle showed on Normal Avenue.
- **Tests.** `node --test` 121 pass; `python3 -m unittest discover -s tests/py` 18 pass; Ruff clean; `check_viewer_refs.py` and `repo_guard.py` clean.
- **Independent review** (a second agent, read-only) found two bugs and four minor issues; all are fixed: ground patches facing down after `recalc_face_normals`, an unchecked supersede failure in `build_web.sh`, a small-file read in `supersede.mjs`, paint ownership, a seam in closed curbs, and an evidence box 2.5 m short of the footprint.

Not verified (UNVERIFIED), also flagged in object names and plan files:

- Heights and details taken from photographs by eye: stand row rise, press box form, fence and netting heights, lamp heads, crossing mast types, mini-high platform sizes, hedge and tree species.
- The north model's track stands about 0.65 m above the LiDAR ground. This build lifts its ground to it along the corridor (`station.json`, `lifts`). The right fix is in the north model.
- Frame rate on a real GPU: this machine draws WebGL in software.
- The export ran here in a copy of the box's folder layout, from the scripted `.blend` only. The main and north tiles were not re-exported; they were changed only by `supersede.mjs` and `compact.mjs`.

---

# Earlier: viewer upgrade (done)

Plan for the viewer work on branch `joe/wizardly-pasteur-n7mq4j`. Architecture and module contract: [docs/VIEWER.md](../docs/VIEWER.md).

## One campus (added after Joe's correction, 2026-11-18)

- [x] Remove the main / north scene switch from the viewer, links, docs and tools
- [x] Merge main, which now joins the source models at export (`models/main/`, `n_` tiles, `hide` list), and remove the viewer-side ownership grid that it replaces
- [x] Port main's far tile versions, tree level of detail, far trees, land cover, grass tufts and material work into the new modules (`viewer/world.js`, `viewer/scenery.js`, `look.js`)

## Phones and full screen (added on Joe's request, 2026-11-18)

- [x] Full screen button and `F` key; an "immersive" fallback where the browser has no Fullscreen API (iPhone Safari)
- [x] Phone layout: one top bar with search, full screen, controls and the mode switch; portrait and landscape
- [x] Lite profile for phones: nine tiles near the view, eviction, no skirt, lower pixel ratio
- [x] Touch sticks and buttons for fly and walk

## Fast

- [x] Stream tiles: show the view after the far-field ground and the nearest tiles, load the rest nearest-first while you explore
- [x] Decode meshopt geometry in workers; compile shaders before a tile is added
- [x] Draw only when something changed; redraw shadows only when the sun, the focus or the scene changed
- [x] Adaptive resolution: drop resolution while moving on a slow GPU, sharpen when still
- [x] Build collision BVHs on demand near the player instead of for the whole campus when Walk starts
- [x] Ask before streaming the full campus on a data-saver connection

## Accurate

- [x] Sun direction fix: the default sun sits in the north-west sky, which cannot happen at 40.86° N. Use a real date and time
- [x] Time-of-day control with the real solar position for the campus; "now" button
- [x] Georeference in the viewer: latitude, longitude and NAVD88 elevation readout, compass (true north), scale bar
- [x] Overview framing from the real tile extents (the hard-coded box has north and south swapped)
- [x] Measuring tool: distance, horizontal run and height difference between picked points
- [x] Place names and positions from OpenStreetMap, with the source shown; nothing inferred from joined mesh names
- [x] Walk collision: slide along walls, step up curbs and stairs, never fall through gaps

## Fun

- [x] Search and fly to any named building; labels over the model
- [x] Minimap drawn from the model itself; click to go there
- [x] Guided tour
- [x] Touch sticks and gamepad support; smoother fly and walk
- [x] Share link that restores the exact view; photo button
- [x] Keyboard shortcuts and a help sheet
- [x] Lamps glow at night

## Quality

- [x] Unit tests (`node --test`) for every pure module; run in CI
- [x] Headless smoke test and standard screenshots that run anywhere (`tools/viewer-test/`)
- [x] Before/after screenshots of the same views
- [x] Favicon and social sharing tags
- [x] Docs: VIEWER.md, README, ROADMAP, AGENTS index
- [x] Independent review pass before the PR

## Review

What was checked, and how:

- Unit tests: 111 pass (`node --test`). They cover the georeference, solar position, tile order, share links, place search, and the arithmetic of the compass, labels and measuring tool.
- Georeference: `viewer/geo.js` agrees with pyproj to 5.5e-9 m. Building positions in both source models agree with OpenStreetMap to 4 m or better, with no systematic shift.
- Headless browser (software WebGL): smoke test of every mode and tool, plus screenshots at 1280x800, 390x844 (portrait, touch) and 844x390 (landscape, touch). No overlapping controls, no console errors.
- An independent review of the viewer core found 15 defects; all are fixed (commit 77d2500).
- Before/after screenshots of the seven standard views (`tools/viewer-test/shoot.mjs`).

Not verified (UNVERIFIED):

- Phone memory and frame rate. The nine-tile lite budget is an estimate; it was tested only in an emulated phone viewport, not on a device.
- Frame rates. This machine draws with software WebGL, so no real GPU timing exists.
- Reduced-motion behaviour of the tour and labels (coded, not exercised in a browser).

Lessons are in [lessons.md](lessons.md).

## Phase 3: fix-ups, format extensions, water, viewer (Joe, 2026-11-20: "all of the above")

Order: the engine first (plan agents need the new format), then the plans, then one export per PR.

One PR, not two: a PR with new plans and old tiles would leave `main` inconsistent, and only one branch can be pushed.

- [x] Building format: `wells` (sunken roof areas, second roof colour), garage ramp bays; Overlook tower, wing and garage; CarParc Diem
- [x] Surface kind `water` and a water material in the viewer; the Village basin pond and pool
- [x] Marking types `arrow` (with a measured `length`), `crosswalk`, `text`; paint on a deck's roof
- [x] Stand style `bowl`; Yogi Berra Stadium's concrete seating
- [x] `free_edges`: the footprint may run under another model's building
- [x] Fix-up pass, one agent per area; an independent code review (5 defects, fixed) and a cross-area plan review (6 defects, fixed)
- [x] West footprint widened: Webster Road beyond its mouth, the Feliciano loop, the lot by University Hall
- [x] Viewer: Pittser Field turf tone; pines with an opaque leaf material count as crowns
- [x] Export: tree instances for groups of 2 to 4, packed rotations, half-size far images, `REPACK=1`
- [ ] Export `sw10`, before/after screenshots, PR

Blocked: the corridor to the College of Communication and Media needs Joe's photos (the 2020 ortho shows a construction site there).

Review: what stays open is in `docs/ROADMAP.md` under Completeness, one line per area.

## Phase 4: stacked work after PR #58 (Joe, 2026-11-20: keep working, stack PRs, merge from the top)

- [x] Defects of #58: edges cut exactly at the footprint, far-field ground out of the scripted areas, no ground through the stadium rows; edge blend by offset from the LiDAR
- [x] Shared tile images; tree instancing; far-field cuts (skyline stand-in, lighter far ground, hidden filler dropped); download 198.4 to 180.2 MB
- [x] College of Communication and Media rebuilt as a scripted area from Joe's floor signs and lobby photos, with the main model's facades carried over
- [x] Alumni Green plaza corrected from Joe's photos, published through the scripted build
- [x] Two new areas: the Webster Road band and the Lot 60 complex
- [x] Viewer: interiors and room labels, arrivals above ground (Joe's bug report), a soft flight limit
- [ ] Browser checks on the new tiles: floor 2 walking, room labels on screen, the stair
- [x] Next areas from the survey: core walks and drives (`core`), Lots 1 and 2 with the Normal Avenue houses (`normal`); export sw12, 185.6 MB
- [x] Teaser film (`tools/teaser/`): delivered, then stopped on Joe's word (2026-11-21); no more work on it. The tooling stays in the repository, unused

Engine features added: `adopt` (carry objects over from the release file, with a fix hook), supersede `volumes`, `interiors`, building options (ring roof, recessed windows, openings), `free_edges`.
