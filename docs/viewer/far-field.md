# Far field

## Far field

What is not the campus: `skirt.glb` (the 4 km 3DEP ground; the lite profile loads its light version `lite/skirt.glb`), `context.glb` (campus terrain, roads and paths, the far
3DEP ground `BD_farfield_3DEP_ortho` out to 29 km, the mid-distance houses, street trees and canopy out to 10 km),
`skyline.glb` (New York; see "Skyline" in [skyline.md](skyline.md)), `plain.glb` (what stands between; see "The plain before the city"), `n_context.glb`, `sw_context.glb`, `far_houses.glb`, `lakes.glb`, `far_trees.bin` and `landcover.webp`. Two facts set what of it can be seen. The haze (see "Haze" below) fades far surfaces. The flight limit keeps the
camera within about 2.5 km of the origin. So past 10 km the ground, the ridges and the skyline show as shapes
without detail, and a 30 m wide building there is under 3 px wide at the walk view's 68 degrees on a 1080 px screen.

## One far country for both places

Bloomfield lies 7 km south of the campus in the same frame, so New York, the plain and the far land are the same for both places. They come with the campus's
tiles (`skyline.glb`, `plain.glb`, and `BD_farfield_3DEP_ortho` out of `context.glb`) and hang in a group of their own, `horizon` (`viewer/horizon.js`), which stays in view when `away.js` hides the
campus. They keep the haze, the light and the night of the campus.

- **The town's own land** reaches 1.8 km past the town (`tools/town/far.py`). Buildings, rows and lamps of the plain that reach into that land (a box with round corners) are left out while the town is shown. The far land goes on a
  cell under the town's edge: it lies 1 to 8 m lower there, so no gap opens and none of it comes through. Back on the campus the lists of corners are those of the files.
- **Land past the edge.** The far land ends 1.4 km west and 3.3 km north of the campus, and has a hole where the campus stands. `viewer/horizon.json` (24 kB, 9 kB zipped) goes on with a net of
  heights from the USGS 3D Elevation Program: 300 m wide near the two places, 600 m over the hills round Paterson, 2 km far out, and past the distance at which the haze hides all land (`HAZE_END`), from wherever a visitor flies (`tools/town/horizon.py`). It wears the material of the far land, comes once
  that land is in, stays for the whole visit, and lies 6 m lower, under the edges of what is there. Round the campus it keeps out of the campus's own ground (`SKIRT`, `viewer/horizon-math.js`), or its wide steps would
  come up through the ridge; round the town it also lies where the campus stands, as land without buildings. No houses or trees stand on it; its lamps are in `plain.glb` ("Lights round the plain" in [skyline.md](skyline.md)).
- **Woods round the town.** The trees on the town's own land come from the same laser scan as those round the campus (`tools/town/woods.py`; scan of 2014, so a tree can be gone since; kinds are UNVERIFIED).
  Near the town they stand in its own list and grow; from 60 m on they are cards (`woods.bin`, a phone has a share, `woods_lite.bin`) and come with the trip (`bringWoods`, `viewer/bloomfield.js`).
  `trees.js` keeps one list for the campus and one for the other place, and shows that of the place where the visitor is. When the file fails, the trip goes on without these trees, and the next trip asks again.
- **Picks.** The far land of `context.glb` is filed with the campus's solids before a place cuts its box out, so a double click or the measuring tool finds the whole of it on the campus. The net is not filed.
- **Coming in.** Who opens a link into the town can be there before the far country: `world.bringHorizon()` asks for its three files when the town's squares are in or have failed three times, and for nothing else of the campus. A file that fails is asked for again after its wait, and the net on the next trip.
  With data saver on, such a visitor sees the town without the far country: loading rests there.
- **Limits.** The rows and buildings of the plain were chosen for the eye on the campus (`tools/skyline/plain.py`, `EYES`), so the plain has fewer of them as seen from the town.

## The town's lakes

