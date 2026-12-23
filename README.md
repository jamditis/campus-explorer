# Campus explorer

Open 3D models of New Jersey college campuses, built in Blender from free public data, with a browser viewer you can orbit, fly and walk through. Montclair State University is the first campus.

**Live viewer:** https://jamditis.github.io/campus-explorer/

Anything inferred rather than measured is marked UNVERIFIED in the notes and in object names.

## What's here

```
index.html, app.js, look.js,    Static three.js viewer (no build step), served by GitHub Pages
style.css, viewer/              (viewer/ holds the modules; see docs/VIEWER.md)
trees.js                        Per-tree level of detail (near trees in full, middle versions with fewer twigs, far trees as simple crowns)
models/main/                    The campus as meshopt-compressed GLB tiles (160 m squares), one snapshot label per tile
                                (labels/); the site build (tools/web-export/site.sh) adds far versions, shared files, manifest
vendor/                         three.js r170, GLTF loader, meshopt decoder, three-mesh-bvh (MIT)
blender/
  smoke_test.py                 Headless Blender check that CI runs on a tiny generated scene
  scripted/                     Scripted builds of whole areas from plan files, one folder per area
                                (southwest/, northeast/); see its README.md
  montclair-state/scripts/      Archive of the bpy scripts used to build the Montclair State scene,
                                one folder per working session (historical, run inside Blender 4.5)
tools/
  web-export/                   Blender → GLB tile export, leaf tinting, far versions, land cover, manifest
  evidence/                     Fetch free public evidence for an area (ortho, LiDAR, OpenStreetMap) and draw it
                                with a metre grid, with plan files and the published tiles over it
  places/                       Builds viewer/places.json (names and positions) from OpenStreetMap
  viewer-test/                  Headless smoke test and the screenshot tool (shots.mjs)
  ci/                           Repo guard and viewer reference checks used by CI
tests/                          Unit tests for the viewer's pure modules (node --test); tests/py for the
                                scripted builds' plan geometry (python3 -m unittest discover -s tests/py)
notes/
  UNIFY_SWEEP.md                Ranked breakage and wobble list, worst first, with status
  BOUNDARY.md                   How the modelled area was chosen and extended
  DATA.md, ADDONS.md            Data inputs and the free Blender add-ons used
AGENTS.md                       Operating rules for AI coding agents (also CLAUDE.md, CODEX.md, GEMINI.md)
```

The `.blend` models are not in git. Each day's model is attached to a [GitHub Release](https://github.com/jamditis/campus-explorer/releases) instead (about 340 MB per file).

## Using the viewer

Open the live link, or run it locally:

```sh
npm ci --prefix tools/web-export && tools/web-export/site.sh   # builds _site/: far versions, shared files, manifest
python3 -m http.server 8000 --directory _site
# then open http://localhost:8000/
```

The campus is one scene. The nearest tiles load first and the rest stream in while you look around.

- **Orbit, fly, walk.** Mouse and keyboard, touch sticks on a phone, or a gamepad. Walk follows the modelled ground, climbs steps and slides along walls. Press `?` for the full list of controls.
- **Find a place.** Search any named building, lot or field and fly to it. Labels and a minimap drawn from the model keep you oriented. Names and positions come from OpenStreetMap.
- **The campus as it is now.** It opens at the time and in the weather it is in Montclair: after dark with the lamps and windows lit, in rain when it rains. The weather is the National Weather Service's newest report from the airport in Caldwell, 4 miles away.
- **Real sunlight.** Pick a date and time: the sun sits where it really is over the campus. After dark every lamp lights its walk and the windows are lit room by room.
- **Weather to choose.** Clear, cloudy, overcast, rain, storm, snow or fog, each easing into the next: puddles on the lots, snow on the roofs, fog in the valley, a rainbow when rain clears under a low sun.
- **Measure.** Click points on the model for distance, horizontal run, height difference, slope and bearing. The values are taken on the model.
- **Tour.** A guided tour of the main buildings.
- **Film.** A slow screensaver (N, or by itself after 30 seconds with no input) in four programmes: a clear evening, a rain front, fog that lifts and a snowy January day, at the real sunset or sunrise. Long lenses set the campus before Manhattan, a train comes in, the lamps come on; between them flyovers and walks that differ each time. Any input stops it and gives the view back.
- **Clocks.** The clocks on University Hall's tower and on the tower of the NJ Transit deck show the time of the campus: the real one, or the one you pick.
- **Trains.** NJ Transit's weekday trains run past the campus at their timetable times, by the clock in Montclair. The panel shows the next one; Watch takes you to the platform.
- **Share.** The address bar always holds a link to the exact view; Photo saves a picture.
- **About this map.** The `i` button at the bottom right (or `I`) opens the credits, the latitude, longitude and NAVD88 elevation of the view, the frame rate and triangle count, the lite mode switch on a phone, the date the model was updated, and notes on how it was made.

The viewer draws only when something changes, redraws shadows only when they move, and lowers the resolution while the view is moving on a slow GPU. Quality has three levels. On a phone the lite profile keeps only the tiles near the view in memory and shows light far versions of the rest, with their trees, on the real ground.

## How the models are built

