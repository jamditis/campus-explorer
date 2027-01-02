# Skyline and plain

## Skyline

New York stands 17 to 25 km from the campus, behind the Palisades. `models/main/skyline.glb` holds its real towers:
Manhattan, the near edge of Queens, Brooklyn, Jersey City, Hoboken, the towns on the Palisades, Fort Lee, Newark, the
George Washington Bridge and the Statue of Liberty. 4,186 buildings (1,830 of 60 m or more), 36,294 triangles, 3,310 lamps,
391 kB (267 kB zipped); one draw by day, two after dark. Every profile loads the same file. What stands less than 17 km
away is in a file of its own: "The plain before the city", below.

It is made by `tools/skyline/` from open data, into a folder outside the repository, and never edited by hand:

```sh
pip install duckdb laspy lazrs numpy pillow pyproj shapely
python3 tools/skyline/fetch.py DATA                      # the maps, the city's records, the ground, the FAA's obstacles
python3 tools/skyline/terraces.py DATA                   # setbacks from the 2017 LiDAR (a few minutes)
python3 tools/skyline/roofs.py DATA                      # New Jersey's roofs and tree heights from its LiDAR (15 minutes)
python3 tools/skyline/build.py DATA RAW                  # RAW/skyline.glb and RAW/plain.glb (10 minutes)
node tools/web-export/skyline_pack.mjs RAW/skyline.glb models/main/skyline.glb
node tools/web-export/skyline_pack.mjs RAW/plain.glb models/main/plain.glb
node tools/web-export/lamps_out.mjs models/main/plain.glb DATA/lamps.json
python3 tools/skyline/wide.py DATA DATA/horizon.tif DATA/lamps.json RAW/wide.glb    # the lights round the plain
node tools/web-export/skyline_pack.mjs models/main/plain.glb models/main/plain.glb RAW/wide.glb
python3 tools/skyline/check.py DATA                      # the 60 highest known towers against the lists
```

- **Places and heights.** Outlines and building parts come from Overture Maps (OpenStreetMap), roof heights and years
  from New York City's building footprints, building classes from its tax lots, tops over the sea from the FAA's
  obstacle file. `heights.py` settles each height: the checked list (`known.json`: 196 towers) over the city's records
  over the FAA over the number of floors over the map. An FAA mark raises only the building it stands on, never above
  what its floors allow (7 m each), and a tower the FAA knows from its plans alone counts only where the map has the
  number of floors: the file is full of towers that are not built, over the theatre or the parking lot on their site.
  The model's far ground sinks with the earth's curve less refraction, as the real one does, so a tower stands at its
  height over the sea less 6.83e-8 m per square metre of distance (`DROP`). Of the 60 highest listed towers all are
  there; the middle error is 0 m in place and in height against the list, and 2.5 m in height against the FAA's own
  figures (44 towers).
- **Shapes.** `prisms.py` turns each part into flat faces: setbacks, leaning walls, and flat, pyramidal, skillion,
  gabled, hipped, domed and round roofs. A building the map has as one plain block gets the steps its roof has in the
  2017 LiDAR (`terraces.py`: 1,837 buildings). A mast is a strip that the viewer turns to the camera and never draws
  thinner than 0.42 of a pixel (`mastWidth`), so spires stay in a wide view. `towers.json` corrects 100 towers and halls by hand,
  each with its source or the word UNVERIFIED. Radio masts that stand alone in the open come from the FAA's file
  (`sources.masts`; their width UNVERIFIED). Places and forms UNVERIFIED: towers on the Palisades and in Jersey City
  that the map draws as the outline of their whole block.
- **What is in it.** Buildings of 30 m or more that show over the ridges from one of eight places on and over the campus
  (`order.py` draws every face from each), and only the faces that turn to it. So the towers are hollow from behind:
  see "Flight limit". The model's far ground ends 23.3 km east, 17.9 km south and 3.3 km north of the campus and the city
  goes on: what would hang in the air past that end as seen from the campus is left out (`shows`), and the
  viewer's net of heights carries the rest. Past the end of the net (32 to 39 km) `grounded` fades what the eye, as it rises, sees a gap under.
- **The sky comes after the solids.** Its box lies at the far end of the depth buffer and writes no depth, and `look.js`
  draws it last of all that is solid (`sky.renderOrder`), so its shader runs only where nothing stands before it: solids
  cover more than half of most pictures. What is seen through (stars, moon, skyline, rain, glass, glows) is drawn after all solids,
  so after the sky too. A new solid thing takes a `renderOrder` under the sky's (`tests/look.test.mjs`).
