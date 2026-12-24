# CLAUDE.md — campus-explorer

Guidance for Claude Code sessions. These are hard constraints. The canonical contract is [AGENTS.md](AGENTS.md); read it first.

## What this is

Open 3D models of NJ college campuses (Blender 4.5 LTS, free public data) and a static three.js viewer on GitHub Pages. Montclair State first. `.blend` files live on Releases, never in git.

## Hard rules

1. Follow every rule in `AGENTS.md`: designer mindset, UNVERIFIED labels, Joe's photos beat OSM/LiDAR/ortho, straight runs and true arcs, layered builds then unification, raise-only lot paving, markings painted into the asphalt, soft light and free data only.
2. Never commit `.blend` files, `refs/` or any reference photo, ortho/aerial imagery, LiDAR rasters or point clouds, `.npz`/`.npy`, renders (but the six opening stills, `viewer/poster-*.webp`), exports or secrets. Run `python3 tools/ci/repo_guard.py` before pushing.
3. All changes go through a PR into `main`. The `lint`, `viewer` and `repo-guard` checks must pass and conversations must be resolved. Opening a PR does not authorize merging it.
4. Before a visual PR, render the same view before and after and attach both.
5. Don't refactor `blender/montclair-state/scripts/`; it's a historical record. New helpers go in `blender/` or `tools/`.
6. Viewer: no build step, no CDN, no bundler. Regenerate `models/` with `tools/web-export/`; don't hand-edit tiles. One campus, one scene: no scene switch.

## Viewer index

Contract and review checklist: [docs/VIEWER.md](docs/VIEWER.md). Run `node --test` before a viewer PR. CI runs the browser check `node tools/viewer-test/smoke.mjs` in the `viewer-smoke` job.

