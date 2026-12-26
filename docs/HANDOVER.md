# Handover: going on with this work

For the next person or agent. It says where the work stands, how one round of it goes, and which small faults are known.
Rules are in [AGENTS.md](../AGENTS.md); every file has a row in [CLAUDE.md](../CLAUDE.md); larger plans are in
[ROADMAP.md](ROADMAP.md). Change this file in the pull request that changes the state.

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
- Hairline cracks, dark dots one pixel wide, where one area's paving was cut out of another's, for example Lot 46 at (308, 1262 to 1285):
  both sides have the same height, but not the same points along the edge. A pass in the site build that puts each side's points into the other's
  edge would close them. Beside it, about (308, 1262), a soft dark spot 2 m long.
- Stone Street's crossing stops at the outline with Blanton Hall's ground; it goes on along (139.8, 499.0) to (141.3, 514.2), 2.35 m wide. The
  crossing at the garage (16 to 30, 524 to 529) lies about 1.3 m too far north. Lot 25 lacks the stall line (-265.8, 331.2) to (-259.2, 333.6).
- Yogi Berra Drive's west walk reaches about 11 % on its first 2 m; no scan is newer than the walk.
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
