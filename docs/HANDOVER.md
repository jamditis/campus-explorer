# Handover: going on with this work

For the next person or agent. It says where the work stands, how one round of it goes, and which small faults are known.
Rules are in [AGENTS.md](../AGENTS.md); every file has a row in one of the indexes that AGENTS.md lists; larger plans are in
[ROADMAP.md](ROADMAP.md). Change this file in the pull request that changes the state.

## Now: Bloomfield (31 December 2026)

The maintainer asked for the university's Bloomfield campus, with the town center and both stations (Bloomfield, Glen
Ridge), later the whole town. The choices, the design and the six steps are in [`tasks/todo.md`](../tasks/todo.md), first
part. It is merged: [#741](https://github.com/jamditis/campus-explorer/pull/741) the town, its model and the ways in,
[#742](https://github.com/jamditis/campus-explorer/pull/742) the trains of the day, the train ride and the map.

The maintainer wants the town tile by tile and building by building as like the real one as the Montclair campus. The night
of 29 December brought it there in "trains": source branches of several workers merged on one branch, the tiles built once,
one pull request ([#759](https://github.com/jamditis/campus-explorer/pull/759),
[#760](https://github.com/jamditis/campus-explorer/pull/760), [#761](https://github.com/jamditis/campus-explorer/pull/761),
[#762](https://github.com/jamditis/campus-explorer/pull/762), [#763](https://github.com/jamditis/campus-explorer/pull/763),
[#764](https://github.com/jamditis/campus-explorer/pull/764), [#765](https://github.com/jamditis/campus-explorer/pull/765),
[#767](https://github.com/jamditis/campus-explorer/pull/767), [#769](https://github.com/jamditis/campus-explorer/pull/769),
[#776](https://github.com/jamditis/campus-explorer/pull/776), [#784](https://github.com/jamditis/campus-explorer/pull/784), [#793](https://github.com/jamditis/campus-explorer/pull/793), [#797](https://github.com/jamditis/campus-explorer/pull/797)), and it goes on: train 14 is the last one described here. Only the one who runs the train commits `models/bloomfield/` and
`viewer/bloomfield.json`: they collide in every merge. How a train runs: merge the source branches one by one (`viewer-test/poses/bloomfield.json` takes the lines of
both sides), build and pack once, run all tests, take the same views before and after, open the pull request on `main`.

**Where things are:**

- The town kit [`tools/town/`](../tools/town/README.md).
- The plan of the town: `tools/town/bloomfield/` (`place.json`, `own.py`, `looks.json` with 36 known buildings and their
  sources, `far.json`, `plan.json`), and by hand the towers, columns and stations (`landmarks.py`,
  `station.py`, `glenridge.py`) and the railway (`rails.py`).
- Buildings by hand: `tools/town/bloomfield/hand/`, one module each (`ID` or `IDS`, `build(m, p)`, and if needed
  `footprint()`, `plaza()`, `green()`). They cannot import one another; what they share is one folder up (`houseparts.py`,
  `greenkit.py`, `openings.py`). Buildings that a table describes: `looks/<x>_<y>.json`, a file for each square of 160 m.
  What a source does not show is built inside `m.inferred()`, which puts UNVERIFIED into its name.
- Pictures: `tools/viewer-test/poses/bloomfield.json`. In a walking view all heights are counted from the ground.
- The viewer: `viewer/away.js` (another place in the campus's scene), `viewer/bloomfield.js`, `viewer/town-trains.js`,
  `viewer/ride.js`. The model is in `models/bloomfield/`.

**Not done, in this order:**

1. **The campus, building by building.** The maintainer wants Bloomfield refined as Montclair was, over weeks. The sources of
   each building are in `looks.json` (`src`).
   - By hand: the Center for Technology and Creativity (`techcenter.py`), the Westminster Arts Center (`westminster.py`; its doors, turret, porch and tower: `theatre.py`),
     Clee Hall and Schweitzer Hall (`halls.py`: the courts from the university's photographs, the street sides guesses),
     the Center for Student Success at Schweitzer's west end with its way through (`successcenter.py`),
     225 Liberty Hall (`hall225.py`: its east side and its front to Liberty Street from photographs, the others guesses),
     Talbott Hall (`talbott.py`: its front from a photograph, the other sides guesses), College Hall and the library
     (`collegehall.py`, `library.py`: their fronts from photographs, the other sides guesses) and the gymnasium (`gymnasium.py`:
     its street side as seen by eye in street-level imagery). Sizes are from the scan. Bushes, beds, benches,
     tables and lamps: `garden.py`. Franklin Street Residence Hall (`hand/franklin41.py`:
     both streets from the architect's elevations and photographs, walls and roofs from the scan), St. John's Lutheran Church beside Clee Hall
     (`stjohns.py`; its front is from a photograph), Seibert Hall with the bell and its quad porch (`seibertquad.py`), Knox Hall,
     1 Park Place with the college's sign, 23 Park Place with its court, 12, 19, 21, 23 and 25 Austin Place (`hand/seibert.py`,
     `knox.py`, `park1.py`, `park23.py`, `austin.py`, `austin12.py`, `austin21.py`, `austin25.py`),
     61, 68, 73 and 74 Oakland Avenue, 53, 59 and 61 Fremont Street, 185 and 229 Liberty Street
     (`hand/oakland61.py` and so on; `woodhouse.py` has what such houses share), Voorhees, Jarvie and Richards Halls (`hand/voorhees.py`,
     `jarvie.py`, `richards.py`:
     the sides that photographs show; the others are guesses). Parts for more such houses (walls
     with arched windows and shutters, porches, steps, round roofs): `houseparts.py`. The other churches: `landmarks.py`.
   - Walks, lawns and brick fields round the halls are read from the aerial (`grounds.py`); the planted banks before Talbott
     Hall are from the scan (`T_BANKS` in `quad.py`, `talbott.py`).
   - Toney's Brook and two pools stand in `water.json` (`brook.py`); that its banks are walls is measured, the concrete is a guess. So is the
     form of the footbridge east of Glen Ridge station. The scan leaves out Montgomery Street's bridge over the Parkway:
     `parkway.py` has its place from the map and its height from both ends of the street (UNVERIFIED).
   - Town center, by hand: the Church on the Green, the library of 1927, Park United Methodist Church, Sacred Heart with its
     schools, town hall, post office, fire headquarters, the green with its monuments, 98 to 112 Broad Street, 11 to 57 Park Place.
   - Squares: all 72 have had their round, see "The squares of Bloomfield" below. The 10 buildings without a look have the
     usual one of their year and kind (`years.json`), all UNVERIFIED.
   - Sources that may be used: drawings of the Historic American Buildings Survey, photographs of the National Register
     nominations, Wikimedia Commons, the 2020 aerial, the 2023 scan. Street-level imagery is looked at, never copied.
   - Next on the campus, in this order: the gymnasium, once a
     photograph turns up (none is public); joints in the walks and the green picnic tables of the quad; thin dark slivers at
     lawn corners near Franklin Street; the houses 1288467561, 1288467562 and 1288467563 on Spruce Street, 164 Liberty Street
     (786603386) and the student affairs house (786603388), which no photograph shows for certain. The college's bell stands
     once, before Seibert Hall (`hand/seibert.py`).
   - The streets: lamps, benches, signs, cars, poles, bushes and fences stand by rule (`tools/town/props.py`,
     `bloomfield/streetscape.py`); the models are the [street kit](../tools/kit/README.md)'s, which says how to add one.
     Lamps, signals, hydrants, shelters and crossings of the main streets follow photographs of 2018 and 2019 (`streetscape.py`).
     The park at State Street and the tall sign are drawn by hand (`streetpark.py`), so are the brick paving and the curved
     walls at Six Points (`sixpoints.py`). Lane lines, stop lines, arrows, hatched medians and the islands before the
     college are read from the aerial (`streetlines.py`). Stop and yield signs stand only at the corners of `signs.json`,
     which somebody saw in the street; no rule adds one. Two of them find no spot at the curb: Municipal Plaza (31, -538) and
     the left sign at (-202, -316). The flashing lights of three crossings and of the one before Glen Ridge station are lit but
     do not flash (`BEACONS` and `SEEN` in `streetscape.py`).
   - Nothing upright stands in the roadway: `Props.in_the_road` (`tools/town/props.py`) compares each prop and tree with the
     ground as it is drawn, after the modules by hand, and the build of Bloomfield ends with an error when there is one. It does
     not see what a module draws as faces of its own.
   - Curbs go down to the road at drives and crossings (`tools/town/dips.py`), and drains lie flat in the gutter.
   - Bushes and cones that a module draws wear leaves in the colour they are given (`garden.leafy`, `viewer/cat.js` `ownGreen`).
     A fir with boughs to the ground is a tree of the viewer (`garden.conifer`, kind `BlueSpruce` or `NorwaySpruce`).
   - Words stay on their boards: the build of Bloomfield fits them (`tools/town/boards.py`) and stops when one has no room, with its text and place.
   - Words are flat: the site build draws the letters of both places from one sheet (`tools/web-export/flat_words.mjs`). Letters that
     are metal or boxes in reality say so where they are written: `raised=` in Bloomfield, `RAISED` in the campus building's materials.
   - Closed bodies look outside: `tools/town/outward.py` finds those whose faces point into them, and the build of Bloomfield ends
     with an error when there is one. It does not judge a shape that is open somewhere.
   - Private drives are straight strips from the curb to the garage (`tools/town/strips.py`), and each front door gets a walk.
     Ground whose kind the survey does not know takes the kind of its neighbor (`paving.fill`): it was asphalt round most houses.
     Courts of shops, churches and filling stations stay paved. A named tree does not stand in paving: the build moves it, or
     leaves it out and says so ("no lawn for a ...").
   - CI checks the packed town for doubled buildings (`town_clash.mjs`) and for faces in one plane (`oneplane.mjs`).
   - Plain walls of over 24 m2 get the usual look of a free side wall (`tools/town/sidewalls.py`), and bare flat roofs get vents,
     hatches and units (`tools/town/rooftops.py`), all UNVERIFIED. A photograph is better: when one shows a side, put its
     windows in the look, or `plain` when it has none. Open: the city hall's west side and back (`cityhall.py`).
   - Nothing hangs in the air: `tools/town/loose.py` looks for parts that touch nothing that stands on the ground, and the
     build of Bloomfield ends with an error when there is one.
     Open: the kind of lamp inside the green (UNVERIFIED), the poles' small solar panels, blue Atlas cedars and Norway maples
     (`viewer/tree-grow-math.js` cannot grow them), the shields of County Routes 506 and 509, the kit on Montclair's campus.
2. The rest of the town: a larger `box` in `place.json`, and more squares.

**The squares of Bloomfield** (31 December 2026, train 14). A square is 160 m wide; `x_y` begins at x * 160 metres east and y * 160
metres north of the plan's origin. A cell says how many buildings have a look or a module by hand, of how many. North is up.

| y \ x | -5 | -4 | -3 | -2 | -1 | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|---|---|---|---|
| **3** | 2/2 | 5/5 | 15/16 | 7/7 | 11/11 | 15/15 | 18/18 | 24/24 | 5/5 |
| **2** | 6/6 | 7/7 | 9/9 | 61/61 | 22/24 | 21/21 | 23/23 | 41/41 | 7/7 |
| **1** | 9/9 | 18/18 | 13/13 | 21/21 | 21/22 | 10/11 | 32/32 | 37/37 | 1/1 |
| **0** | 16/17 | 28/29 | 18/18 | 18/18 | 35/36 | 9/11 | 28/28 | 46/46 | 4/4 |
| **-1** | 14/14 | 37/37 | 37/37 | 26/27 | 10/10 | 10/10 | 23/24 | 25/25 | 5/5 |
| **-2** | 15/16 | 37/37 | 38/38 | 8/8 | 24/24 | 17/17 | 26/26 | 28/28 | 13/13 |
| **-3** | 23/23 | 33/33 | 40/40 | 7/7 | 23/23 | 18/18 | 36/36 | 23/23 | 15/15 |
| **-4** | 7/8 | 24/24 | 15/15 | 1/1 | 11/11 | 2/2 | 6/6 | 5/5 | 9/9 |

Of 1,368 buildings 1,354 have a look or a module. The 1,272 looks in `looks/`: 56 are UNVERIFIED throughout (the usual look
of their year and kind, with roof, size and height from the scan and the aerial), 1,055 in part, 161 not at all. The other
houses are in modules. A photograph or somebody who stood there backs 1,164 looks; for many more only the roof's colour is
known, from the aerial. Most others that are known in part rest on the nominations of 1977 and 1978-80 and on the state's
survey, which describe a house in words. So most houses have not been compared with the real ones yet.

**Second round, square by square** (since train 14). A worker corrects a square from the notes, draws it, looks at it, and
somebody who did not build it compares each building with its evidence. All 72
squares are done. The kit draws gutters, downspouts and chimney caps on each house by rule
(`tools/town/roofparts.py`, UNVERIFIED). They are 116,000 triangles and lie in a second file of each square
(`Mesh.nearby`, `bloomfield_near_X_Y.glb`), which only a computer loads. Put other parts of that size there too.

How to go on:

1. Better looks, 5 at a time: `python tools/town/square.py tools/town/bloomfield X_Y --build OUT` lists the buildings of a
   square and writes views of every one. Then a second pair of eyes, with the pictures and the sources, not with the
   builder's opinion.
2. The buildings that are UNVERIFIED throughout, the visitor's route first. What helps most is a photograph of the street or
   a sentence from somebody who stood there. Newer truth wins: seen today, then the photographs of 2018 and 2019, then the records.
3. Known to be wrong or in doubt:
   - s136_393 is the pink house (settled by eye). The low house in the outline of s93_377
     is a guess.
   - Seen by eye but not drawn: s-50_461, a white chimney; evergreens
     at s251_330 and s456_399.
   - 786603413: nobody has seen its street side; it is a guess.
   - s-20_421 and s-19_438 may be exchanged; so may 1289132305 and 1289132307 (the rounded, closed porch).
   - 786603410: the photograph with the dark cornice may show the building beside it.
   - Buildings in done squares that still have no look are those where the plan's number is smaller than the second one in the table.
   - A large building beside s559_33 is not in the plan at all.
   - 229 Liberty Street: on a photograph of October 2024 the hipped roof comes down over the left part of the front; the model has
     it lower and flatter, at the height of the scan (48.15 m).
   - The kit cannot draw: a door with sidelights and a fanlight in one frame, a half-round light over a door, a lantern on a
     roof, pointed dormers, brackets along the slopes of a gable, a sign with two lines of words.
   - Past the edge of the plan the 40 streets that leave the town go on for 400 m as plain roadway, as wide as the town's own, with walks
     for 260 m. The walks, the widths of the streets that do not touch the town, and the windows of the buildings there are UNVERIFIED.
   - The railroad bridge over Broad Street stands 70 m outside the plan as a model of its own (`broadbridge.py`). A visitor sees it from the
     walking limit. Its opening, what is between its girders and its railing are UNVERIFIED.
   - The plan ends at x -720 and y 560. A house that stands across that edge is whole in the plan; the next ones are plain far
     houses, among them two west of s-287_556 that one sees well from the street.
   - Small buildings seen from the air that are not drawn, because no source gives their place well enough: garages north of
     s-526_-205 and behind s-253_385 (a second one), perhaps one at (-704, -70), a shed at (-672, 74), a canopy at the corner beside
     1238417704, a building of two floors near (231, -372) that the scan of 2023 does not have. Those whose place is sure go into
     `sheds` of `place.json`, as six did in train 11 and six in train 15. The place of s484_413 is a guess.
   - Seven of the older `sheds` stand on the aerial of 2020 and not in the scan of 2023, so they may be gone: s-263_-41, s-373_112,
     s-527_-392, s-98_273, s-95_273, s344_-193, s348_-192.
   - 42 outlines stay as they are, because a module draws several houses in them or a look was fitted to them: `joined` in `place.json` names them.
     All others that the scan had joined are houses of their own since train 8.
   - About a dozen doors and as many garages of looks find no room on their wall and are left out. `square.py X_Y --build`
     names them: "no room for a door".
   - Front walks run by rule from each house door to the pavement (`tools/town/frontwalks.py`, their places UNVERIFIED). Of the
     doors without one, 25 have something in the way and 16 have nothing paved within 24 m.
   - Two garages, s-706_-455 and s-651_-340, have no drive. Two small buildings near (-615, 416) and (-602, 412) and a garage near (-658, 31) need a check of their form.
   - Parking deck on Lackawanna Place: whether cars may also drive in by the passage under the BPA PARKING board is open. The plan
     of the flats shows one lane in and two out, and no dated view of the street settles it. So the model has no arrow and no word for
     it there. The deck's ways to Washington Street and Glenwood Avenue are not drawn: the court behind the passage ends at a wall.
   - 1316392820 and 1316392821 are twin blocks with equal colors. The solar panels on the roof of s285_525 are not drawn.
4. A building stands in one file only, and either in a table or in a module: the build stops at the first double. A sign has
   the words that somebody read in the street; where nobody did, the trade that OpenStreetMap has there (`trades.json`), else it
   is blank and worn. A company's name stands in plain capitals and neutral colours, without its mark.
5. What a look calls `unverified` must be a key of a look, else the build stops (`looks.py`, `KEYS`); a sentence for people goes
   into `guesses`. A tree whose kind somebody saw has its name in its row, and `props.species` leaves it.

**To build again:** the commands are in the [kit's README](../tools/town/README.md); the build takes 10 to 15 minutes on a busy machine
with 32 threads and needs no survey. **To make the plan new** (a larger box) the survey is needed, which is never in the repository. Into one folder EV (box
in the campus's frame: x -740 to 580, y -7620 to -6460): `lid/lidar.npz` with `fetch.py scan` (the four squares J6B5, J6B6, J6B9,
J6B10; one connection at a time, the server refuses more), `osm/map1.osm` and `map2.osm`, `st/structures.json` with
`fetch.py structures`, and the aerial with `fetch.py ortho` in four quarters `oa` to `od`. Then
`python tools/town/plan.py tools/town/bloomfield EV` (8 minutes, 3 GB of memory); with `--houses` it makes only the houses
new (80 seconds). The plan of 30 December 2026 has lawns between curb and sidewalk (`verges.py`) and no tree
shadows as asphalt (`cover.py`).

**Also open:** #574 (the Recreation Center's lobby needs a new drawing from photographs); Morehead Hall stays shut inside
until the maintainer says otherwise.

## Where it stands (25 December 2026)

- **Campus sections.** The survey of the core campus against the 2020 aerial gave twelve places. All twelve are built: the
  children's center, the gate streets, the stadium field's surroundings, the railway bed; Valley Road, the building site of the
  old Webster Hall, the bank behind the College, the north entrance; the dorm lots, Yogi Berra Drive, College Avenue at the
  railway bridge, the town with its houses, woods and cemetery. What comes next is a new survey, or the small faults below.
- **Viewer.** Phones and computers draw far squares from detail levels and keep only the near tiles, under a cap in bytes
  ([VIEWER.md](VIEWER.md), "Tiles near the visitor"). When the campus has grown, count the caps again with
  `tools/viewer-test/nearcount.mjs`. Real heat and frame times on phones and laptops were not measured (no graphics chip
  on the build machine), and nobody has tried the change of the laptops in Safari or Firefox.
- **Films.** [`tools/films/README.md`](../tools/films/README.md): four films, each wide and vertical, all finished; what
  is fixed, how to film them again, what is open.

## One round for a section

1. **Look.** `tools/evidence/fetch.py` gets the aerial, the scan and the map; `overlay.py` draws them on a grid. Look at the
   live viewer from the same place. Write down what is wrong, with coordinates, before you draw anything.
2. **Plan.** One folder per area in `blender/scripted/` ([README](../blender/scripted/README.md)): `footprint.json`, one JSON
   file a zone. Straight runs and true arcs. A guess is marked UNVERIFIED in the plan, never in what visitors read.
3. **Build and export.** The README's "Run it". New ground gets tiles of its own (`own_tiles`). Areas that lie side by side
   close the gap between them by one rule (`gaps.py`); two cuts must never take the same strip. When an area's cut changes, its
   old mark goes into `supersede.earlier` of its `footprint.json` when the old cut took no more
   than the new one or a sliver more; otherwise the tiles it cut are exported again. Without the mark the export stops at "done
   with other rules".
4. **Site.** `tools/web-export/site.sh` (25 to 50 minutes). Do not merge or check out in that folder while it runs.
5. **Check**, on a triangle dump of the new tiles (`tools/evidence/dump_tiles.mjs … --no-instances`):
   - `ground_check.py --lidar`, over every area that was built again and not only the new ground: holes, steps, sunk ground; then `gap_check.py … --holes`: which of the holes have nothing over them;
   - `gap_check.py`: slits between areas side by side. Without a dump it reads the plans only, in seconds: run it before an export;
   - `node tools/web-export/tree_walls.mjs`: no tree in a building; `node tools/ci/phone_tiles.mjs SITE`: no tile too heavy;
   - `tools/viewer-test/routecheck.mjs`: every walking route on the new ground. Look at each edge that is new in `viewer/paths-blocked.json`;
   - pictures of the same view before and after, looked at one by one, at eye height too.
6. **Pull request**, one after the other. All Python tests, `node --test`, `ruff` 0.11.13, `repo_guard.py`. Answer every review
   comment. After the merge the site goes live in 25 to 60 minutes.

Things that cost time before:

- An area that is built again needs the laser scan of its whole footprint, not of the corner in work: the build fills in what the scan
  does not have, and a road stood 13 m in the air. The build refuses that now.
- Tiles that did not change must be put back before the commit: an export writes them with other bytes.
- The checks on GitHub have numpy and Pillow only: a test that needs scipy or shapely must skip without them.
- The kernel stops browsers when the memory is full: one browser at a time on 16 GB.
- After the first draw nothing may read a tile's `texture.image` or set `needsUpdate` on it.
- GitHub keeps the built site of a pull request that passed its tests for three days (artifact `site-<head>-<tree>` of the `next` workflow): faster than building it.

## Known small faults

Seen between 23 and 25 December 2026 and not mended; look first whether they are still there. Places are metres east and north
of the model's origin.

**Ground**
- Quad: slit of 2.2 m by 0.2 m at the kerb (-18.5, -78.4); Valley Road's edge, 1.3 m at (92.2, -64.8); hair gap (-9.8, -220.2).
- University Hall's yard, north-west corner (-186.5, 235): white gaps and thin slivers at the wall's foot.
- Old Panzer lot, Normal Avenue south: the asphalt changes colour at x -300.
- Railway: open step of 2.3 m to the south-west lawn (-319.5, 261 to 269); black slivers (-56 to -50, 862 to 870) and (-91.7, 865);
  creased bank (-88 to -75, 838 to 880) and (-75, 890); ballast through the sleepers (-5, 1198); sleepers uneven (-85 to -70, 838 to 875).
- Stairs drawn as a smooth slope: (34.8, -76.2) to (7.3, -65.3), and probably (0.3, 433.4) to (10.3, 461.4).
- Lot 60: a corner of asphalt climbs the cliff at (-253, 1546), from 98 to 112 m.
- The Village: block wall south of y 1046; Clove Road's west edge 0.7 to 1.5 m off (y 614 to 640); the lay-by island 4 m and the lot north of
  Sinatra Hall too far south.
- `edge_heights.json` samples taken inside a building's base jump by more than 0.9 m: quads (-272, -238), (-286, -136), (-276, -150.5), (76, 114),
  (-186.7, 232.3), (-324.7, 24.9); serviceground (-286, -133); speechground (76 to 93, 102 to 129); stationeast (-2.7, 1069).
- Valley Road: the wood on the bank is thinner than in the photographs; a step of 7 to 9 cm at the corner of Normal Avenue. Lot 60: the rock behind it is too
  bare and smooth. The junction by the Village has no stop line and arrows.
- A row of dots one pixel wide at some seams, for example Lot 46 at (309, 1261): the two sides have not the same points along the edge, and the
  face under it (lit as the ground since `ground_normals.mjs`) looks the other way there.
- Stone Street's crossing stops at the outline with Blanton Hall's ground; one bar and a half are missing, (139.8, 499.0) to (139.9, 500.3),
  2.35 m wide. The yard there (`bl yard`) has no paint sheet yet, so it needs an export of `blanton`, not `repaint.mjs`.
- Yogi Berra Drive's west walk twists on its first metres (up to 13 %, under 9 % along its middle), because the older walk that it starts from
  falls 7.5 % across its end; no scan is newer than the walk.
- Railway: the tracks are 5.1 m apart, the aerials show about 4 m; the trains follow them. Rails of the far tile lie on a grid of 8 cm and zigzag from near by.
- Dark slits in the gravel bank right of the track, about (-12, 1155).
- The gravel strip left of the track ends in a hard straight edge at (-75, 877). The sleepers stand 6 to 7 cm over the ballast, so in snow a
  rail near by has a toothed foot.
- Thin dark line at the seam of the business ground and the quads, x -177.4, y 186 to 203. A straight hard border of lawn and leaf litter left of
  the stair below Morehead Hall, near (42, -82).
- Main gates: small dark slabs in the brick (-250, -262), a stray yellow outline on the road. Normal Avenue (-400, -240): raw edges of lawn and
  curb beside the driveway.
- Train station: brown smears on the platform (-7, 1200), lawn under it (-6, 1206), a beige block (5, 1190).
- Pinholes in the phones' far ground (-245 to -230, 918 to 925); a dark flat pointed shape by a house about (-400, 330).
- The far land ends 6.5 km away in the north-east and 20 to 29 km elsewhere: from above the horizon steps down there.

**Buildings**
- Dining hall: open square in the north wall near (-119, -243); the corner near (-100, -268) stands over the asphalt; no parapet in the south-west.
- College of Communication and Media, measured in the 2023 scan (u along the front to the north, v into the hall, from the middle of the
  model's doors): the entrance gable's ridge is at u +2.0, so the doors stand 2.0 m too far south and 0.7 m too far west; the tower is 5.6 to 6 m
  wide, not 7; the main hall's wall was traced along the eave and stands about 0.8 m too far out.
- Kasser Theater: the arches of the arcade are visibly many-sided from near by; white vertical seams at (-195, -55).
- Diner: plain east wall and service steps. Energy plant: tan patch at the wall's foot (-30, 480).
- CarParc Diem: crooked dark lines on the south front (-87, 1019).

**Paths**
- Machuga Heights' portal (214, 736): the step-free way is unknown. Sam's arcade ends in a wall at (194, 733.5).
- Chapin Hall and Russ Hall: the real doors are not in `known_doors.json`; 13 guessed entrances stand in.
- Red Bulls field house: no path within 15 m of its east doors (-265, 164).
- University Police, south door: the path (-353.7, 9.9) to (-355.0, 15.6) is marked steep and is not.

**Trees and plants**
- The boughs of a narrow tree's distance picture are pressed together (95 trees are under 0.45 of their form's width), and the tree changes its shape when the
  mesh takes the picture's place. Better a narrow form of its own.
- The town's houses: about one hip roof in seventy is drawn as a gable of the same heights (`farhouse.py roof_of`, simulated scans).
- Crown cover is still too small south-west and north-west of the campus. Three trees in the tile `sw_t_1_3` stand 6 to 7 m too deep.
- White pines (170, 237), (170, 220) and (157, 124) are up to three times as tall as in the scan.
- Dry grass and red barberry look coarse from near by; `viewer/shrubs.js` shows the better way.
- A cut-off trunk without a crown at (27, -76), beside a red tree with holes in it.
- Snow: grass tufts beside the track at the station stay yellow, one stays green; evergreens at the amphitheater turn into black and white
  squares from (-190, -2, 142); white discs lie round the figures (-175, -83).

**Viewer and tools**
- White walls beside street lamps wash out at night (Red Hawk Deck, south front).
- Stars and the lamps of the plain are points of a fixed size in pixels (`sky.js`, `skyline.js`): on a large screen they are fine and weak.
- A hard line of haze at the horizon behind New York on a clear night after rain, from (-1012, 1058); two grey rectangles over the ridge from
  (-500, -100, 200) toward the north-east.
- `Contact_wire_0` is one mesh of 1.3 km, so its points snap to 8 cm; split it by tile in the export.
- `manifest.py` writes the machine's clock and calls it Eastern time.
- `place.py` ignores a list of leaf colours on a `clump`; `layout.primitives` does not pass `bold` to `paint.py`.
- Rain and snow on a still view draw 30 pictures a second (15 on phones).
