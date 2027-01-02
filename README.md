# Campus explorer

Explore open 3D models of New Jersey college campuses in your browser: orbit, fly or walk. We build them in Blender from free public data. Montclair State University is the first campus.

**Live viewer:** https://redhawk.world/

Anything inferred rather than measured is marked UNVERIFIED in the notes and in object names.

## What's here

```
index.html, app.js, look.js,    Static three.js viewer (no build step), served by Cloudflare
style.css, viewer/              (viewer/ holds the modules; see docs/VIEWER.md)
trees.js                        Per-tree level of detail (near trees in full, middle versions with fewer twigs, far trees as simple crowns)
models/main/                    The campus as meshopt-compressed GLB tiles (160 m squares), one snapshot label per tile
                                (labels/); the site build (tools/web-export/site.sh) adds detail levels, shared files, manifest
vendor/                         three.js r170, GLTF loader, meshopt decoder, three-mesh-bvh (MIT)
blender/
  smoke_test.py                 Headless Blender check that CI runs on a tiny generated scene
  scripted/                     Scripted builds of whole areas from plan files, one folder per area
                                (southwest/, northeast/); see its README.md
  montclair-state/scripts/      Archive of the bpy scripts used to build the Montclair State scene,
                                one folder per working session (historical, run inside Blender 4.5)
tools/
  web-export/                   Blender → GLB tile export, leaf tinting, detail levels, land cover, manifest
  evidence/                     Fetch free public evidence for an area (ortho, LiDAR, OpenStreetMap) and draw it
                                with a metre grid, with plan files and the published tiles over it
  places/                       Builds viewer/places.json (names and positions) from OpenStreetMap
  skyline/                      Builds the towers of New York on the horizon, and the plain before them,
                                from open data
  viewer-test/                  Headless smoke test and the screenshot tool (shots.mjs)
  ci/                           Repo guard and viewer reference checks used by CI
tests/                          Unit tests for the viewer's pure modules (node --test); tests/py for the
                                scripted builds' plan geometry (python3 tools/ci/py_tests.py)
notes/
  UNIFY_SWEEP.md                Ranked breakage and wobble list, worst first, with status
  BOUNDARY.md                   How the modelled area was chosen and extended
  DATA.md, ADDONS.md            Data inputs and the free Blender add-ons used
AGENTS.md                       Operating rules for AI coding agents (CLAUDE.md and GEMINI.md import it)
```

The `.blend` models are not in git. Each day's model is attached to a [GitHub Release](https://github.com/jamditis/campus-explorer/releases) instead (about 340 MB per file).

## Using the viewer

Open the live link, or run it locally:

```sh
npm ci --prefix tools/web-export && tools/web-export/site.sh   # builds _site/: detail levels, shared files, manifest
python3 -m http.server 8000 --directory _site
# then open http://localhost:8000/
```

The campus is one scene. The nearest tiles load first and the rest stream in while you look around.

- **Orbit, fly, walk.** Mouse and keyboard, touch sticks on a phone, or a gamepad. Walk follows the modelled ground, climbs steps and slides along walls. Press `?` for the full list of controls.
- **Find a place.** Search any named building, lot or field and fly to it. Labels and a small round map that turns with you keep you oriented. Names and positions come from OpenStreetMap.
- **The campus as it is now.** It opens at the time and in the weather it is in Montclair: after dark with the lamps and windows lit, in rain when it rains. The weather is the National Weather Service's newest report from the airport in Caldwell, 4 miles away.
- **Real sunlight.** Pick a date and time: the sun sits where it really is over the campus. After dark every lamp lights its walk and the windows are lit room by room.
- **Weather to choose.** Clear, cloudy, overcast, rain, storm, snow or fog, each easing into the next: puddles on the lots, snow on the roofs, fog in the valley, a rainbow when rain clears under a low sun.
- **Tour.** A guided tour of the main buildings.
- **Film.** A slow screensaver (N, or by itself after 30 seconds with no input) in eight programmes: a clear evening, a rain front, fog that lifts, a day in spring, summer and autumn, a night, and a snowy January day, at the real sunset or sunrise. Long lenses set the campus before Manhattan, a train comes in, the lamps come on; between them flyovers and walks that differ each time. Any input stops it and gives the view back.
- **Clocks.** The clocks on University Hall's tower and on the tower of the NJ Transit deck show the time of the campus: the real one, or the one you pick.
- **Trains.** NJ Transit's trains run past the campus by the schedule of the day, weekends and holidays included, and the clock in Montclair. The panel shows the next one; Watch takes you to the platform.
- **Share.** The address bar always holds a link to the exact view; Photo saves a picture.
- **About this map.** The `i` button at the bottom right (or `I`) opens the credits, the latitude, longitude and NAVD88 elevation of the view, the frame rate and triangle count, the lite mode switch on a phone, the date the model was updated, and notes on how it was made.