- **Order of drawing.** 17 km away the depth buffer has steps of 170 m in walk mode and cannot tell one tower from the
  next. The faces are stored far to near and drawn in that order without writing depth, after the ground and before
  glass and labels; ridges, houses and trees hide them by the depth test. No tool may sort or merge this file:
  `skyline_pack.mjs` checks the order it wrote, `drop_zero.mjs` leaves its strips alone, and `build_web.sh` keeps
  `compact.mjs` off it.
- **Colours and kinds** travel in vertex attributes (`glb.py`): colour, share of glass, use, floor height, share of lit
  windows, the light on it. Of the 1,830 towers of 60 m or more, 87 are set by hand, 631 have a colour or a material
  on the map, and the others take one from a family of materials of their time and use (`kinds.py`: pale stone and buff
  brick before 1946, red and white brick homes, dark glass and steel of the 1960s to 1980s, blue glass of today):
  right for the time, not for the building, UNVERIFIED.

**By day** (`viewer/skyline.js`, `skyline-math.js`, `skyline-glsl.js`) the faces take the sun and the sky's light by
their real normals, as every surface does. Glass sends back a tenth of the sky, tinted as the tower is. A sunlit wall
shows 1.8 times the sun it would near the camera (`SUNLIT`), and glass mirrors the disc of the sun and the bright sky
round a low sun (`MIRROR`, `AUREOLE`): the towers that blaze at golden hour are the ones whose faces turn to it. Floors
and bays show as bands where a pixel can hold them and fade to their mean where it cannot. The haze is every other
surface's with two changes: without its end past 21 km, which would thin Lower Manhattan and not Midtown, and with a
power that falls with height (`AIR`), so a tower's foot melts into the ridge and its top stands clear. In rain, snow
and fog the towers go into the sky (`MELT`) rather than stand as dark shapes before it. Contrast (sky less tower over
sky, luminance) beside photographs from the campus: on a February afternoon One World Trade Center 0.47 in the photograph
and 0.40 here; on a November noon the Empire State Building 0.34 and 0.53, 30 Hudson Yards 0.36 and 0.52, but that
photograph looks through a window pane, which takes contrast away. The strengths are set between the two, for the clear
air of "Daylight against the photographs"; UNVERIFIED for other light.

**After dark** (the sun from 2 degrees up to 6 down) windows light by tower and by kind: offices in runs of whole floors,
white to warm, homes in twos and threes, warm. The pattern is one picture of 256 by 256 windows (`windowPixels`); its
smaller levels hold the true mean, so windows neither flicker nor sparkle where a pixel holds many. The hour of the
visitor's clock sets the share that is lit (`litAt`: offices until the evening, homes until people sleep; UNVERIFIED).
Lit crowns are in `towers.json`: the Empire State Building's top in white, the Chrysler Building's triangles, One World
Trade Center's mast, One Vanderbilt, 30 Hudson Yards, the Bank of America Tower's spire, the gold tops of New York Life
and Metropolitan Life, and others. Which windows are lit is a pattern, not data.

**Lamps** are one mesh of points in each of the two files (`lights.py`): street lamps along the real streets, where no
ridge hides them; the lamps on the bridge's cables; and a red light on every top that the FAA lists as lit and on every
tower of 200 m or more, pulsing once in 2.5 seconds on the sway clock (`look.setSway`), so it pulses only while frames are
drawn: under drifting cloud a still view toward them is drawn often enough for it (`look.pulses`, see "Weather"). A lit mast over 46 m has a second one, steady, at half its height. In a wide view the lamps at the towers' feet
share pixels, so they fade with the lens (`lampGain`) and only the highest red lights show (`redGain`); within 3 km a lamp
keeps its strength and grows a little (`lampSize`). Spacing and colours of the lamps UNVERIFIED, set by a night photograph
from the campus.

