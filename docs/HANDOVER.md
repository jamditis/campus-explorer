# Handover: going on with this work

For the next person or agent. It says where the work stands, how one round of it goes, and which small faults are known.
Rules are in [AGENTS.md](../AGENTS.md); every file has a row in [CLAUDE.md](../CLAUDE.md); larger plans are in
[ROADMAP.md](ROADMAP.md). Change this file in the pull request that changes the state.

## Where it stands (25 December 2026)

- **Campus sections.** The survey of the core campus against the 2020 aerial gave twelve places. Eight are built: the children's
  center, the gate streets, the stadium field's surroundings, the railway bed; Valley Road, the building site of the old Webster
  Hall, the bank behind the College, the north entrance. Four are left, in work or planned:

  | Place (box in metres) | What was found |
  |---|---|
  | Walks and lots between CarParc Diem, Dinallo Heights and the Recreation Center (14, 440 to 252, 563) | The main walk ends square at (28, 466) and 52 m of lawn follow; it should go on to (78, 480) and a long crossing. The Dinallo lot's lane is broken by lawn. The Recreation Center lot's south-east corner is cut out at (232, 497). |
  | Yogi Berra Drive (-70, 640 to 190, 1090) | The two lots' shared entrance at (140, 778) is lawn; a walk of 270 m on the west side, built after 2023, is missing; the softball stadium's ground ends in a straight cut at y 826. |
  | College Avenue at the railway bridge (-345, 316 to -140, 545) | A wedge of lawn in the road at (-251, 368); Upper Mountain Avenue has no lines or kerb and lies 0.8 m too low; the substation is two boxes; south of y -59 the railway still has its old bed. |
  | Houses and woods round the campus (-900, -480 to 330, 1050) | A bare green frame: `landcover.py` drops every house inside the first model's terrain boxes. The slope west of the railway should be closed wood, Mount Hebron cemetery has no trees or lanes. |

- **Viewer.** Phones draw far squares from detail levels and keep only the near tiles; laptops are to follow the same
  way. Real heat and frame times on phones were not measured (no graphics chip on the build machine).
- **Films.** [`tools/films/README.md`](../tools/films/README.md): four films, what is fixed, how to film them, what is open.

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
- The far land ends 6.5 km away in the north-east and 20 to 29 km elsewhere: from above the horizon steps down there.

**Buildings**
- Dining hall: open square in the north wall near (-119, -243); the corner near (-100, -268) stands over the asphalt; no parapet in the south-west.
- College of Communication and Media, measured in the 2023 scan (u along the front to the north, v into the hall, from the middle of the
  model's doors): the entrance gable's ridge is at u +2.0, so the doors stand 2.0 m too far south and 0.7 m too far west; the tower is 5.6 to 6 m
  wide, not 7; the main hall's wall was traced along the eave and stands about 0.8 m too far out.
- Kasser Theater: the arches of the arcade are visibly many-sided from near by; white vertical seams at (-195, -55).
- Diner: plain east wall and service steps. Energy plant: tan patch at the wall's foot (-30, 480).

**Paths**
- Machuga Heights' portal (214, 736): the step-free way is unknown. Sam's arcade ends in a wall at (194, 733.5).
- Chapin Hall and Russ Hall: the real doors are not in `known_doors.json`; 13 guessed entrances stand in.
- Red Bulls field house: no path within 15 m of its east doors (-265, 164).
- University Police, south door: the path (-353.7, 9.9) to (-355.0, 15.6) is marked steep and is not.
- The map has steps from the College's dock to the north walk (10.4, 45.9) to (6.3, 36.7); the model has a bank there, so the route is shut.

**Trees and plants**
- The boughs of a narrow tree's distance picture are pressed together (95 trees are under 0.45 of their form's width), and the tree changes its shape when the
  mesh takes the picture's place. Better a narrow form of its own.
- White pines (170, 237), (170, 220) and (157, 124) are up to three times as tall as in the scan.
- Dry grass and red barberry look coarse from near by; `viewer/shrubs.js` shows the better way.

**Viewer and tools**
- White walls beside street lamps wash out at night (Red Hawk Deck, south front).
- `Contact_wire_0` is one mesh of 1.3 km, so its points snap to 8 cm; split it by tile in the export.
- `manifest.py` writes the machine's clock and calls it Eastern time.
- `place.py` ignores a list of leaf colours on a `clump`; `layout.primitives` does not pass `bold` to `paint.py`.
- Rain and snow on a still view draw 30 pictures a second (15 on phones).