The viewer draws only when something changes, redraws shadows only when they move, and lowers the resolution while the view is moving on a slow GPU. Quality has three levels. On a phone the lite profile keeps only the tiles near the view in memory and shows lighter levels of the rest, with their trees, on the real ground.

## How the models are built

- **Blender 4.5 LTS**, CPU-only, scripted with `bpy`. Each working session saves a backup, makes targeted edits, renders checks and records what changed.
- **Layered builds.** A new section starts as a hybrid layered build (terrain, paving, curbs, buildings, planting), then unification passes stitch the seams. Areas that are already fine-tuned are not rebuilt.
- **Wobble-free edges.** Curbs, walks and lot edges are straight runs or true arcs fitted to the aerial, flush with their neighbours.
- **Soft light** and a physically based sky set from Montclair's latitude and longitude.
- **Web edition.** `tools/web-export/` splits the campus into 160 m tiles (main campus, plus north campus merged in at its real coordinates as `n_` tiles, so the viewer shows one scene), exports each in its own low-memory Blender process, and optimizes them with gltf-transform. Materials keep the model's colours and a category; the viewer lays tileable CC0 textures over them in world space, paints the lot markings from the model's own line work, and adds a sky, sun shadows, fog and (on High) ambient occlusion. Tiles stream in nearest-first, far tiles swap to lighter versions, lawn grass is reduced to tufts near the camera and trees become impostors with distance. See [docs/ROADMAP.md](docs/ROADMAP.md) for what is still missing. The [rendering playbook](docs/RENDERING-PLAYBOOK.md) connects visual feedback to modeling and browser checks, starting with roads and sidewalks.

## Refreshing the viewer after a day's modelling

On the modelling box, read-only against the `.blend` files, between modelling sessions (the script waits for the scene lock):

1. Run `SCENE=main SOURCE_VERSION=<session id> SOURCE_SAVED="<main save time, ET>" bash tools/web-export/build_web.sh` from this checkout, then the same with `SCENE=north`. Point it at a frozen copy of the main file (for example `montclair_state_ws214c.blend`) so a session can't change it mid-export. Before every Blender process it waits for the scene `.lock` to be free, and for the memory gate; a second run in the same work folder or checkout waits for the first to end. It plans tiles, exports each tile, fixes leaf UVs and tints, optimizes with gltf-transform (meshopt, webp, join, instance, no palette), composes the paint layers and writes one snapshot label per exported tile (`models/main/labels/<tile>.json`; the north run skips anything main already has and clips north terrain to where main has none). Detail levels, shared images and geometry, `manifest.json` and `viewer/rooms.json` are not committed: the site build makes them. Every step works on a copy of `models/main` that replaces it only when the whole run passed, so a failed run publishes nothing; tiles no longer in the plan are pruned.
2. Leave `textures/` alone unless you are changing the CC0 set (credits in `textures/CREDITS.md`).
3. Build the site with `tools/web-export/site.sh` (the viewer-test tools serve `_site/` when it exists), then take the standard before/after screenshots with `node tools/viewer-test/shots.mjs tools/viewer-test/poses/standard.json <outdir> --compare` (needs Playwright and Chrome; [tools/viewer-test/README.md](tools/viewer-test/README.md)). `node tools/viewer-test/smoke.mjs` is an optional browser check of every mode and tool.
4. Commit `models/` (and any viewer changes) on a branch and open a PR. When the review is done, a maintainer adds the label `next`: `viewer-smoke` then builds the site with `tools/web-export/site.sh` (detail levels, shared images and geometry, tree lists, manifest), tests it and keeps it. After the merge the `site` workflow (`.github/workflows/pages.yml`) publishes that tested site at redhawk.world. When no tested site fits the merged commit, the workflow builds it again. A PR never publishes. Run `npm ci --prefix tools/web-export && tools/web-export/site.sh` to build the same `_site/` locally.

