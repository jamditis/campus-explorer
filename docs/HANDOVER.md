# Handover: going on with this work

For the next person or agent. It says where the work stands, how one round of it goes, and which small faults are known.
Rules are in [AGENTS.md](../AGENTS.md); every file has a row in [CLAUDE.md](../CLAUDE.md); larger plans are in
[ROADMAP.md](ROADMAP.md). Change this file in the pull request that changes the state.

## Now: Bloomfield (29 December 2026, in work)

The maintainer asked for the university's Bloomfield campus, with the town center and both stations (Bloomfield, Glen
Ridge), later the whole town. His choices, the design and the six steps are in [`tasks/todo.md`](../tasks/todo.md), first
part. Everything is on the pull request "Bloomfield (in work)". **Do not merge it before the town has been looked at.**

**Done (code, tests pass):**

- The town kit [`tools/town/`](../tools/town/README.md): Newark's generator for any place, with sloping roofs, siding,
  porches, lawns, squares of the map, and the country round it.
- The plan of the town: `tools/town/bloomfield/` (`place.json`, `own.py`, `looks.json` with 35 known buildings and their
  sources, `far.json`; `plan.json` when it is there: see "Next").
- The viewer: `viewer/away.js` (what Newark and another place share), `viewer/bloomfield.js`, the switch
  "Montclair | Bloomfield" in the panel, a button on the start card, an entry in the search.
- Round forms for the known buildings: `tools/town/forms.py` (towers, cones, columns, pillared fronts). Nothing uses it yet.

**Not done, in this order:**

1. `plan.json`, if it is not in the folder. It needs the survey, which is never in the repository. Into one folder EV
   (box in the campus's frame: x -740 to 580, y -7620 to -6460): `lid/lidar.npz` with `fetch.py scan` (the four squares
   J6B5, J6B6, J6B9, J6B10; one connection at a time, the server refuses more), `osm/map1.osm` and `map2.osm`, `st/structures.json`
   with `fetch.py structures`, and the aerial with `fetch.py ortho` in four quarters `oa` to `od`. Then
   `python tools/town/plan.py tools/town/bloomfield EV` (some minutes, 3 GB of memory).
2. Build and pack (the commands are in the kit's README), then look at it from the ground and from above. The files go to
   `models/bloomfield/` and `viewer/bloomfield.json`. The viewer's button fails with a message until they are there.
   Not yet checked in a browser: the button, the way back, and Newark's ride after the move to `away.js`.
3. Look for trees in the roadway and for loose patches of drives in back yards. The rules against both (`beside`, drives
   that must touch a street, in `plan.py`) are new and nobody has seen their result.
4. The known buildings by hand, in `own.py` with `forms.py`: Franklin Street Residence Hall (round corner tower under a wide
   flat disc), Westminster Arts Center (round tower, open belfry, red cone), the Presbyterian church (white belfry and
   spire), Knox Hall (six two-storey columns), Seibert Hall (mansard, iron portico), the public library (four columns).
5. The stations, on tracks from OpenStreetMap (platforms: ways 535108968, 535108970, 533421082, 533421083). Bloomfield:
   raised tracks, concrete building with a drive-through arch, green tile, half-butterfly canopies 386 and 174 feet long.
   Glen Ridge: stone, steep gables, bell-cast eaves over a porch. Then trains and the stop on the ride.
6. Labels, map and search for Bloomfield's own places.
7. Build Newark again with the kit and compare it with `models/newark/newark.glb`: it must look the same.

**Fault that the maintainer showed on 29 December, not fixed:** a brick house on which the roof stands off its gable wall,
so that one sees through between them. The picture shows: a brick gable end with one small window, a blue-green slate roof
(about #4b5d5d at midday), a brick chimney at the ridge, a dormer behind, a low roof of the same slate before it, and a
blue-grey roof on the house behind. The gable's wall starts about 0.9 m in from the corner of the eave, so the
wall's triangle is smaller than the roof's. The house is not found yet: it is not one of the houses on Valley Road
(`valleyhouses`, `valleybank`: their colours do not fit). When it is found, look for the same fault on all gables.

**Also open:** #571 can be closed when #740 is live; #557 and #574 need a look at each place; Morehead Hall stays shut inside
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
- GitHub keeps the built site of every pull request (artifact `smoke-site`): faster than building it.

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