`tools/web-export/lakes.json` holds Cedar Grove Reservoir and the pond west of Clove Road: their outlines from OpenStreetMap, their levels from
the LiDAR. `lakes.mjs` (pure part `lake.mjs`) runs in the site build before the steps that make the skirt light and stand the town on it.

- It cuts the skirt exactly at each outline and lays a bank there, from under the water up to the land. The reservoir's west dam is part of
  that bank: its profile is measured on the 2014 LiDAR, and the skirt's points, about 10 m apart, miss it. A plain bed lies 2.5 m under the water.
- `lakes.glb` (16 kB, both profiles) has the water's surface and the gatehouse in the reservoir, with its footbridge. The roof, the base and the
  bridge are measured on the LiDAR and the 2020 aerial. The walls, the door and the windows are UNVERIFIED: no photograph shows them.
- `ground_far.mjs` reads `lakes.glb` as it reads a campus tile, so the town's houses and trees that stood in the water go.

## The town: houses and trees round the campus

`town.py` writes `far_houses.glb` and `far_trees.bin` from public data that `town_fetch.py` and `ndsm_ept.py` fetch into a folder
outside the repository: OpenStreetMap, Microsoft's building footprints (ODbL) and the 3DEP laser scans of 2017 and 2014 (1 m grids),
and from the state's 2020 aerial (`tools/evidence/fetch.py ortho`).

- **Houses** (`farhouse.py`). The outline falls into its largest rectangle and up to two wings; each gets the gable, hip or flat roof that
  lies closest to the scan's points on it, 14 triangles for a plain house and about 25 with a wing. Farther than 900 m from the campus's
  middle line a house is one rectangle, and a large building keeps its outline under a flat roof. 7,144 of 7,224 houses have their roof from
  the scan; the others are in the mesh `far_houses_height_UNVERIFIED`. 125 small outlines that the scan shows as bare ground (pools,
  decks, vans) are no houses and are left out. 552 roofs near the campus have the tone the aerial shows, held against the streets in it;
  the other roofs' tones and all wall colours are chosen by place, in the shares of the houses that were looked at: UNVERIFIED.
- **Windows** cost no triangle and no byte: the viewer works out a grid of whole cells for each wall when the file arrives
  (`viewer/house-math.js`), and the wall's shader draws the panes, dark by day (`look.js` `cityLights`). Where they sit is UNVERIFIED.
  The land past Bloomfield's built squares has its windows the same way: `tools/town/outskirts.py` gives its walls the category `farwall`, and
  `viewer/house-windows.js` lays the grid on them. Halls over 1,500 m2 that are lower than 9 m, and sheds, have bare walls.
- **Trees** (`fartree.py`). Patches of canopy in the scan, 9 m wide near the campus, 12 and 16 m farther off, become one tree each, as high as the
  scan has it and as wide as its share of the canopy (the ground nearest to it that is under leaves). No trunk stands inside a house. The
  viewer draws the kind that fits the crown and stretches it by up to a quarter (`farShape`), so no tree loses height. The scans are of the bare season: a crown is 1.2 times as wide in leaf (UNVERIFIED).
- **Headstones** (`farstone.py`). The cemetery at Valley Road and Normal Avenue has rows of plain stones without a letter, off its lanes, which
  the street map draws: a slab of ten triangles within 45 m of where a visitor walks, six triangles farther in. The rows' direction
  and distances are read off the 2020 aerial, and along the avenue they run with its fence; which places are empty, and each stone's
  size and grey, UNVERIFIED.
- Nothing is placed inside a scripted area, and no building inside the university's outline on the map: the tiles have them.

## Far view: tree canopy and land cover

The real view east from campus is suburbs under dense tree canopy, then the grey cities and the Meadowlands, with
the rivers and bays catching the sky. `viewer/canopy.webp` (97 kB, 533 x 500) is the USFS Tree Canopy Cover
(NLCD, 2023, public domain), the share of each 30 m cell under tree crowns, resampled by
`tools/farview/build_farview.py` onto 60 m cells in the model's frame over x -10 to 22 km, y -20 to 10 km (Blender):
the campus, the ridges round it and east past Manhattan (`viewer/canopy.json` records the box and source). One
texture lookup in the shaders of the far ground (the 4 km skirt or its light version, the far 3DEP ground out to 29 km)
and of the far houses:

- **Ground.** One landscape: the skirt and the main model's aerial-draped ground (`*ground_ortho*`, `*skirt_ortho*`)
  have the same material (`look.lawnGround`: one lawn colour `LAWN`, the lawn texture and the land shader), so
  the model's ground has no edge where it ends, near or far. Every other untextured lawn (lawn copies laid over
  that ground, scripted lawns) takes `LAWN` and the land shader too: each source's own tone met the next in a straight line. Shadows fade out over the
  outer 5 % of the sun's shadow box on a wavy line (`shadowmap_pars_fragment`), so the box's end draws no line. The
  colour at every distance is `landcover.webp` (OpenStreetMap) read by position, times `LAND_LIFT`: one tone by
  position on both meshes. Near the camera the lawn texture's light and dark stays on it, fading out from 150 to 600 m (the ground's colour divided
  out). On both meshes the map's grey (roads and car parks; rail and built land keep their map colour) becomes
  the map's open-land colour (`LAND_BASE`), and the street map (below) draws the streets sharp over it. Near the camera
  (full under 600 m, gone by 1500 m, both meshes alike), the map is read at a coarser mip (bias 1.5), so its 2 m
  patches have soft edges. Its dark woods are lifted to the luminance of
  `LAND_BASE`, and its tone is pulled 60 % toward `LAND_BASE`, so open land reads as rough grass and not
  camouflage. From afar the map is as it was. `LAND_LIFT` brings the map to the photographs: a sunlit lawn is about a
  seventh as light as the white walls beside it, near and far. The map's water has a lift of its own (`WATER_LIFT`, UNVERIFIED,
  set by eye).
  Bloomfield lies outside the map: its lawns are `LAWN_TONE`, the map's open land as it is drawn near the camera. Near the camera soft patches some
  8 m wide lie on them, lush to sun-dried, and on medium and high clover and thin places a metre or two wide
  (`wrLawn`, `viewer/wear-math.js`; UNVERIFIED, set by eye). They come from noise by position, read no picture and are gone by 600 m.
  On the full profile at Medium and High the blades near the feet (`viewer/scenery.js`, `tuft-math.js`) stand on its lawns as on those of the campus.
  The canopy map is read only past 150 m, where its crowns show.
  **Where the viewer draws the trees, none are painted.** The map's cells are 60 m wide: on a slope with trees of its own, seen through a long lens, its bare
  crowns of winter lay on the grass as soft grey-brown blobs and as slabs with a sharp edge. `treeChart` (`viewer/tree-chart-math.js`, counted in a worker)
  charts the trees that stand, of the campus or of the town that is shown, in one picture of two numbers a spot (1024 to a side, 512 on the lite profile): how closely
  the crowns stand, and how far all trees there are drawn. That ends over 35 m, from 25 m past the last tree on, and there the painted crowns come in. They come back from 2,080 m from the camera on too, since no tree of the campus is drawn past 2,600 m (`FAR` in `trees.js`). On the full profile the trees of the land round
  the campus count too. On lite, which draws a share of them, they only shed their leaves. `trees.js` asks for a new chart when other trees stand.
  **Leaves on the ground** lie under those trees and as far as the wind takes them, 9 m past 1.45 times the crown (UNVERIFIED). Under a closed wood they cover the floor, round a tree that stands alone
  they are thin. Their edge is broken by noise of 9, 2.3 and 0.4 m, each gone before a pixel is as wide as it.
  Near (a pixel still sees 9 m), crowns are where two octaves of value noise at 9 m (`crownNoise`) lie
  above the noise's own `1 - cover` quantile (`NOISE_Q`, measured at every 5 %: value noise bunches round 0.5, so
  `1 - cover` itself covered 14 % for a 20 % cell), so the covered area matches the map (`tests/farview.test.mjs`);
  far, the pixel takes the cover share (`crownShare`). A crown has a soft rim, is lit on the sun's side and shaded on
  the other, and shades the ground beyond it (one more noise read 7 m toward the sun). Crowns are summer greens
  (`CROWN_GREEN`) that vary crown to crown and go with the season (`wxCrown`); the open ground between them goes a little toward a warm grey suburb mean
  (roofs, drives and lawn), more where there are fewer trees. Water (blue in the land cover map) keeps its colour: no
  crowns, no tint. UNVERIFIED colours, set by eye. Nothing within 150 m of the camera (the modelled trees are there),
  full from 600 m.