The exporter keeps only images on an allowlist and refuses anything named ortho, naip, aerial, photo or mask. The paint layers are composed from the model's own authored line-work tiles and are written as `paint_*.webp`.

## Contributing

Wobble reports with a screenshot are the most useful thing you can send: use the [wobble report form](https://github.com/jamditis/campus-explorer/issues/new?template=wobble-report.yml). Code, script and viewer changes go through pull requests into `main`, which is protected and needs the `lint`, `viewer` and `repo-guard` checks to pass. See [CONTRIBUTING.md](CONTRIBUTING.md). AI coding agents should read [AGENTS.md](AGENTS.md) first.

## Data sources and credits

The models are built from free public data. The source data is credited here but **not redistributed** in this repository.

| Source | Used for | Licence |
|---|---|---|
| [NJ Office of GIS](https://njgin.nj.gov/) 2020 natural-colour orthoimagery (0.1 m) | Tracing edges, stalls, markings and paving | NJ public data; credited, not redistributed |
| NJ / [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) LiDAR and DEMs | Terrain, grades and building heights | Public domain (USGS); NJ data credited |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Building footprints, roads, paths, names | © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) |
| [Microsoft Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints) | Far-field building footprints beyond campus where OSM has none | © Microsoft, [ODbL](https://opendatacommons.org/licenses/odbl/) |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) LiDAR point clouds (NJ NW 6-County 2017, NJ Sandy 2014), via the [public Entwine bucket](https://registry.opendata.aws/usgs-lidar/) | Far-field building heights (last-return surface minus ground, capped to plausible heights) | Public domain (USGS) |
| The same two point clouds and the 2020 orthoimagery, fetched per area by `tools/evidence/fetch.py` | Scripted builds (`blender/scripted/`): ground heights, building outlines and roof heights, tree positions, the plan of roads, lots and fields | Public domain (USGS); NJ public data |
| The same two point clouds and the state's [2020 orthoimagery](https://njgin.nj.gov/), read by `tools/skyline/` | The plain between the campus and New York (`models/main/plain.glb`): heights and steps of its buildings, heights of its houses and trees, tones of its roofs | Public domain (USGS); NJ public data |
| The same two point clouds and the 2020 orthoimagery, read by `tools/web-export/town.py` | The houses and woods round the campus (`models/main/far_houses.glb`, `far_trees.bin`): roof shapes and heights, tree positions and heights, tones of the roofs within the aerial | Public domain (USGS); NJ public data |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) LiDAR (NJ NE 6-County 2023, 13 points per m²) and ground model, OpenStreetMap, the [National Register of Historic Places](https://npgallery.nps.gov/nrhp), the state's [2020 orthoimagery](https://njgin.nj.gov/), [USA Structures](https://gis-fema.hub.arcgis.com/pages/usa-structures) (FEMA, Oak Ridge National Laboratory) and public pages named in `tools/town/bloomfield/looks.json` | Bloomfield (`models/bloomfield/`, `tools/town/bloomfield/`): ground, streets, lawns, outlines, roofs and heights of buildings, trees; materials of known buildings after their descriptions | Public domain (USGS); NJ public data; © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (USA Structures); photographs read as reference only |
| Public photographs of Montclair Heights station (Wikimedia Commons, CC BY-SA and CC0; subwaynut.com) and of Sprague Field (Montclair State athletics, May 2025 drone views) | Southwest build: what things look like (stand and press box form, field lettering, crossing gates, station fixtures). Looked at as reference only: no pixel of them is in the model or the repository | Their owners' rights are unchanged; not redistributed |
| [USFS Tree Canopy Cover](https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/) (NLCD, 2023), via the [MRLC](https://www.mrlc.gov/) web service | Tree canopy over the far view (`viewer/canopy.webp`, `tools/farview/build_farview.py`) | Public domain |
| [NLCD 2021 Land Cover](https://www.mrlc.gov/data/nlcd-2021-land-cover-conus), via the [MRLC](https://www.mrlc.gov/) web service | Built-up land and open water on the far ground (`viewer/farcover.webp`, `tools/farview/build_farview.py`) | Public domain |
| [Overture Maps](https://overturemaps.org/) buildings, building parts and roads (mostly OpenStreetMap) | The towers of New York, Jersey City, Newark and the Palisades on the horizon (`models/main/skyline.glb`), the large buildings of the plain before them and the streets its lamps and its rows of houses and trees stand along (`models/main/plain.glb`, `tools/skyline/`) | © OpenStreetMap contributors, Overture Maps Foundation, [ODbL](https://opendatacommons.org/licenses/odbl/) |
| [NYC Open Data](https://opendata.cityofnewyork.us/): [building footprints](https://data.cityofnewyork.us/d/5zhs-2jue) and [tax lots (PLUTO)](https://data.cityofnewyork.us/d/64uk-42ks) | Roof heights, years and uses of New York's towers | Public data of the City of New York |
| [FAA Digital Obstacle File](https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/dof/) | Measured tops of towers, masts, chimneys and pylons, which masts are painted in bands, and the aviation lights they carry | Public domain |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) LiDAR of New York City (2017), via the [public Entwine bucket](https://registry.opendata.aws/usgs-lidar/), and the 3DEP ground model | Setbacks of New York's towers, and the ground under them | Public domain (USGS) |
| Wikipedia's [lists of tallest buildings](https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_New_York_City) (New York City, Jersey City, Newark, New Jersey), read 2026-12-22 | Heights of 196 known towers, to check and correct the maps by (`tools/skyline/known.json`) | Facts only; the lists are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [ambientCG](https://ambientcg.com/) | PBR textures | CC0 |
| [Quaternius](https://quaternius.com/): Universal Animation Library | The clips of the two hawks that a visitor walks as (`models/walkers/`); file and page in [tools/walker/CREDITS.md](tools/walker/CREDITS.md) | CC0 |
| [Yale Bright Star Catalogue](http://tdc-www.harvard.edu/catalogs/bsc5.html), 5th revised edition (Hoffleit and Warren 1991; CDS V/50) | The 892 stars brighter than magnitude 4.5 in the night sky (`viewer/stars.json`, `tools/sky/build_stars.py`) | Public domain |
| Blender add-ons listed in [notes/ADDONS.md](notes/ADDONS.md) | Modelling helpers | GPL (not redistributed) |

Reference photographs, including Joe's own campus photos, guide the modelling but are never committed. Where a photo disagrees with OSM, LiDAR or the ortho, the photo wins.

## Licence

- **Code** (scripts, viewer, tools, CI): [MIT](LICENSE).
- **Models and written content** (GLB tiles, released .blend files, notes, renders): [CC BY 4.0](LICENSE-CONTENT). Credit "Joe Amditis, Campus explorer" and keep the OpenStreetMap, Overture Maps and Microsoft Building Footprints attributions, since parts of the geometry are derived from that ODbL data.
- **The university's crest** (`viewer/crest.svg`, `favicon.svg`, the icons and `social-card.png`) is the icon file of [montclair.edu](https://www.montclair.edu/), unchanged. It is a mark of Montclair State University and neither licence here covers it: leave it out of a copy of this project for another place, and do not alter or redraw it.
- **Fonts of the cards** (`models/kit/fonts/`): cut from [Besley](https://github.com/google/fonts/tree/main/ofl/besley) and [Abril Fatface](https://github.com/google/fonts/tree/main/ofl/abrilfatface), under the SIL Open Font License 1.1, whose texts lie beside them.
- **Letters of the Café Diem sign**: outlines made from [Norican](https://github.com/googlefonts/NoricanFont), copyright 2011 The Norican Project Authors, SIL Open Font License 1.1. The site holds the shape of the sign and no font file.
- **Pictures of the cards** (`models/kit/cards/`): each has its author, license and source in `viewer/cards.json`. One is an exception: `joe-amditis.webp` is the [GitHub profile picture](https://github.com/jamditis) of Joe Amditis. That picture is not under this repository's license.
- **The picture on the wall of room 2012** (`models/kit/art/hoeweler-2022*.webp`), and the part of it on a card (`models/kit/cards/hoeweler-artwork.webp`): [Michael Hoeweler](https://michaelhoeweler.com/), "10th Anniversary Celebration Art", 2022, made for the 10th anniversary of the Center for Cooperative Media. © Michael Hoeweler. It is not under this repository's license: do not take it from here or use it in another place.
- **Vendored libraries** in `vendor/` keep their own MIT licences.

Map data © OpenStreetMap contributors. Far-field building footprints © Microsoft (ODbL). New York's towers and the buildings before them © OpenStreetMap contributors, Overture Maps Foundation (ODbL). Created by [Joe Amditis](https://github.com/jamditis).