| File | What it does |
|---|---|
| `app.js` | Entry. Renderer, the shared `app` object, frame loop (draws on demand), modes, sun |
| `look.js` | Sky, sun, shadows, textures, paint, culling, adaptive resolution, quality levels |
| `viewer/world.js` | Streams tiles from `models/main/manifest.json`, swaps far versions; collision (BVH on demand), ray casts |
| `viewer/scenery.js`, `trees.js` | Which tree stands where and what draws of it (grown mesh near, card far), land cover, grass tufts near the camera. The cards' pictures (`viewer/treecards*`) are baked by `tools/treebake/bake.mjs` |
| `viewer/growntrees.js`, `tree-grow-math.js`, `crown-math.js`, `leaf-math.js`, `leaves.js` | The campus's trees, grown in the page after the first view: each species' wood, its leaves or needles, their light and sway, and the same trees bare in snow (docs/VIEWER.md "Trees and shrubs") |
| `viewer/trees-find.js`, `treecards.js`, `treelod-math.js` | The trees out of a tile's file as records (place, kind, height, width); their cards with the light on them; where mesh and card change over |
| `viewer/season-math.js` | Pure. The trees and the woods beyond by the day that is shown; the panel, `?season=0` and a link give summer trees |
| `viewer/shrubs.js` | The leaves on the shrubs and hedges of the tiles, near the eye |
| `viewer/plants.js`, `plant-math.js` | Bed plants by distance: whole, two lighter versions made in the browser, none |
| `viewer/skyline.js`, `skyline-math.js`, `skyline-glsl.js` | New York on the horizon (`models/main/skyline.glb`) and the plain before it (`models/main/plain.glb`): real towers, halls and masts, rows of houses and trees; lit windows, crowns, street lamps and red lights after dark; one draw for each file by day, two at night (three for the plain), uniforms only |
| `viewer/player.js` | Fly and walk movement and collision; a walker wedged 2 s goes back to its last open spot (`unstick-math.js`) |
| `viewer/doors.js` | Entrance doors (`DOOR_*` leaves from the build) that open for the walker in walk mode |
| `viewer/clocks.js` | The clocks on the towers: hands (`CLOCK_*` nodes from the build) that show the time of the campus |
| `viewer/follow.js` | Follow me: phone GPS and compass drive walk mode (position never leaves the device) |
| `viewer/sensorlog.js` | With `?sensors=1`, Follow me's raw compass and GPS values in memory, saved by the user as a JSON file on the device (#271) |
| `viewer/input.js` | Keyboard, pointer lock, touch sticks, gamepad |
| `viewer/clock.js`, `viewer/weather-now.js` | The campus as it is now: the clock's sun, and the weather from the National Weather Service's newest report (api.weather.gov, the one other host the viewer may ask); `?live=0` turns both off, for checks and stills |
| `viewer/weather.js` | The weather: seven kinds, eased from one to the next, what the ground keeps of it, when to draw (`app.weather`) |
| `viewer/weather-math.js`, `viewer/weather-glsl.js` | Pure: the weathers as numbers, their light, ground and storm; the shader text `look.js` joins into three's chunks once |
| `viewer/precip.js`, `viewer/weather-sound.js` | Falling rain, snow and splashes; rain and thunder made in the browser; each loaded with the first weather that needs it |
| `viewer/lamp-math.js`, `viewer/lamp-glsl.js`, `viewer/window-math.js` | The night: which glass is a lamp and one map of the light all lamps throw; the shader text that lights every material from it; which panes are one room and which rooms are lit |
| `viewer/camera.js`, `viewer/tour.js`, `viewer/view-owner.js` | Eased camera moves; guided tour; the one owner of the view (tour, measure, film, follow me) |
| `viewer/hud.js`, `viewer/labels.js` | Compass, scale bar, position readout, minimap; place labels |
| `viewer/measure.js` | Measuring tool |
| `viewer/cinema.js`, `viewer/film-shots.js` | Film: the idle screensaver; the player, and its shots and programmes as plain data (plan in `cinema-math.js`) |
| `viewer/finds.js`, `finds.json`, `finds-moments.js`, `finds-art.js` | Things worth finding on a walk: sourced plaques at real places in walk mode, a moment made for seven of them (bell, piano, footsteps, field lights and crowd, rink, hawk, the next train by the real timetable), Secret Totem and the painted rocks, a field notebook kept on the device; loaded after the campus |
| `viewer/trains.js`, `trains-math.js` (pure), `train-model.js`, `tracks.json` | NJ Transit trains on the campus's railway by the real weekday timetable (`finds.json`) and Montclair's clock, with "Watch" in the panel; the track lines come from `tools/places/build_tracks.py`; `?trainclock=` and `?train=now` test it |
| `viewer/route.js`, `viewer/nav.js` | Walking directions to a place's entrance over `paths.json`, and on inside to a room over `indoor.json`; the navigation HUD (route ribbon, arrow, next turn or floor change, arrival) |
| `viewer/ui.js` | Panel, search, sunlight controls, shortcuts, share link, photo |
| `sw.js`, `viewer/offline.js` | Offline cache: app shell per version, model files up to a budget; registered after the first view; each later start asks for a new version before it loads the campus |
| `viewer/geo.js`, `sun.js`, `schedule.js`, `permalink.js`, `places.js`, `cat.js`, `tone.js`, `texshare.js`, `*-math.js` (`rooms`, `pose`, `flight`, `shot`, ...) | Pure logic, unit tested in `tests/` |
| `viewer/rooms.json` | Room numbers and interior volumes, built in the site build by `tools/places/build_rooms.py` from `blender/scripted/<area>/interior.json`; not committed |
| `viewer/indoor.json` | The walking graph inside each building with rooms (doors, corridors, stairs, lifts), built in the site build by `tools/places/build_indoor.py` from the same plans; not committed |
| `viewer/places.json` | Place names from OpenStreetMap, built by `tools/places/build_places.py` |
| `viewer/paths.json` | Walkable path graph (OSM) with slopes (3DEP) and building entrances, built by `tools/places/build_paths.py` |
| `tools/viewer-test/poster.mjs`, `viewer/poster-*.webp` | The opening posters: six stills of the settled opening view with the trees of summer, autumn and winter, wide and tall, rendered from a built site. The only renders in git (AGENTS.md rule 9); render them anew when the opening view looks different |
| `viewer/paths-blocked.json` | The path edges a walker cannot follow on the model (a bank, a gap), which no route takes; written by `tools/viewer-test/routecheck.mjs` |