- **Blender 4.5 LTS**, CPU-only, scripted with `bpy`. Each working session saves a backup, makes targeted edits, renders checks and records what changed.
- **Layered builds.** A new section starts as a hybrid layered build (terrain, paving, curbs, buildings, planting), then unification passes stitch the seams. Areas that are already fine-tuned are not rebuilt.
- **Wobble-free edges.** Curbs, walks and lot edges are straight runs or true arcs fitted to the aerial, flush with their neighbours.
- **Soft light** and a physically based sky set from Montclair's latitude and longitude.
- **Web edition.** `tools/web-export/` splits the campus into 160 m tiles (main campus, plus north campus merged in at its real coordinates as `n_` tiles, so the viewer shows one scene), exports each in its own low-memory Blender process, and optimizes them with gltf-transform. Materials keep the model's colours and a category; the viewer lays tileable CC0 textures over them in world space, paints the lot markings from the model's own line work, and adds a sky, sun shadows, fog and (on High) ambient occlusion. Tiles stream in nearest-first, far tiles swap to lighter versions, lawn grass is reduced to tufts near the camera and trees become impostors with distance. See [docs/ROADMAP.md](docs/ROADMAP.md) for what is still missing. The [rendering playbook](docs/RENDERING-PLAYBOOK.md) connects visual feedback to modeling and browser checks, starting with roads and sidewalks.

## Refreshing the viewer after a day's modelling

On the modelling box, read-only against the `.blend` files, between modelling sessions (the script waits for the scene lock):

1. Run `SCENE=main SOURCE_VERSION=<session id> SOURCE_SAVED="<main save time, ET>" bash tools/web-export/build_web.sh` from this checkout, then the same with `SCENE=north`. Point it at a frozen copy of the main file (for example `montclair_state_ws214c.blend`) so a session can't change it mid-export. Before every Blender process it waits for the scene `.lock` to be free, and for the memory gate; a second run in the same work folder or checkout waits for the first to end. It plans tiles, exports each tile, fixes leaf UVs and tints, optimizes with gltf-transform (meshopt, webp, join, instance, no palette), composes the paint layers and writes one snapshot label per exported tile (`models/main/labels/<tile>.json`; the north run skips anything main already has and clips north terrain to where main has none). Far versions, shared images and geometry, `manifest.json` and `viewer/rooms.json` are not committed: the site build makes them. Every step works on a copy of `models/main` that replaces it only when the whole run passed, so a failed run publishes nothing; tiles no longer in the plan are pruned.
2. Leave `textures/` alone unless you are changing the CC0 set (credits in `textures/CREDITS.md`).
3. Build the site with `tools/web-export/site.sh` (the viewer-test tools serve `_site/` when it exists), then take the standard before/after screenshots with `node tools/viewer-test/shots.mjs tools/viewer-test/poses/standard.json <outdir> --compare` (needs Playwright and Chrome; [tools/viewer-test/README.md](tools/viewer-test/README.md)). `node tools/viewer-test/smoke.mjs` is an optional browser check of every mode and tool.
4. Commit `models/` (and any viewer changes) on a branch and open a PR. The `site` workflow (`.github/workflows/pages.yml`) builds the site from `main` after the merge with `tools/web-export/site.sh` (far versions, shared images and geometry, tree stand-ins, manifest) and deploys it to Pages; on a PR it builds without deploying. Run `npm ci --prefix tools/web-export && tools/web-export/site.sh` to build the same `_site/` locally.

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
| Public photographs of Montclair Heights station (Wikimedia Commons, CC BY-SA and CC0; subwaynut.com) and of Sprague Field (Montclair State athletics, May 2025 drone views) | Southwest build: what things look like (stand and press box form, field lettering, crossing gates, station fixtures). Looked at as reference only: no pixel of them is in the model or the repository | Their owners' rights are unchanged; not redistributed |
| [USFS Tree Canopy Cover](https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/) (NLCD, 2023), via the [MRLC](https://www.mrlc.gov/) web service | Tree canopy over the far view (`viewer/canopy.webp`, `tools/farview/build_farview.py`) | Public domain |
| [NLCD 2021 Land Cover](https://www.mrlc.gov/data/nlcd-2021-land-cover-conus), via the [MRLC](https://www.mrlc.gov/) web service | Built-up land and open water on the far ground (`viewer/farcover.webp`, `tools/farview/build_farview.py`) | Public domain |
| [ambientCG](https://ambientcg.com/) | PBR textures | CC0 |
| [Yale Bright Star Catalogue](http://tdc-www.harvard.edu/catalogs/bsc5.html), 5th revised edition (Hoffleit and Warren 1991; CDS V/50) | The 892 stars brighter than magnitude 4.5 in the night sky (`viewer/stars.json`, `tools/sky/build_stars.py`) | Public domain |
| Blender add-ons listed in [notes/ADDONS.md](notes/ADDONS.md) | Modelling helpers | GPL (not redistributed) |

Reference photographs, including Joe's own campus photos, guide the modelling but are never committed. Where a photo disagrees with OSM, LiDAR or the ortho, the photo wins.

## Licence

- **Code** (scripts, viewer, tools, CI): [MIT](LICENSE).
- **Models and written content** (GLB tiles, released .blend files, notes, renders): [CC BY 4.0](LICENSE-CONTENT). Credit "Joe Amditis, Campus explorer" and keep the OpenStreetMap and Microsoft Building Footprints attributions, since parts of the geometry are derived from that ODbL data.
- **Vendored libraries** in `vendor/` keep their own MIT licences.

Map data © OpenStreetMap contributors. Far-field building footprints © Microsoft (ODbL). Created by [Joe Amditis](https://github.com/jamditis).