- **Streets past campus.** `streetmap.webp` (342 kB, 2048 x 2048, one texel 2 m, `tools/web-export/streetmap.py`)
  holds the distance to the nearest street edge, not a picture of the streets, so a street has a straight, even edge
  from one texture read. Lines from OpenStreetMap; widths from the `width` tag, the lanes or the kind of street
  (UNVERIFIED), the asphalt tone (`STREET` in `farview-math.js`) and shine those of the scripted build's roads (`asphaltTone`,
  `viewer/tone.js`), so a modelled road that ends on this land goes on in the same tone. The model's own streets, campus and the scripted
  areas are left out of the map: run the tool again (its header gives the steps) when an area adds or drops a street,
  or two streets show side by side; `--box` makes only the ground round that area anew.
- **Far houses** take the canopy colour by the cover share where they stand, walls more than roofs, so they sink into
  the trees instead of standing on a lawn.
- **Far 3DEP ground.** It has no land cover of its own (one grey, `BD_farfield_ortho_haze_bm`), so it takes it from
  `viewer/farcover.webp` (28 kB, 266 x 250, lossless; `viewer/farcover.json`), the NLCD 2021 Land Cover (public
  domain) on 120 m cells over the canopy map's box: red how built up a cell is (the mean impervious share of the
  developed classes, barren land as half), green its share of open water, in steps of 1/16. The ground goes from
  open land (fields, lawns, marsh) to built-up land (roofs, roads, car parks seen from kilometres away) by the first,
  the crowns go over that, and water is a dark blue-grey that mirrors the sky (roughness 0.12), so the Passaic, the
  Hackensack, Newark Bay and the Hudson show as lighter bands at a grazing view. Past the box both maps go on with
  what they have at their edge, out of focus (`FAR_PAST`: cells of 4 km, from 1 km before the edge on), so no line shows there; what is built and wooded so far out is UNVERIFIED. `FAR_OPEN`, `FAR_BUILT` and `FAR_WATER` in `farview-math.js`; UNVERIFIED colours, set by
  eye. The skirt and the model's ground take their land cover from `landcover.webp` (OpenStreetMap) under the crowns.
- The land round Bloomfield (the material `far_lawn`) reads the same map past 450 m from the camera: on the share that is
  built up, patches as large as a house take `FAR_BUILT`, and after dark they have the far ground's glow (`SUBURB`). The map has each
  share, where a patch lies is UNVERIFIED. It costs one texture read and no file.
- **Crowns close at a flat angle** (`crownsSeen`, `FAR_CLOSE` in `viewer/farview-math.js`): from above the far ground shows the map's share of crowns, and the flatter the look, the less of the ground between them. They lean away from the sun less than
  walls do, for leaves let light through. So the far land goes on in the colour of the trees that are drawn before it, in each season. The strengths are UNVERIFIED, set by eye.