## Scripted builds index

`blender/scripted/` builds whole areas from plan files, one folder per area (`southwest/`, `west/`, `northeast/`, `stadium/`, `village/`, `overlook/`, `webster/`, `lot60/`, `core/`, `normal/`, `descent/` (Yogi Berra Drive's descent to Valley Road), `stonebohn/` (the ground round Stone Hall and Bohn Hall with the piece of Stone Street between `quads` and `webster`; in tiles of its own, claims `core`'s and `webster`'s ground there), `quadplaza/` (the Student Center Quad: two brick levels and the broad steps between them; tiles of its own, claims a strip of `core`'s ground), `scterrace/` (the Student Center's west terrace and the walks north of it; the same way, claims the edge of `webster`), `studentcourt/` (the ground round the Student Center and its Annex up to their walls: the court before the front door, the sunken walks, the dock, Quad Road before the Annex; the same way, builds after `quads`, `quadplaza` and `scterrace`), `quads/` (the quads and greens at the heart of the campus, one plan file per section: Science Quad, University Promenade to Morehead Hall, Alumni Green, Kasser plaza and amphitheatre, the ground round Cole Hall, Chapin Hall's quad, and north and west of them Dickson Hall, the library's lawns, University Hall, Calcia Hall's quad, Pittser Field, the loop road and lots, College Avenue's south end; the same way, claims the ground of `core`, `west` and `southwest` there), `collegeave/` (College Avenue from Carlisle Road to the crosswalk behind Red Hawk Deck, with Lot 33; the same way, claims `west`'s ground there), `ponds/` (the two ponds west of Lot 45), `blanton/` (the ground round and under Blanton Hall; builds after `webster` and `northeast`, `build_after`), `tvtower/` (the TV Tower block west of the railway; builds after `village`, added with `neighbours_keep_cuts`), `streets/` (the public streets as one road network from `network.json`: Valley Road from Normal Avenue to the descent and the junction whole; in tiles of its own, `own_tiles`, and claims `normal`'s ground there), `interchange/` (Valley Road north of the descent and the US 46 interchange with its bridges, the same way), and folders with no ground of their own: one building or work each (`ccom/`, the College of Communication and Media; `kassertheater/`, the Alexander Kasser Theater from outside; `redhawkdeck/`, the parking deck beside the theatre; `panzercenter/`, Panzer Athletic Center from outside; `moreheadhall/`, Morehead Hall from outside; `dicksonhall/`, Dickson Hall from outside; `calciahall/`, Calcia Hall from outside; `finleyhall/`, Finley Hall from outside; `dropincenter/`, the Health Drop-In Center; `richardsonhall/`, Richardson Hall from outside; `partridgehall/`, Partridge Hall from outside; `schmitthall/`, Schmitt Hall with its bridge to the Center for Computing and Information Science from outside; `freemanhall/`, Freeman Hall with its dining hall from outside; `lifehall/`, Life Hall with Memorial Auditorium from outside; `spraguelibrary/`, Harry A. Sprague Library with the cafe in its court; `bohnhall/`, Bohn Hall from outside; `stonehall/`, Stone Hall from outside; `studentcenter/`, the Student Center from outside; `studentcenterannex/`, its Annex with the glass canopy from outside; `russhall/`, Russ Hall with its west annex from outside; `chapinhall/`, Chapin Hall with the Cali School of Music and the Leshowitz Recital Hall from outside; `kasseraccess/`, its terrace with the stair and the ramp; `blantonexterior/`; `coleexterior/`, Cole Hall from outside; `streetcrossing/`, George Segal's figures; `redhawk/`, the Red Hawk bronze; `railbridge/`, the road bridge over the railway; `clocks/`, the tower clocks: dials and hands that turn, in tiles of their own), `green/`, the plaza of the Alumni Green as the main model drew it, supersede volumes only (`ccomrail/`, `ccomdoor/`, `felrecess/`, `ccomeast/`, `plazawear/`), and interiors only, with an `interior.json` and no `footprint.json` (`colehall/`, `recreationcenter/`, `universityhall/`, `samsplace/`); `closed.json` keeps the plans of closed buildings out of the build and the room list); its [README](blender/scripted/README.md) has the plan format and the run steps. Run `python3 tools/ci/py_tests.py` before a PR that touches it.