Day, night, hour and weather change uniform values only: no light, no define and no shader of its own that compiles
while someone looks (the one compile of every lit material at dusk, "Light after dark" in [light.md](light.md), takes the towers' along).

## The plain before the city

Between the campus and the Palisades lies a built-up plain: woods and houses, then long pale warehouses, apartment
slabs, chimneys, the Meadowlands with its stadium and its mall. `models/main/plain.glb` holds it, from the edge of the
4 km square round the campus (`EDGE`, `tools/skyline/plain.py`) out to 17 km (`REACH`), where the skyline's own file begins:
2,662 buildings, 62 masts, chimneys and pylons and 5,600 rows of houses and trees; 45,161 triangles, 21,629 lamps, 642 kB
(491 kB zipped); one draw by day, four after dark. The lite profile loads a third of it (`lite/plain.glb`, 15,395 triangles,
209 kB: `plain_lite.mjs`, in the site build). It is made with the skyline, by the same commands, and drawn by the same two materials.

- **Buildings** of 18 m or more, or the larger the farther out they stand (900 m2 at 5 km). Outlines come from Overture
  Maps. Its heights there are right for low roofs and stop at about 40 m for high ones, so each takes its height and its steps
  from the LiDAR (`roofs.py`: the clouds of 2017 and, east of them, of 2014; 2,522 roofs measured, a church's tower and
  spire too), and its roof the mean tone of the state's aerial photograph of 2020 (`roof_tones`). One put up since then takes the FAA's mark, its
  number of floors or the height its kind has today (33 buildings, UNVERIFIED). Against the FAA's own tops the middle error
  is 4.2 m over 15 buildings (`check.py`). MetLife Stadium and American Dream are shaped
  by hand from the LiDAR and the photograph; the walls of 12 prominent buildings have the colours they have there
  (`towers.json`), the others one of their kind: UNVERIFIED.
- **Masts, chimneys, pylons** come from the FAA's obstacle file, with the red lights it lists. A mast the file has as
  painted is banded orange and white, and WPAT's four masts before the city carry the crossbars that the photographs show.
- **Rows.** Seen from the ridge the plain lies almost edge on: a tree 5 km away hides 500 m of the ground behind it, so what
  shows is one row of crowns and house fronts behind the other. A row is one upright sheet, two triangles, on the far
  side of a real street that runs across the view, or across a real wood or park. The LiDAR gives its height and the share of
  trees in it (`crowns.npz`, a 25 m grid), and that share says which part of one small picture it shows: a wood, houses under
  trees, or a town's fronts. The picture is made at load (`rowPixels`, 1536 by 64 pixels, no file). Its crowns take the
  canopy's greens, go with the season and hold snow as the canopy does (`wxCrown`, `wxGround`). Which single house or tree stands
  where in its row is a pattern, not data. In the square round the campus, where every house is modelled, rows of the
  trees behind the houses stand as well (`gardens`), none within 450 m of the campus. A row goes before the camera comes within 220 m of it or looks down on it steeply (`SHEET`);
  the flight limit keeps the camera inside the square anyway.
- **Lights round the plain.** The plain's own lamps end 5 km west and 4 km north of the campus, and only those are kept that an eye on the campus sees.
  `wide.py` adds 4,334 along the real roads of Overture Maps out to 24 km from Montclair and Bloomfield (`BD_plain_lamps_wide`, 25 kB; 1,307 in the
  lite profile). Near the two places as many stand on a square kilometre as at the edge of the plain, farther out fewer by the square of the distance,
  fewer where the roads lie thin, and none where the plain has its own. They stand on the net of heights (`viewer/horizon.json`). The roads are real; the
  number of the lamps, their colours and which are kept are UNVERIFIED.
- **What is in it** is what shows: each face is drawn from eight places on and over the campus and stays when it covers
  enough points of the picture (`FEW`), and the rows that show most stay (`ROWS`).
- **Order of drawing** as the skyline's, after it: far to near, no depth written. After dark the buildings within 4 km
  (`COVER`) write their depth once all is drawn, in a draw that colours nothing, so the lamps behind the apartment
  towers stay hidden. Near the campus one order must be right for every place the camera can go to, so `order.py` asks
  the six places of `PLACES` which of two faces hides the other.
- **Haze and light.** Close by a wall is hazed and lit as the campus's own, far out as the skyline's towers are, and
  between 5 and 14 km from one to the other (`farOut`), so no edge shows where one file ends. Snow lies on the lit side of
  a row's painted crowns (`wxRise`: without it the pattern of the snow, which is laid out on the plan, ran down an upright
  sheet in columns).
- **After dark** windows light in the buildings and in the rows, by the same hours as the city's. The lamps stand along the
  real streets, those of the town round the campus too, and in the aisles of car parks, one for each small piece of the picture (`LAND` in `lights.py`), so they lie dense where there are many
  streets and none on water, marsh and woods. From the ridge most burn behind leaves: the faint ones go first, more
  show when the crowns are bare, and from the air all do (`pastCrowns`). The ground under them glows a little where the land cover
  map has it built up (`FAR_GLOW`, `farGlow` in `farview-math.js`, in the far ground's own shader), and in the town round the
  campus along its streets (`STREET_GLOW`, from the street map). Strengths UNVERIFIED, set by eye beside a night photograph
  from the campus. The light of the street lamps falls on the lowest floors of a wall and not on a roof (one steeper than about
  45 degrees counts as a wall). On the buildings close by it is weak and low (`skOut`), as the walls of the town beside them have none.

**The far ground's tone.** The far ground has the
square's tone where they meet and its own from 8 km on (`FAR_RIM`, `farTone`). Almost edge on, one sees less of a plain's ground
than of the walls, crowns and reeds that stand on it, and in the golden hour these are lit while flat ground is dark. So
its normal leans toward the eye over the same distance, by `FAR_LEAN` (`farSun`; water stays flat): UNVERIFIED, set by eye
beside the drone photograph of 2020-02-17.