- It changes the albedo, the water's roughness, the specular share, and the ground's normal and night light (`farGlow`), so it is lit, shadowed and hazed like
  the ground. Lawn, mulch, gravel, concrete and pavers keep part of their specular light (`spec` in `viewer/surfaces.js`: grass
  and mulch 0.3, the rest 0.6; a uniform in `texturize`), so a low view toward the sun puts no pale sheen on a lawn
  and no cream glare on paving. The far 3DEP ground keeps the lawn's share, applied once; water keeps all of its. No extra
  draw: one texture lookup for the canopy, one for the land cover (`farcover.webp` on the far 3DEP ground,
  `landcover.webp` and `streetmap.webp` on the skirt and the model's ground) and, on the ground, one more noise read for the crowns' sun
  side and shade. The canopy map loads when the first far-ground or far-house material is prepared, `farcover.webp`
  with the far 3DEP ground, and `landcover.webp` with the first skirt or model-ground material once the manifest
  named it (`setLand`); until each has loaded the ground keeps its own look. A map that fails to load is tried again by the next
  material that needs it and on a timer (15 s, doubling to 4 minutes), since the far ground's tile stays loaded.

## Haze

Every material that takes fog draws the same aerial perspective; `look.js` replaces three's fog chunks once, before
anything compiles. Pure parts and tests: `viewer/haze-math.js`.

- **How much.** The share of a surface's colour that survives a distance `d` (along the line of sight, not view
  depth, so the sides of a wide view are not clearer than its middle) is the larger of the near haze
  `exp(-(0.00012 d)^2)` and the far haze
  `0.95 exp(-d / L) (1 - smoothstep(21 km, 29 km, d))`, with `L` 60 km in red, 42 km in green and 28 km in blue
  (`STATES.clear` in `viewer/weather-math.js`, `HAZE_RGB`, `HAZE_END`); the far haze takes over at about 2.7 km, and from 21 km it thins the rest of a
  surface away, so the far hills melt into the horizon before the far ground (29 km) ends. Blue clears
  first, so the far ground, the Palisades and the skyline turn blue-grey with distance instead of fading to one flat
  colour. The numbers are those of a clear day in the photographs (see "Daylight against the photographs"): the woods and
  suburbs keep a dark green to the horizon, and over the 21 km to New York about 0.67, 0.58 and 0.45 of the red, green
  and blue light arrive. The other weathers have their own.
- **What colour.** The sky's own colour 1 degree above the horizon, toward the sun, square to it and away from it:
  three 1-pixel renders of the environment sky, read back each time the environment is baked again (the sun moved by
  more than 1.7 degrees, or 0.7 between 13 degrees under the horizon and 3 over it, where the sky changes fast). They
  leave out the sun's own disc, which stands where they look when the sun is 0.5 to 1.5 degrees high. A time lapse has
  the horizon read at 25 moments before it plays (`look.setLapse`), and in every frame the haze goes on from one to the
  next (`horizonAt`). Drawn straight to the screen, three mixes fog after tone mapping, so the colours are tone
  mapped and encoded as the screen shows the sky. On High the scene goes to a linear target and the output pass maps
  it afterwards: there the away colour stays linear, and the fog chunk mixes after three's ACES and sRGB encoding (the
  tint toward the sun is in screen colours on every level) and undoes both (`hzOut`, `hzIn`; `acesFilmicInverse` in haze-math.js), so every quality level shows the same haze.
  A screen has 256 steps of a colour, and the slow colours of fog and dusk stood in bands one step apart. So the haze,
  the sky and High's output pass add a grain (`GRAIN`): half a step at most, the same at a pixel in every frame.
  The probe is half float (8 bits would clip the sky at 1); a GPU that cannot render to half float, or read it
  back (all three samples come back zero), keeps the fixed horizon colours the viewer used before (day, dusk and
  night, no tint toward the sun). The
  shader draws `away + (toward - away) * ((1 + cos a) / 2)^p`, `a` the angle between the line of sight and the sun's
  bearing, `p` fitted so that square to the sun matches too. At golden hour the haze glows toward the sun and is
  blue-grey away from it, and the far haze is never brighter than the sky behind it.
- **The skyline** takes the same chunk with two changes (`towerFog` in `viewer/skyline-glsl.js`; see "Skyline").
- **Cost.** A few more operations per pixel in every fogged material and no extra draw. The three values the shader
  needs (`hazeTint`, `hazeSun`, `hazeShape`) are shared by reference with every built-in material (a uniform value
  that is a plain object survives three's per-material copy of its library uniforms), so moving the sun recompiles
  nothing. A custom `ShaderMaterial` with `fog: true` would need them in its own uniforms; there is none today.