| File | What it does |
|---|---|
| `blender/scripted/<area>/*.json` | The digitised plan per zone: surfaces, curbs, markings, points; `footprint.json` also holds the supersede rules |
| `geom.py`, `layout.py` | Pure plan geometry (true-arc corners) and the layout shared by paint and ground |
| `terrain.py`, `ground.py`, `paint.py` | Heights (paving graded, soft ground from LiDAR, level water); one seamless ground mesh; paint sheets for road lines, stalls and the football field |
| `network.py` | The road areas' plans (`streets`, `interchange`) from their `network.json`: one carriageway from the streets' ribbons, curb returns where they meet, curbs, walks, paint (pure, tested) |
| `grades.py`, `roadworks.py` | Roads over roads (`interchange`): the ground at each road's own height, retaining walls, and bridges (girders, abutments, piers), barriers and raised paint |
| `seam.py`, `supersede.py` | Edges two areas share: the same vertices and heights in both meshes; the rules that cut other sources' ground out of each footprint (`OVERLAP` reaches 0.6 m into a neighbour) |
| `gaps.py` | The 0.1 m between two areas with tiles of their own: the area that names the neighbour (`closes_gap_to`) cuts the older ground out of it and lets its own ground reach under the neighbour's edge (pure, tested) |
| `stand.py`, `seating.py`, `fixtures.py`, `place.py` | Grandstands (aluminium kit, solid concrete bowl; `seating.py`: planks measured row by row, with aisles, guards and a press box) and fixtures, and where the plan puts them |
| `furniture.py`, `details.py`, `plants.py`, `leafcard.py` | What stands on the campus grounds (walk lamps, bollards, festoon lights, strap benches, directories, blue-light phones, flagpoles, café tables), the small details (railings, planters, equipment boxes, covers, signs, hydrants, pipes, shelters) and the bed plants (evergreen, red-leaved, conifer, juniper, grasses; own colours and flowers) with the twig pictures on their cards |
| `marks.py` | Shapes of lane arrows, crosswalks and pavement words as paint outlines (pure, tested) |
| `panelrail.py` | The Kasser Theater's panel rail along a path, level or on a slope (pure, tested) |
| `rocks.py` | Field stones and boulders, each its own shape from its place (pure, tested) |
| `letters.py` | Capitals drawn as strokes, for lettering set into paving or fixed to a wall (pure, tested) |
| `court_steps.py` | Broad steps between two levels of a plaza, and the levels as height fields (pure, tested) |
| `arcade.py` | Walls with round arches between piers, along an arc or a line, and a pavilion of four of them (pure, tested) |
| `facade/*.py` | Shapes for the outsides of buildings with a builder of their own: lines and arcs in plan, walls with arches and windows, closed shells, tiled roofs, eaves, pipes (pure, tested; the checks for closed faces are in `tests/py/solids.py`) |
| `massing.py`, `building.py` | Buildings from measured parts: roof shapes (pure, tested), walls, windows, deck levels, roof wells, ramp bays, paint on a deck roof |
| `clocks/dial.py`, `clocks/model.py` | Dials and hands of the tower clocks as flat shapes (pure, tested), and the build of each hand as an object of its own |
| `rooms.py`, `interior.py` | Interiors from floor plans: partitions with door openings, slabs, ceilings, room numbers (pure part tested) |
| `adopt.py` | Carries named objects over from the release `.blend` (checked by sha256), optionally moved and corrected by a fix function under `blender/` |
| `build.py` | Entry point, run inside Blender |
| `tools/places/build_rooms.py`, `build_indoor.py` | `viewer/rooms.json` and `viewer/indoor.json` from the interior plans, the tiles and the door index (`models/main/doors`); `site.sh` runs them |
| `tools/web-export/doors_index.py`, `doors_glb.py` | One record per entrance door (position, facing, width, step-free, interior plan) from a tile's `DOOR_*` leaves and doorway cuts: `models/main/doors/<tile>.json`, merged into `viewer/doors.json` by `site.sh`; `doors_glb.py` writes a committed tile's list from its node extras |
| `tools/evidence/` | `fetch.py` (ortho, LiDAR, OSM; `scan` gets the dense 2023 LiDAR of the campus with its brightness picture), `overlay.py` (gridded sheets, plan overlay), `windows.py` (a rough interior's windows from the published tiles' glass, and each side's wall from a probe of the shell), `dump_tiles.mjs` and `plan.py` (plan of the published tiles), `trees.py` (tree points from the LiDAR canopy), `ground_check.py` (holes, steps and sunk ground in the published tiles' top ground, against the LiDAR) |
| `tools/web-export/supersede.mjs`, `claim.mjs`, `cut.mjs`, `volume.mjs`, `glbcut.mjs` | Take other sources' ground out of each area's footprint, cut exactly at the outline; a claimant's footprint out of the claimed areas' `sw_` ground; take a building out of the other sources' tiles by a ring |
| `tools/web-export/rooms_cut.mjs` | In the site build, the other sources' ground (`blender/scripted/ground_patterns.json`) out of every interior's rooms (`viewer/rooms.json`) |
| `tools/web-export/join_walks.mjs`, `walks.mjs` | In the site build, one walking surface: where two sources' walks stop short of each other, stand sideways or a step apart, or keep only their rims, one strip in the walk's own material joins them; leftovers of the old OSM walks and paving hidden by other paving go. Roads, stairs, walls and drops are listed, not bridged. `walk_strips.json` holds the strips set by hand where those rules do not reach: ragged edges and old rims along a good walk |
| `tools/web-export/raise_ground.mjs`, `raise.mjs`, `raise_ground.json` | In the site build, lawns modelled lower than the real ground come up to it: the soft ground inside each listed ring goes, and one lawn sheet stretched between the heights the ring meets takes its place; `paving` lays concrete instead (a sunk plaza, a walk that was not modelled), `clears` drops the old walks that sank with it, `walled` is for a ring inside walls. Find such places with `tools/evidence/ground_check.py --lidar` |
| `tools/web-export/road_gaps.mjs`, `gaps.mjs` | In the site build, a slit of lawn up to 0.6 m wide between two road surfaces (two sources, or two sheets of one lot) is filled with asphalt; a step, a curb or a wider verge stays |
| `tools/web-export/pave_ground.mjs`, `pave.mjs`, `pave_cut.mjs` | In the site build, soft ground (lawn, beds, terrain, skirt) that stands a little over any tile's paving (terrain up to 2 m) goes under it, split where needed and cut exactly at the paving's outline, and terrain beside it comes down to a 1 in 2 bank; a first pass does the same to the scripted ground's paving (`SW_ground_`, graded on the LiDAR; not its asphalt) over the other sources' paving; other paving never moves |
| `tools/web-export/ground_edges.mjs`, `edges.mjs` | In the site build, an open edge of soft ground with lower ground beside it, or none, gets a face down from it in its own material, so the step reads as a bank; a step of 0.3 m or less down to lawn gets a 1 in 4 slope of lawn instead (a design choice, UNVERIFIED) |
| `tools/web-export/buried.mjs` | In the site build, ground that paving of its own tile hides whole goes, and so do meshes that no node draws any more |
| `tools/web-export/sweep.mjs`, `sweep_geom.mjs` | Sweeps a built site's `models/main` for the geometry clashes of #295, one detector per class (ground over paving, edges over ground, bed humps, dark shapes on the ground, bare branches, parts that meet nothing, roofs past their walls, glass into empty shells, trees under a roof, grass tufts through see-through paving, trenches beside paving), and writes each finding with its tile, object, place and owner to a JSON file |
| `tools/web-export/tree_walls.mjs` | Lists trees with more than 2 % of their bark and leaves inside a building and fails when there is one (#243); the `viewer-smoke` job runs it on `models/main` |
| `tools/web-export/compact.mjs`, `tree_instance.mjs`, `pack.mjs`, `share_tex.mjs`, `tex.mjs` | Drop unused vertex data and all-white vertex colours, and pack instance rotations; make small tree groups instances; store each repeated image once under `models/main/tex/` |
| `tools/web-export/leaves.mjs` | In the site build, each tile's shrub leaf cards (instanced `ShrubLeafCard` batches) in a file of their own, `leaves_<tile>.glb`, marked `late` in the manifest: it follows its square and the viewer takes it after every other wanted tile |
| `tools/web-export/share_geo.mjs`, `geoshare.mjs`, `inst_filter.mjs` | Store geometry that several files carry byte for byte (the tree meshes) once under `models/main/geo/`; instance transforms through meshopt's exponential and quaternion filters, every vertex within 1 mm |
| `tools/teaser/` | The teaser film: storyboard, frame capture from the viewer, 3D titles, grade, sound mix. Film, frames and audio stay outside the repository |
| `tools/skyline/` | New York on the horizon and the plain before it, from open data into `models/main/skyline.glb` and `plain.glb` (docs/VIEWER.md "Skyline" and "The plain before the city"): `fetch.py` (into a folder outside the repository), `terraces.py` (setbacks from the LiDAR), `roofs.py` (roofs and tree heights of New Jersey's side from the LiDAR), `plain.py` (its buildings, rows of houses and trees), `build.py` (both files: faces, order of drawing, lamps), `known.json` (heights to check by), `towers.json` (corrections by hand, each with its source), `check.py` (places and heights of the known towers) |
| `tools/web-export/skyline_pack.mjs`, `plain_lite.mjs`, `plainlite.mjs` | Packs what `tools/skyline/build.py` wrote, without changing the order of its triangles; in the site build, the lite profile's third of the plain |
| `tools/web-export/farlite.mjs` | In the site build, one in four of the town's trees, wider, for the lite profile (`models/main/lite/far_trees.bin`) |
| `tools/web-export/farcut.mjs`, `farcut_rules.mjs`, `skirt.mjs`, `skirt_dem.py`, `skirt_ground.mjs`, `drop_zero.mjs`, `skirt_lite.mjs`, `terrain_lite.mjs`, `terrain_zones.mjs`, `ground_far.mjs` | Far field: the main model's own buildings past 10 km out, where the skyline stands, and its boxes for houses past the campus square, where the plain stands, a lighter far ground, the skirt re-heighted from the 1 m LiDAR (graded roads and paths) where it is the campus's only ground, empty triangles dropped; in the site build, the lite profile's skirt and campus terrain (thinned by distance from the paths) and the far houses and trees stood on the skirts |
| `tools/web-export/streetmap.py` | The streets past campus as a map of distances to their edges (`models/main/streetmap.webp`), without the streets the model draws itself; run by hand from OpenStreetMap lines and a dump of the published tiles |
| `tools/web-export/tree_points.mjs`, `treepoints.mjs` | Stand-ins for each tile's instanced trees, written into its far version, so a tile not in memory (lite profile) still shows its trees |
| `tools/web-export/lamps.mjs` | In the site build, one list of every lamp head and bulb of the campus (`viewer/lamp-math.js` `lampsOf`) for the manifest, so that the lamps of tiles not in memory shine after dark too |

## Git identity

```sh
git config user.name "Joe Amditis"
git config user.email "6799804+jamditis@users.noreply.github.com"
```

`.claude/settings.json` blanks commit and PR attribution so sessions don't add AI trailers. No `Co-authored-by` trailers of any kind.
