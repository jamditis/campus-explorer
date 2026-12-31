# Viewer architecture

How the browser viewer is put together, and the contract its modules follow. Read this before you change `app.js`, `look.js` or anything in `viewer/`.

## Rules

- No build step. Plain ES modules. Libraries are vendored in `vendor/` and resolved by the import map in `index.html`. No CDN, no bundler, no npm dependency at run time.
- One campus, one scene. The viewer loads every tile listed in `models/main/manifest.json` into a single world. There is no scene switch. The export merges the source `.blend` files (see "One campus" below). The owner's exception ([PR #741](https://github.com/jamditis/campus-explorer/pull/741)) is Bloomfield, with the university's campus there: the same scene, squares of `models/bloomfield/` fetched only when the visitor goes there, Montclair's groups hidden until the way back.
- `models/` is generated. The viewer reads it and never changes it.
- Modules in `viewer/` that do pure maths or data work must not import `three`, so `node --test` can run them without a browser.
- Anything the viewer infers instead of reading from the model or from a cited source is marked as such in the interface, in plain words a visitor understands ("approximate", "read off a plan, may be a little off"); the word UNVERIFIED itself stays in object names, data notes and PR text, never on screen.
- Interface text is sentence case, plain words.

## Coordinates

| Frame | Axes | Notes |
|---|---|---|
| Blender (model) | +X east, +Y grid north, +Z up, metres | `(E - E0, N - N0) * 1200/3937` from EPSG:6527 (NAD83(2011) / New Jersey, US survey feet). Origin `E0 = 575880`, `N0 = 738340` ftUS. Z is NAVD88 metres. |
| three.js (viewer) | +X east, +Y up, **-Z grid north** | glTF export maps Blender `(x, y, z)` to `(x, z, -y)`. |

Every tile uses the same origin, whichever Blender file it came from. Grid north is about 0.2° east of true north on campus; `viewer/geo.js` has the exact value. Compass bearings in the interface are degrees clockwise from true north.

## Files

```
index.html          Static page: canvas, panel, import map
style.css           All styles (one file)
app.js              Entry. Builds the renderer and the `app` object, runs the frame loop, wires modules
look.js             Sky, sun, shadows, haze (fog), world-space textures, paint, screen-size culling, quality levels
viewer/geo.js       Pure. Local metres <-> EPSG:6527 <-> WGS84 latitude/longitude, grid convergence, formatting
viewer/sun.js       Pure. Solar azimuth and elevation for an instant and a place (NOAA equations)
viewer/clock.js     The time the campus shows while nobody has chosen one: the clock's (see "The campus as it is now")
viewer/clocks.js    The clocks on the towers show the time of the campus (see "Tower clocks")
viewer/flags.js     The flags fly in the wind of the weather; the cloth in flags-math.js (see "Flags")
viewer/water.js     Lakes, ponds and pools: waves that run with the wind, the sky and the woods mirrored; the waves in water-math.js (see "Water")
viewer/clocks-math.js Pure. Where a clock's hands stand at a moment, and how a hand turns about the middle of its dial
viewer/weather-now.js The weather in Montclair now, from the National Weather Service: the one other host the viewer asks
viewer/weather.js   The weather: which one, how far a change has come, what the ground keeps of it, when to draw (see "Weather")
viewer/weather-math.js Pure. The seven weathers as numbers, how one eases into the next, the light, the ground, the storm
viewer/weather-glsl.js Pure. The weather's shader text and where it goes in three's chunks
viewer/aside.js     Work beside the page: jobs of a tenth of a second and more done in a worker (`aside-worker.js`; the jobs in `aside-jobs.js`, those of a second and more in `aside-steps.js`)
viewer/drop.js      The highest surface under a point on the detail levels, which have no collision tree: for the readout and the labels
viewer/noise-math.js Pure. The random number of a cell for every value noise in the shaders (clouds, far crowns, roof clay, wet, snow), in whole numbers:
                      one from a sine rounds another way on the two sides of a cell's edge on some phones, and shows as straight lines
viewer/precip.js    Falling rain and snow, and splashes; loaded with the first rain or snow
viewer/weather-sound.js Rain and thunder, from recordings; loaded with the first rain
viewer/tree-grow-math.js Pure. How each species grows at three ages, a tree of it as triangles (bare, or its wood under leaves), which form stands for a tree of a tile, and where in a tile such trees stand
viewer/crown-math.js Pure. The leaves of a grown tree: sprays on its last twigs, how open the crown is at each of them, their cards as triangles, the greens of the species
viewer/leaf-math.js Pure. The leaf pictures, drawn in code: one atlas of sprays for all species, whose smaller pictures cover the same share
viewer/leaves.js    How those leaves are drawn: texture, geometry, and the shader parts (shape, sway, light, shadow) as functions on a material
viewer/growntrees.js The trees near the eye: grown in a worker after the first view, their meshes in leaf and bare, both by what the day asks for
viewer/season-math.js Pure. For a day of the year and a species: the share of the leaves that is down, and the colour of the rest; the same for the woods beyond (see "Trees and shrubs")
viewer/haze-math.js Pure. Aerial perspective: how much colour survives a distance, the haze colour from the sky
viewer/triplanar-math.js Pure, with its GLSL. Which sides of a surface the ground and wall shader reads its pictures from
viewer/lamp-math.js Pure. Which glass is a lamp and how high it hangs, one point per post, the map of the light they throw, which of a tower's red lamps flash and when
viewer/beacons.js   The red obstruction lamps of the TV tower: their glow, and the clock that makes some of them flash (see "Night sky")
viewer/lamp-glsl.js The shader text that lights every material from that map
viewer/window-math.js Pure. Which panes of glass are one room, and which rooms are lit at an hour of the night
viewer/land-math.js Pure. How a piece of the land round the campus is drawn and hit: by the size of the whole mesh it is cut from
viewer/level-math.js Pure. Which of its detail levels a thing is drawn with: the coarsest whose error is under half a pixel
viewer/farview-math.js Pure. Where the far view's maps lie in the viewer frame, how a cover share becomes crowns, and
                    the far ground's colours
viewer/skyline.js   New York on the horizon (models/main/skyline.glb) and the plain before it (models/main/plain.glb): their
                    two materials, and what sun, hour and weather change
viewer/skyline-math.js Pure. The skyline's numbers: windows lit by the hour and their picture, the picture of rows of houses
                    and trees, haze over a tower's height, masts, the sun mirrored in glass, lamps
viewer/skyline-glsl.js Pure. The skyline's shader text
viewer/crest.svg    The university's crest: the icon file of montclair.edu, unchanged (README.md "Licence"). Never redrawn or recoloured
viewer/canopy.webp  Generated by tools/farview/build_farview.py from the USFS Tree Canopy Cover (public domain)
viewer/farcover.webp Generated by tools/farview/build_farview.py from the NLCD 2021 Land Cover (public domain)
viewer/sky-math.js  Pure. Sidereal time, star coordinates to the local horizon, the moon's position and phase, star colour
viewer/sky.js       The night sky: the bright stars and the moon at their real positions for the time shown
viewer/stars.json   Generated by tools/sky/build_stars.py from the Yale Bright Star Catalogue (public domain)
viewer/schedule.js  Pure. Tile load order for a focus point and view direction
viewer/near-math.js Pure. Which tiles are in memory in full: the ring round the visitor, the way ahead, what the film shows next, the cap of the memory, and what a tile holds
viewer/texshare.js  Pure. What tiles share: one texture per image, its URI and its bytes; one material for equal ones; what a tile that leaves may free
viewer/pictures.js  The pictures of the tiles between file and GPU: decoded once, let go after the upload, back after a lost context
viewer/permalink.js Pure. View state <-> URL hash
viewer/places.js    Pure. Search and nearest-place lookups over places.json
viewer/cat.js       Pure. Material category corrections, and which see-through materials are not glass
viewer/tone.js      Pure. Base colour corrections for materials whose texture the export dropped
viewer/*-math.js    Pure. The arithmetic of hud, labels and measure, split out so it can be unit tested
viewer/find.js      Pure. The search over both places: names, and from search.json addresses, streets, corners, shops
viewer/finder.js    The one finder behind the search box and the directions' picker (app.finder); loads search.json with the first search
viewer/search.json  Generated by tools/places/build_search.py: addresses from New Jersey's address points (NJOGIS), streets, corners and shops from OpenStreetMap (ODbL)
viewer/places.json  Generated by tools/places/build_places.py from OpenStreetMap (ODbL), with the university's names and short names (NAMES, OTHER_NAMES)
viewer/paths.json   Generated by tools/places/build_paths.py: the walkable path graph (OSM, ODbL) with slopes (USGS 3DEP)
viewer/paths-blocked.json Generated by tools/viewer-test/routecheck.mjs: the edges of paths.json a walker cannot follow on the model
viewer/tracks.json  Generated by tools/places/build_tracks.py: the railway's track lines (OSM, ODbL) with rail-top heights and stops
viewer/pose-math.js Pure. Where a move to a place ends: target on the ground, camera above the ground or roof under it
viewer/flight-math.js Pure. The soft flight limit around the campus
viewer/trees-math.js Pure. What a tile's file says of a tree as one record; far-field trees grouped in ground cells
viewer/trees-find.js Takes the trees out of a tile's scene before it is decorated
viewer/pick-math.js Pure. How far past the edges of the picture a pick of trees looks, more the way the camera turns, and until when it holds
viewer/tuft-math.js Pure. The grass tufts near the camera: each at a place of its own in the world, what is known of the ground there
viewer/shadow-math.js Pure. Where the box of the shadow map lies, how wide it is, when it moves; what stands in the scene, when a view rests
viewer/treelod-math.js Pure. Where a tree goes over from its meshes to its card, and how long it takes; thinned shrub cards
viewer/treecards-math.js Pure. Which picture a card shows, which one a land-cover tree borrows, the green of each species
viewer/treecards.js The cards of the trees: their shader, their light, the change-over that they share with the meshes
viewer/treecards.json, treecards*.webp Generated by tools/treebake/bake.mjs from the grown trees: the cards' pictures (cover, tone, openness; without leaves)
viewer/plant-math.js Pure. The two lighter versions of a bed plant and their distances
viewer/rooms-math.js Pure. Interior volumes, the camera's floor, which room labels show, rooms as search places
viewer/rooms.json   Built by the site build (tools/places/build_rooms.py) from the scripted interior plans: volumes and room numbers; not committed
viewer/doors.json   Built by the site build from models/main/doors/<tile>.json (tools/web-export/doors_index.py): one record per entrance door; not committed
viewer/indoor.json  Built by the site build (tools/places/build_indoor.py) from the same plans: the walking graph inside each building; not committed
viewer/service.js   Pure. Which trains stop at the station on a date, what the live news makes of them, the panel's next-train line
viewer/service.json Generated by tools/places/build_trains.py from NJ Transit's open schedule (GTFS): the timetable of every date
viewer/live-trains.js Asks the relay (tools/live-trains) how late the trains are; the relay's address
viewer/trains-math.js Pure. The day's trains from the timetable, how each runs and stops, how it takes up new times, where its cars stand on the track
viewer/ride-home.js The way back from Bloomfield by train: the stops to choose from, beside a train that stands there
viewer/ride-film.js The film of every trip between the places, its loading screen: shots of a train, the place at a cut
viewer/ride-scenes.js Pure. The shots of the film: which train of the timetable, from where, and where the camera looks
viewer/trains.js    The trains: draws them, decides when they need a frame, the panel's next-train line and Watch
viewer/train-model.js The shapes of the coach, cab car, locomotive, bogie, door leaf and pantograph, built in code
viewer/train-paint.js Where things are on the real cars, in metres with their sources (`PLAN`), and the sheet of windows, letters and stripes, drawn in code
viewer/world.js     Streams GLB tiles, brings the files of the detail levels, owns the collision index (BVH built part by part, ahead of a walker and on demand), ray casts
viewer/levels.js    The lighter levels of the campus's squares: which file comes and goes, and which version each cell of 80 m draws
viewer/land-levels.js The lighter levels of the ground round the campus, on the full profile: which one each piece draws, and which files come
viewer/square-math.js Pure. The rules of levels.js: squares and cells from the manifest, what a cell draws, asks for, and how rough it looks; order and cap of the files
viewer/solids-math.js  Pure. The solids filed by ground cell, a big mesh taken apart for its collision, which solid a walker comes to next
viewer/still.js     The tiles stand still: no matrices made and no walk for them in a picture
viewer/scenery.js   Tree level of detail, far trees, land cover on the far ground, grass tufts
trees.js            Which tree stands where, and what draws of it: grown meshes near the eye, its card past the change-over;
                    the trees of the land beyond; thinned shrub leaf cards
viewer/plants.js    Bed plants (`SW_clump_*`): whole, or one of two lighter versions, or none, by distance and view
viewer/input.js     Keyboard, pointer lock, touch sticks and gamepad -> one intent object
viewer/player.js    Fly and walk movement, collision, first and third person camera
viewer/avatar.js    The walking character in third person (models/walkers), loaded with the first walk; avatar-math.js: how its clips mix (pure); screech.js: what only Screech does
viewer/follow.js    Follow me: the phone's GPS position and compass drive walk mode
viewer/sensorlog.js With ?sensors=1, Follow me's raw compass and GPS values, saved as a file on the device (#271)
viewer/landing.js   Where a walk from a view above begins: on the ground, on the way to the entrance, never on a roof
viewer/route.js     Walking directions: pick a place or room, route along viewer/paths.json from the walker, on indoors to a room
viewer/nav.js       Navigation HUD: route ribbon on the ground, direction arrow, next turn and the one after, distance and time, arrival
viewer/nav-marker.js The marker over the end of the way, or at the side of the screen to turn to
viewer/canvas-texture.js Small textures drawn once on a 2D canvas kept in main memory (route chevrons, lamp glow, tower dot)
viewer/hold.js      Downloads the first view does without, held on lite until the walker stands or the view needs them
viewer/fit.js       Texture size limits of the lite profile: a big image resized once before its first upload
viewer/bitmap.js    Images for textures, decoded off the main thread while they load, not at the first draw
viewer/nav-math.js  Pure. Progress along a route, its turns, their words and what stands by them, the arrow's angle, the marker's place
viewer/route-math.js Pure. The path graph, snapping to it, A* to a place's entrances, walking time
viewer/indoor-math.js Pure. The indoor graphs, the walk inside a building, the route to a room
viewer/ground-math.js Pure. What counts as walkable ground, and the scan down to it (world.groundAt)
viewer/follow-math.js Pure. Phone orientation to a view direction, GPS fixes to a smooth track, magnetic declination, the course check (#271)
viewer/camera.js    Eased camera moves (flyTo)
viewer/pace.js      Pure. The loop's pace: the screen's refresh, even rates, the resolution of a moving picture, sleep when nothing is due
viewer/glide-math.js Pure. How a drag runs out at any frame rate, and how far the picture moved between two camera poses, in pixels
viewer/view-owner.js Pure. Who drives the view: one owner at a time (tour, measure, film, follow me), take and release
viewer/offline.js   Registers the offline cache (sw.js) after the first view, sends it the model budget; ?sw=0 removes it
sw.js               Service worker: app shell per version, model files up to a budget (docs/STATE-MACHINES.md "Offline cache")
viewer/tour.js      Guided tour
viewer/draw-count.js Pure. The triangles of a whole frame, all its passes together, for the stats line
viewer/upload.js    New tiles go to the graphics chip in steps, before they join the scene; its line is pure
viewer/again.js     The picture just drawn, once more with one material for all: the normals for the soft shadows in corners (High)
viewer/parts.js     One draw for many parts: plain solid meshes of all tiles in shared buffers (pages), one set for each kind of material
viewer/slots.js     Pure. Room in a page: taken by a part, given back when its tile goes
viewer/compile.js  Shader compiles that always settle (tiles, the film's joins): ready, gone or 30 s, never a throw. shadeOf(scene): the target for shadow materials, which three.js compiles for the lights of the scene
viewer/cinema.js    Film: the idle screensaver; plays a programme shot by shot (light, weather, train, lens), starts after 30 s idle
viewer/film-shots.js Plain data. The film's library of shots, and its programmes: the hours and weathers of a film
viewer/film-plan.js Pure. Draws each film anew from the library and the campus data: near the visitor first, then the whole campus, what was not seen first
viewer/cinema-math.js Pure. The film's shots made from the campus data, poses, the train, idle gate, restore
viewer/shot-math.js Pure. A planned camera move: splines walked by length, eased speed, lenses; the teaser uses it too
viewer/hud.js       Compass, scale bar, minimap; the position readout in the info panel
viewer/map-picture.js The minimap's pictures: the model from above, toned as the canvas is, its pixels read back without a wait
viewer/labels.js    Place labels drawn over the 3D view
viewer/measure.js   Distance and height measuring tool
viewer/sound.js     Ambient sound: opt-in recordings of birds, insects, traffic and wind, mixed by the sun, height and streets
viewer/sound-bed.js One recording that runs on in passages picked at random, so nothing repeats
viewer/sound-math.js Pure. The ambient mix: layer gains and their swells, passages, rain, distance to the nearest street
viewer/sound/       The recordings (Opus in WebM, AAC in M4A) and CREDITS.md (sources, licences, how they are cut)
viewer/ui.js        Panel wiring, search box, keyboard shortcuts, help, toasts, share link
tests/              node --test unit tests for the pure modules
tools/viewer-test/  Headless browser smoke test and the screenshot tool (shots.mjs)
```

## The `app` object

`app.js` builds one object and passes it to every module factory (`createHud(app)` and so on). Modules talk to each other only through it.

```js
app = {
  THREE, renderer, scene, camera, canvas,
  controls,          // OrbitControls; enabled only in orbit mode
  look,              // see look.js
  world,             // see viewer/world.js
  input,             // see viewer/input.js
  player,            // see viewer/player.js. player.guide = { x, z, look } makes walk mode glide to (x, z) (follow me)
  walker, wear(id),  // the character of third person ('hawk', 'hoodie', 'tee', 'screech'), kept on the device; wear(): bring it in. Event `walker`
  follow,            // viewer/follow.js: { start(), stop(), active }
  route,             // viewer/route.js: { go(place, { stepFree }), clear(), current, graph }
  places,            // array from viewer/places.json, limited to places a tile covers (set before the `places` event)
  rooms, roomPlaces, // viewer/rooms.json parsed ({ volumes, rooms }), and its rooms as places (kind `room`); set before `places`
  state,             // { mode: 'orbit'|'fly'|'walk', view: 'first'|'third', ready, complete }
  bounds,            // THREE.Box3 around the campus tiles
  home,              // Vector3 (x, z) where the first view is centred
  sun, time,         // { azimuth, elevation } in degrees (true north), and { date, preset, live }
  live,              // the campus opens as it is in Montclair now; false with ?live=0. See "The campus as it is now"
  setTime(date), resetTime(), followTime(), putTime(time), // a moment, the default afternoon, the clock, an `app.time` from before. setTime(date, { step: true }): one of many small steps of a time lapse; `sun` carries it as detail.step
  openTime(), openWeather(opts), // the time and the weather the campus opens with
  setLens(deg, { near, ease }), // a lens and near plane of the film's own, at once; null gives the mode's back
  refreshView(),     // trees, detail levels, grass and shadows for the camera as it is now, not at the next look round (a cut)
  on(type, fn), off(type, fn), emit(type, detail),
  invalidate(),      // ask for a redraw; the loop draws only when something changed
  redraw(),          // ask for one plain frame (no forced cull, no new shadow map): something that moves by itself, a train. False on a slow GPU that needs a rest first: ask again
  setMode(mode), setView(view),
  flyTo(pose, opts), // pose = { position: Vector3, target: Vector3 }; resolves true, or false if interrupted.
                     //   opts.land: on arrival, once the tiles there are in, re-set the height (see "Moving to a place");
                     //   it resolves after that step
  placePose(place, from), // the pose a move to a place starts from: along the heading, or 'southwest' (the tour)
  hold,              // viewer/hold.js: run(fn) calls fn now, or once the first walk view is up on lite; opened by ui.js
  limit,             // the flight limit { x0, x1, z0, z1, y1 } (see "Flight limit"), null before the manifest
  renderPlain(camera, target), // draw the whole campus with another camera into a render target (minimap), always in the light of a clear day; undoes view culling for it.
                               // The fog stays in the scene with no strength, and a target marked `isXRRenderTarget` gets the canvas's tone and encoding, so the view's own programs draw it
  goToView(view), openView(view), // the view of a link (permalink.js) at once: in the place that is shown; in its own place, gone to first
  goToFound(place, { map, walk }), // to what the search found, in its own place, gone to first
  goToPlace(place),  // fly to a place from places.json; emits `place`. A room: glide to its floor, then walk there
  overview(), topView(),
  isIdle(),          // true when the camera has been still for a moment
  view,              // who drives the view (viewer/view-owner.js): .owner is null (the user), 'tour', 'measure', 'film', 'follow' or 'ride';
                     //   .define(name, { stop, mode, userDriven }), .take(name), .release(name). See "View owner"
  focus(out),        // point of interest: orbit target, or the camera position in fly and walk
  heading(),         // camera bearing, degrees clockwise from true north
  toast(text),       // short status message
  say(text),         // tell a screen reader only (a hidden status line): what the screen already shows elsewhere
  treesNear(x, z, r), // tree crowns (and trunks) within r metres (trees.js crownsNear): not in the collision; the film's checks
  treesIn,           // asked last before the cover lifts (viewer/ui.js): lays out the trees whose lists came, and tells whether the cards' pictures are in, or their load has failed
  season, setSeason(on, { keep }), // whether the trees follow the day shown (viewer/season-math.js), as the page opens; off: summer green. Event 'season' { on }
  sound,             // viewer/sound.js: { state, on, toggle(), readout(), context, output }
  weather,           // viewer/weather.js: { name, names, amount, by, state, ready, set(name, { seconds, by, after, amount, wind }), hold(t), step(dt), clock(now), wind(now), keep() }. See "Weather"
  weatherNow,        // viewer/weather-now.js: { follow(opts), on, asking, report }. See "The campus as it is now"
  clocks,            // viewer/clocks.js: { count, forget(root) }. See "Tower clocks"
  sinceInput(),      // seconds since the last input: what moves by itself rests after a while
  finds,             // viewer/finds.js, set once it loads after `scene:ready`: { finds, here }
  trains,            // viewer/trains.js, set once it loads after `scene:ready` (null if its data failed): { now, plan, clock(), watch(), setClock(text), film(second, { held }) }
  batteryLow,        // lite profile on a battery at 20 % or less and not charging (Battery API): no idle sway, no idle film
}
```

### Events

| Event | Detail | When |
|---|---|---|
| `frame` | `{ dt, time }` | Every run of the loop, before drawing: about 60 a second, 15 when nothing has asked for a picture for a while (see "Drawing on demand"). Keep handlers cheap. `dt` in seconds, at most 0.1. |
| `camera` | none | The picture has moved since the last frame, by 0.05 pixel or more. |
| `fly` | `{ by }` | A module asked for a camera move (`app.flyTo`, or a jump to a share link). `by` is the asking module's name or null. The tour stops on a move that is not its own. |
| `drawn` | none | A frame was drawn. |
| `scene:start` | `{ manifest, focus, base }` | The campus began loading. |
| `places` | none | `app.places` is ready. |
| `progress` | `{ loaded, total, tiles, count, first }` | Download progress in bytes and tiles. |
| `bytes` | none | A chunk of a detail level or of the light town came in (not counted in `progress`). |
| `scene:ready` | none | The first batch is in (the ground; for a shared view also the squares round it) and the view is interactive. |
| `tile` | `{ tile }` | One tile was added to the scene. Its objects stand still (`viewer/still.js`): three.js does not bring their matrices up again. A module that moves one writes its `matrix` and calls its `updateMatrixWorld(true)`, as `doors.js` (through `world.refit`) and `clocks.js` do. |
| `level` | `{ square, level }` | A file of a square's detail levels was added, or its download failed. |
| `scene:complete` | none | What is asked for is in: the tiles near the visitor, or every one (`world.whole`). Sent again after `world.loadAll`. |
| `mode` | `{ mode, view }` | Navigation mode or walking view changed. |
| `jump` | `{}` | The walker leaves the ground by a jump, once for each. |
| `sun` | `{ azimuth, elevation, date, preset, live, step }` | The sun moved: once a minute while the campus follows the clock. `step`: one of many small steps of a time lapse (the film), so what costs a while can wait. |
| `weather` | `{ name, by }` | A weather was set (`app.weather.set`); the change itself takes some seconds. `by`: `live`, `link`, `film`, or null for the visitor. |
| `weather:now` | `{ on, asking, report }` | The campus began or ceased to follow the actual weather, or a report came. |
| `resize` | `{ width, height }` | The canvas size changed. |
| `place` | `{ place }` | The view is going to a place. |
| `room` | `{ id, root }` | A small room (`viewer/smallrooms.js`) stands in the scene, or is about to go (`root` null). |
| `travel` | none | A trip between Montclair and Bloomfield is over, there or not (`app.travelling` is true while it runs). |
| `walker` | `{ id }` | The visitor chose another character for third person. |
| `player:status` | `{ text }` | Walk mode status line (empty string clears it). |
| `player:unstuck` | `{ x, y, z }` | A walker who pushed 2 s without moving was put back on its last open spot (`viewer/unstick-math.js`), or a walker in the box of a parked car or another prop was put on the nearest free ground. |
| `stats` | `{ fps, triangles, scale }` | Once a second. |
| `toast` | `{ text }` | A short message for the user. |
| `say` | `{ text }` | Read out by a screen reader through a hidden status line (`#say`); nothing shows. Used where a card already shows the words (nav arrival). |
| `cinema` | `{ running }` | The film started or stopped. |
| `view` | `{ owner, previous, reason }` | The view changed hands (`app.view`): reason `take`, `release`, `move`, `mode` or `input`. |
| `route` | `{ route, place, stepFree }` or null | Walking directions were set or cleared (viewer/route.js). |

### Drawing on demand

How often and how sharp a moving view is drawn is `viewer/pace.js` (docs/STATE-MACHINES.md "Frame loop"): an even 60 pictures a second on 60 and 120 Hz screens; on a device that cannot hold them first a lower resolution, if that makes its frames shorter, then an even slower rate down to 30. A hitch now and then changes neither. A still view is always sharp. `window.__campus.pace` shows the measured `refresh`, the `interval` from picture to picture (ms) and the `step` of the resolution.

The loop does not draw when nothing changed, with four exceptions: a train in view that moves (see "Trains"), weather that moves (see "Weather"), flags and water that are seen to move (see "Flags" and "Water"), and in a storm the idle tree sway (see "Tree sway"), which redraws a
still view 14 times a second (8 on the lite profile) for 2 minutes after the last input. If a module changes something visible that is not the camera (adds a mesh, moves a marker), it calls `app.invalidate()`. That also wakes the loop, which sleeps between two looks when a view has stood still for 15 s: a handler of `frame` is then called about 15 times a second, so whatever must start at once calls `app.invalidate()` or `app.redraw()` from its own event or timer. `app.invalidate(true)` is the lazy form for changes that can wait a moment, such as a tile that arrived: on a slow GPU the redraw is put off for a few frame times so that loading is not held up by drawing. DOM overlays do not need it.
While `app.covered` is set (the loading overlay is up, `viewer/ui.js`, or the film's still hides the next shot as it loads, `viewer/cinema.js`) nothing is drawn.

## `world`

```js
world.tiles                      // [{ file, center: [x, z] | null, bytes, state, root }]
world.raycast(origin, dir, far, { builtOnly, bigOnly })  // -> { point, normal, distance, object } | null. World space. Solid meshes only.
                                 //    builtOnly: use only BVHs that already exist (never stalls a frame, may miss)
                                 //    bigOnly: wide surfaces only (ground, paving, roofs)
world.groundAt(x, z, fromY, opts) // -> y | null. The walkable ground: the first surface at or below fromY (default: above everything)
                                 //    a person can stand on (viewer/ground-math.js: normal y at least 0.45, not a tree's bark or branches).
                                 //    Every ground-height lookup goes through it; the walker's collision (player.js) uses raycast. A read for a walker starts CLIMB (1.5 m) over its feet,
                                 //    so a roof, a wall top or a canopy over the point is never reached
world.groundsAt(x, z, opts)      // -> [y, ...]. Every walkable surface at (x, z), highest first: ground, deck levels, floors, landings, a flat roof
world.topAt(x, z, opts)          // -> { y, ny, name, mat, cat } | null. The first surface from the sky down at (x, z): object and material names
world.roughGroundAt(x, z)        // -> y | null. The same where the full tiles are not in: on the last level of the square, within 1 m (labels, the readout, the end of a flight)
world.pick(clientX, clientY)     // -> same as raycast, through the camera; `rough` where the full tiles are not in: on the last level of the square then, within 1 m of the real surface
world.pickExact(clientX, clientY) // -> a promise of the same on the full tiles, which come first where they are not in (Measure); still `rough` when they do not come in 15 s
world.isLoaded(x, z)             // -> true when the tiles that cover (x, z) are in the scene, or failed 3 times in a row (they are still retried)
world.isReady(x, z)              // -> true when the tiles that cover (x, z) are in the scene (not only settled after failing)
world.addSolid(mesh), removeSolid(mesh) // a mesh outside the tiles (the finds' art, a standing train) that the walker and rays collide with
world.viewState()                // -> { ready, loaded, total }: the centred tiles in the camera frustum, all in (themselves, or their square stands without them as well as it will, also where the cap of a phone leaves no place for a finer level, or settled; a square's shrub leaves never hold it, shownInView in schedule.js) and their bytes
world.viewWaiting()              // -> { paused, pumping, urgent, tiles }: what holds viewState().ready. urgent: how many tiles are asked for first; tiles: each one in view not shown, with file, state, fails, got and bytes, far ('loading' or 'none') and farFails, and whether it is urgent. The smoke test prints it when the first view is late (#620)
world.prioritize(x, z)           // -> load the tiles that cover (x, z) next, and keep them for a minute after the last ask and the last of them came in, whatever the ring says
world.pictures                   // -> { files, here, sent }: shared image files in use, textures whose picture the page still has, and those whose picture only the GPU has
world.startIn()                  // -> a promise: the squares round the walk's start are in, or have failed. Before the opening view stands it brings them ahead of that view's levels
world.warm(x, z, radius)         // -> a promise: every BVH within the radius built, 6 ms in a task
world.updateLevels()             // -> show in each cell of the campus what is right from here of what is in memory, and ask for what is missing; true when something changed
world.squares                    // -> the campus's squares: { at, tiles, errors, cells: [{ q, box, now }], files: [{ file, k, root }] }; `now`: 0 the full tiles, 1 to 3 a level, -1 nothing yet
world.levels                     // -> the files of the levels: { in, loading, waiting, cut, held, cap, land } (two counts, names, names, bytes, bytes); loading and waiting count those of the land too, land: how many of its pieces draw each level, the tile's own first
world.wholeLand()                // -> the ground round the campus as its tiles have it, until the function it gives is called (the minimap)
world.refit(obj)                 // -> collision boxes of the meshes under obj brought to where they are (doors.js after a leaf moves)
world.profile, world.whole       // 'lite' or 'full'; whether every tile is asked for, not only those near the visitor
world.loadAll()                  // -> every tile, for good; on lite also the one change to full (full versions of the light ones)
world.foresee(views, { only })   // -> bring what the film or the tour is about to show: [{ position, target, fov, later, around }] in place of the last ones (later: 1 the next shot, 2 what
                                 //    comes after; around: the ring round that place, not the picture alone; only: nothing beside those and the picture on the screen is needed). A phone does without
world.foreseen()                 // -> true when what those views need, but for the later ones, is in or will not come (failed, or no place under the cap)
world.groundFor({ position, target, fov }) // -> a function: whether something stands in all that this camera sees; it asks for the last detail level where nothing does
world.rest(on)                   // -> while on, nothing of the campus starts to load but what is asked for by name: another place has the line
world.early(x, z)                // -> a promise: the tiles over (x, z) are fetched and unpacked while another place is shown, for the way back; fails when one does not come
world.near                       // { ring, cap, held, waiting, cut }, or null when every tile stays: metres round the visitor within which the tiles are in full, the most and what
                                 //    the tiles in memory hold (bytes), the files asked for and not in, and those within the ring that find no place under the cap (viewer/near-math.js)
```

Leaf cards and instanced meshes (trees, lamps) are not solid. Rays and picks pass through glass. For the walker, glass is a wall, inside a building with rooms too: its entrance doors open (`doors.js`) and the doors inside stand open in the model. With no interior volumes (`?interiors=0`, a failed `rooms.json`, or before it arrives; read at each contact) all glass stays open. Instanced meshes, instanced window glazing among them, have no collision at all.

The solids are filed by ground cell of 32 m (`viewer/solids-math.js`), so a ray, a push of the walker's capsule or a check for unbuilt collision tests the boxes on its way and not all 8,000. A collision tree (BVH) is made of at most 3,000 triangles (`PART_TRIS`): a bigger mesh comes apart into compact parts the first time something needs its tree, a mesh of more than 60,000 triangles (`SPLIT_TRIS`) when it arrives, and each part has a tree of its own, so one is built only where someone is. A hit still names the mesh of the tile. Trees are built at three times: ahead of a walker, 3 ms in a frame, for what comes next within 60 m on the way (`buildAhead`; the sides count three times as far, what lies behind six times); in idle time, within 250 m of a view that has stood still for 400 ms (`warmIdle`); and when a ray or a push without `builtOnly` meets one that is not there yet. A flight builds none.

### The first picture

A visit that opens on the view from above gets, in this order: the scripts in one trip (`tools/web-export/preload.mjs`), the ground, the detail levels that the view is drawn from, the light town; then the picture. The full tiles round the walk's start and the levels out of view follow. A visitor who asks to walk before that gets the full tiles first (`world.startIn`). The maintainer asked for a faster and smoother viewer with no loss of quality (28 December 2026, recorded in [#727](https://github.com/jamditis/campus-explorer/pull/727)).

Measured on 28 December 2026 in headless Chrome with the draw calls left out, the median of three visits with an empty cache, before and after this order:

| | Line | First picture | Downloaded until then |
|---|---|---|---|
| Phone (412 by 915, lite) | 10 Mbit/s, 100 ms | 37.2 s, now 19.6 s | 37.8 MB, now 19.9 MB |
| Laptop (1440 by 900, full) | 50 Mbit/s, 25 ms | 17.2 s, now 11.4 s | 48.9 MB, now 35.1 MB |

The price: who taps Walk around campus on that phone line just after the picture has come waits up to 14 s for the full tiles; before, these came ahead of the picture. A tap in the first seconds takes as long as before (19 s). One visit each.

### Tiles near the visitor

The viewer holds the tiles near the visitor in full and lighter levels of the rest, on a phone (the lite profile) and on a computer (the full one), by one rule (`viewer/near-math.js`, "Detail levels" below; the states are in [STATE-MACHINES.md](STATE-MACHINES.md), "Tile loading"). Near is a distance, the ring, and the tiles together stay under a cap in bytes. The levels have a cap of their own:

| | Profile, `navigator.deviceMemory` | Ring | Cap | Levels |
|---|---|---|---|---|
| `SMALL` | lite, under 8 GB or not reported (every iPhone) | 120 m | 300 MB | 200 MB |
| `LARGE` | lite, 8 GB or more | 200 m | 600 MB | 260 MB |
| `DESK` | full, not reported (Safari, Firefox) | as far as this screen shows the full tiles, and 20 m | 900 MB | 400 MB |
| `ROOMY` | full, 8 GB or more | the same | 1,350 MB | 500 MB |

- **The ring of a computer** goes by the screen, for a square is drawn in full nearer than its level 1 is half a pixel off: on foot 192 m on a picture 1,080 pixels high, 240 m on 1,350, 384 m on 2,160; in orbit 278, 347 and 556 m. It lies round the eye, in orbit too, so all that the eye needs is in. A long lens (under 50 degrees, the film) counts for what it looks at only.
- **The caps of a computer** (counted with `node tools/viewer-test/nearcount.mjs SITE` from the files of 26 December 2026, for places on a grid of 40 m over the campus; count again when the campus has grown): a ring of 260 m holds 618 MB at half of them, 1,031 MB at nine of ten, 1,305 MB at the worst (x 20, z -900). The whole campus is 493 files, 105 MB, and 2,949 MB in memory; the ring at the start plaza, 164 files, 52 MB, 941 MB. A tile that finds no place is drawn from level 1. On foot on 1,350 pixels that happens at 22 % of the places under the cap of 900 MB and at none under 1,350 MB; on 1,800 at 42 % and 9 %; on 2,160 at 55 % and 22 %. Such a square is off by 0.71, 0.94 and 1.13 pixels at most under 900 MB, by 0.6 and 0.72 under 1,350 MB, where half a pixel is the rule. Measured in a browser on the campus of the day before, an eighth smaller, with caps of 900 and 1,200 MB (1,350 pixels, the still view after 60 jumps over the campus on foot, in flight and in orbit): no square in view is more than 0.6 pixels off or empty, under either cap.
- **On the way.** A computer has six tiles on their way at once, a phone three, by the metres that brought them into the choice: what is nearest to the visitor or to the place 5 s ahead comes first (`loadOrder`). While the opening view still waits for the town round the campus (from above), a computer has three on their way too, so that they do not take the line from it. Counted with the viewer's own rules on a clock, tiles and levels on one line of 50 Mbit/s, for a picture 1,350 pixels high at 60 a second: walking and running no square is more than 0.65 pixels off, at 40 m/s one is in 3 % of the pictures, by 0.8 at most. At 120 m/s 68 % of the pictures have one, 16 % one that is more than 2 pixels off, and the worst is 14; with the files already on the device 22 % and 0.1 %, the worst 2.9. A slower machine takes them in more slowly, for each picture sends 4 MB: at 20 pictures a second and 40 m/s it is 7 %, at 13 pictures 31 %, and 4 % have a square more than 2 pixels off. The clock is kinder than a browser: the same flights in one, with the graphics chip left out, on four slow processor cores and about 20 pictures a second, have a square more than 0.65 pixels off in 13 % of the pictures at 40 m/s, 1 pixel in 7 % and 2 pixels in 0.4 %; at 120 m/s, straight after the opening, 60, 57 and 43 %.
- **Every tile** comes, and stays, after Load full campus (in the panel; `world.loadAll`), with `?all` in the address (tools that need the whole campus ask so), with `?tiles=N`, and on a campus without levels.

- **What counts.** The arrays of a tile's geometry twice (the page keeps them beside the graphics chip's), its pictures once, decoded at the size they are drawn from and with their smaller copies, and a picture that tiles share once for all of them (`contentsOf`). Before a tile was ever in memory its bytes and the number of its shared pictures give a guess (`guessContents`). Not counted: the land, the town and the trees, which stay whatever the visitor does, and collision trees. A file of levels 1 and 2 counts its geometry once: it leaves the page when the graphics chip has it.
- **Where the caps come from.** Safari reloads a page that holds too much, so a small phone holds no more than it did under the rule before, the nine nearest files and two more left in memory: that rule came to 321 to 329 MB at its worst place. Under the small cap the nearest tile that finds no place is 80 m from one who stands and 76 m from one who walks, on a way round the campus; the squares ahead share the cap, so at a run of 12 m/s it is 66 m and on a flight of 40 m/s near the ground 37 m, each at a few places. The ring of 200 m comes to 499 MB at the most for one who stands (at x -40, z -320) and to 510 MB with the place ahead of a runner; what stays in behind them comes on top, up to the large cap. Measured on the tiles of 24 December 2026.
- **No place under the cap.** The nearest tiles come first, and the first that finds no place is the last to be asked for: a level of its square stands. `node tools/ci/phone_tiles.mjs` fails when what stands on one square alone comes to more than the small cap.

### To the graphics chip

three.js sends a mesh and its pictures in the first frame that draws them. So the first turn round on the plaza sent 37 MB in one frame on a phone and 156 MB on a laptop (counted on a WebGL context that only counts, `tests/fake-gl.mjs`), and the view stood still for it. `viewer/upload.js` sends all of a tile before the tile joins the scene, in steps (the pace is in [STATE-MACHINES.md](STATE-MACHINES.md), "Tile loading"); a level of its square, or the land, stands until then. A picture goes by `renderer.initTexture`. A mesh goes by one draw of the mesh itself into a target of one pixel, with one plain material that reads what the tile's materials read and puts every corner out of the view: three.js has no other way to send it, and no shader of the tile is built for it. That draw has a scene of its own, without light, shadow or cover, and leaves `renderer.info.render` as the last picture set it, all but the frame number.

- What goes this way: full tiles, detail levels, the light town. What does not: the trees, the grass, the category textures and maps of `look.js`, trains, finds and Bloomfield, which go in the first frame that draws them.
- A tile goes to the chip as it arrives, also one whose square still stands in a level, so a turn finds all of it there. Its pictures leave the page for it (`viewer/pictures.js`): with the whole campus in, the page holds 1 MB of decoded pictures and 2.3 GB have gone to the chip, where 1.1 GB waited in the page and 1.1 GB had gone after a turn round at the start. The sum is the same but for the smaller copies of the pictures; a graphics card with memory of its own holds twice as much.
- A picture larger than 1024 x 1024 is more than a step and goes alone. Only the full profile has such pictures: 140, the largest 20 MB.
- A part of a page (next section) is written into its page by the same line. It counts 4 kB at the least, another mesh 32 kB.

### One draw for many parts

A view of the campus holds thousands of plain solid meshes with hundreds of materials. Each was a draw of its own, with its material set anew, and that was most of the work of a picture for the processor. When the colour, the roughness and the share of metal are left out, those materials are of about 80 kinds. `viewer/parts.js` puts the points of all meshes of a kind into the same buffers, a **page**, and one draw (`WEBGL_multi_draw`) shows those that the camera sees.

- **The picture is the same.** The three numbers lie in a table (256 colours, a small float texture), and each point names its entry. The pages of a kind share one table and so one material; a kind with more colours gets another. The shader takes them from there and does the same sums. The points are written where they stand on the campus, in the numbers that the tile has.
- **What is a part** (`canBePart`): a mesh with one solid `MeshStandardMaterial` that wears no picture of its own, stands still and is not turned. What stays a mesh: glass, leaves, lamps, what moves in its tile (the leaves of doors, the hands of the tower clocks), signs and paint sheets, instanced copies, everything that sets its own `onBeforeRender`.
- **What a kind is** (`lookOf`): the text of every property of the material but those three, the key of its shader program, and the uniforms of its hook. A uniform object that the hook hands out again each time counts as itself, so what `look.js` changes for all (weather, wetness, season) reaches the page; one that it makes anew counts by its value. A property that is a function makes the mesh stand for itself.
- **The mesh stays in its tile** and holds the state: `visible` (the cull of `look.js`, on the tile or on any parent), `castShadow` and the layers (`land-levels.js`) say each time what is drawn. Rays, collision and names work on it as before. No camera draws it: its layers answer only to one who asks for all of them, so a `Raycaster` that must meet it needs `layers.enableAll()`.
- **For new code.** To change the colour of a tile's material after the tile is in the scene does not reach the page; put a new material on the mesh and call `app.parts.again(root)`, as `setInteriors` does. A walk over the scene meets both the meshes and the pages (`userData.page`): leave the pages alone and set `visible` on the meshes.
- **Near to far.** The pages are drawn before all other solid things, by the nearest middle of their parts in the view (`setOpaqueSort`), near to far up to 80 m (`CLOSE`), so that what stands behind is hidden when its turn comes and its colour is not reckoned. The order counts: measured at the plaza, each pixel of solid things was shaded 2.2 times with the pages in three.js's order, 1.6 times before there were pages, and 1.5 times near to far. Beyond 80 m the pages of one material come one after the other, where the nearest of them stands, so that three.js sets it once: on the quad 87 materials in place of 213, with no pixel shaded more often; by material over the whole way it was 8 % more. Inside a small room it can be more than with single meshes, as a page spans near and far things.
- **Without `WEBGL_multi_draw`** each run of parts is a draw of its own, still with nothing set anew between two.

On High the pass that draws the normals for the soft shadows in corners draws the picture again with one material for all. `viewer/again.js` gives it what three.js listed for the picture just drawn, pages too, in a scene of its own: no second walk over the objects of the campus, and nothing hidden and shown again. What it leaves out: see-through things, points and lines, the sky, the trees' cards and crowns.

Two things keep three.js from working a shader program out anew in each picture. A see-through sheet with two sides (fence fabric, netting, stains) is drawn once (`forceSinglePass`), not back and front. And instanced meshes stand together in the order of drawing, since that pass shares its material between them and the others.

The tests (`tests/parts.test.mjs`) draw into a stand-in that only remembers. Compare pictures of a new kind of material with the viewer before it: they must be equal.

## One campus

The viewer shows one campus from one manifest, `models/main/manifest.json`. The source is still more than one `.blend` file (main campus, north campus, Sprague Library with Café Diem, and the scripted build of whole areas). They share one origin. The export (`tools/web-export/`) merges them: north campus tiles carry the `n_` prefix, and the manifest's `hide` list names main-campus ground that the north merge supersedes. The viewer removes those meshes when a tile loads. The long-term goal is one `.blend` (see [ROADMAP.md](ROADMAP.md)).

The scripted build (`blender/scripted/`) ships as `sw_` tiles. It has one folder per area: the southwest corner (Montclair Heights station surroundings, Normal Avenue, Carlisle Road, Sprague Field) the north-east district (CarParc Diem, Dinallo Heights, Machuga Heights, the Student Recreation Center, the District Energy Plant, the softball stadium and the tennis courts) the stadium district (Yogi Berra Stadium and the museum, the running track and soccer field) the west strip (Carlisle Road north with its roadside parking and the College Avenue junction beside the Red Hawk Deck) the Village west of the railway (Clove Road, Hawk Crossings, Sinatra Hall, the four Village halls and their lots) and the Overlook Corporate Center block north of the stadium district. Inside an area's footprint it owns the ground: the export step `tools/web-export/supersede.mjs` takes the other sources' ground out of their tiles there, so the viewer needs no rule for it. Its painted surfaces (road lines, stalls, the football field) carry an ordinary base colour texture through UVs; the viewer multiplies its world-space texture over it like any other surface.

Material categories come from the export as the `cat` extra on each material. Two rules were added for the southwest build and apply to every source: `turf` (artificial turf: the grass texture at a finer scale, no lawn tint, no grass tufts), and a see-through material whose category is not `glass` (chain-link, netting) stays see-through instead of becoming window glass.

Relief comes from normal maps: ambientCG's for the photographed textures, and for the pictures drawn in code (pavers, brick, flagstones, rough stone, octagons, ribs) one made of the picture's own heights by `viewer/relief-math.js`; `relief` in the picture's table says how deep its joints are in metres (UNVERIFIED). Both are made in a worker (`viewer/aside.js`, `aside-worker.js`; the table and the jobs are in `aside-jobs.js`), as the smaller copies of large pictures are (`viewer/fit.js`): on the page each held up the pictures of a phone for 0.1 to 0.6 s. A browser that starts no such worker makes them on the page. Cut stone and metal have none. A shader must not take relief from how a texture changes between two screen pixels: near the camera that gave every pixel of a rail or a stone a light of its own. A statue's bronze (`statue` in `look.js`: the Red Hawk, the catcher at the museum, Finley Hall's sculpture) mirrors 0.765 of the sky, as glass does: three.js dims the sky light for walls, and a metal, which has little colour of its own, stood black in the shade.

The colour picture and its relief lie on a surface along the three axes of the world, each side weighed by the fourth power of how much the surface faces it (`viewer/triplanar-math.js`, used by `texturize` in `look.js`). A side with less than 2 % (`CUT`) is not read, and the others lose as much, so a side comes in from nothing and a slope shows no line: level ground, a lawn up to 20 degrees and a wall within 20 degrees of an axis read one side, a wall at an angle two. The relief fades out over 120 m (`RELIEF_END`) and past that it is not read. So level ground reads three pictures near the camera and two farther off (the colour, the same at a larger scale, the relief) where all sides would be nine. A read inside a branch takes the detail level from the pixel steps of the place, worked out before the branch (`textureGrad`): a plain `texture2D` there is undefined where a neighbour pixel skips it. Against nine reads at every pixel a picture of the campus differs by 1 of 255 levels in under 1 % of its pixels and by at most 5 in single ones; `tests/triplanar.test.mjs` holds the formula in JavaScript to it.

For an untextured `Roof_tile_or_membrane` export, the viewer uses the surface normal to choose terracotta on slopes, grey membrane on level roof runs, and stucco on near-vertical risers. Only the sloped faces take the clay tiles. Explicit clay materials take one clay, `CLAY_ROOF_TONE` in `viewer/tone.js`, whatever red, pale peach or grey the exported surface has: the tone is measured on the roofs of eight drone photographs (see "Daylight against the photographs"). The roofs differ a little from building to building; the viewer has one clay for all.

The tiles are drawn in code (`viewer/roof-math.js`): one clay channel tile, 0.21 m across and 0.29 m from course to course, with its dark channel and the shadow under each course, as measured on Cole Hall's roof (drone photographs laid on the planes of the roof, about 2,600 tiles averaged). They lie on their own slope, not on the world's axes: when a tile file loads, `slopes()` finds each roof's few directions and its slopes, and `laySlopes` in `look.js` gives every corner its place on its slope (the attribute `roof`: metres along the eave, metres down from it, 1 where tiles lie), so that channels run down and courses lie along the eave whatever way a building is turned. A corner that two slopes share becomes two, each with its slope's own normal: a hip stays sharp. A part under 0.5 m² that is a shape of its own (a modelled barrel tile, a ridge cap) and a level roof carry no drawn tiles. The small differences of tone from tile to tile and from lot to lot (`ROOF_GLSL`) are the photographs' own; they fade out where a pixel no longer shows them.

`decal` is a material whose Blender Alpha was a soft procedural mask (noise or an attribute through Map Range, Power or Multiply): stains, drips, worn and soft edges (#272). glTF cannot carry the mask, so `export_web.py` exports it at its base colour, see-through at 0.3 (`DECAL_ALPHA`, about a soft mask's mean cover; UNVERIFIED, set by eye), and logs each one as `WEB decal`. A mask that ends in a hard comparison (`cutout_mask`: blinds lowered by an Object Info switch, chain-link mesh, leaf cards) and foliage stay solid. `look.js` draws a decal see-through, not as glass, with a small polygon offset so it never flickers through the surface it lies on.

A procedural mask that reads only the mesh UVs (UV Map or Texture Coordinate UV, through math, ramps and procedural textures), on a Principled Alpha or as the factor of a Mix Shader with a Transparent BSDF, is baked instead (#286). `export_web.py` (`mask_socket`, `uv_only`, `bake_mask`) renders it with Cycles as emission on a plane laid out in UV space, logged as `WEB baked`. A nearly binary mask (at most 20 % of its pixels between 0.1 and 0.9) exports as a cutout (`alphaMode` MASK, which `look.js` draws like a leaf card); a soft one as a `decal` with that image as its alpha. The bake covers the UV range of the meshes that use the material (`uv_box`), 512 px per UV unit up to 2048 px a side (so a range wider than 4 units gets fewer: about 277 px per unit for the 7.4-unit nets, and 128 at the 16-unit limit), and a Mapping node lays the image over that range (`KHR_texture_transform` in the tile), so a mask tiled past 0 to 1 keeps its period (the field's nets, UVs to 7.4). A range wider than 16 UV units (2048 px at 128 px per unit), such as UVs in metres along a long wall, is not baked and keeps the rule above (`WEB not baked`). The white pines' needle cards, the Café Diem planter's leaf cards, the field's nets and chain link and the UV-mapped drip stains are baked. A baked mask on a Mix Shader takes its colour from the visible shader, and its image is sampled through the UV layer the mask reads (the needle cards read `leafUV`). A baked cutout that is not foliage carries the extra `cutout`: `look.js` keeps it solid (collision, no sway or leaf light) and double-sided. A textured `decal` stays see-through in `look.js`, not cut like a leaf card.

`water` is the scripted build's ponds and pools and the town's lakes (material `SW_water_*`; `cat.js` files that name as water whatever the export said). See "Water" below.

Other manifest fields the viewer uses:

| Field | Use |
|---|---|
| `tiles[].tex`, `tex` | Shared files (see "Shared images" and "Shared geometry" below): `tiles[].tex` lists the files in `tex/` and `geo/` a full tile names; `tex` gives the size of each file a tile names. `world.js` adds each file's bytes once to the download total and to the progress when the first tile naming it is in. |
| `tiles[].lite` | Light version of a tile for the lite profile (`lite/`, with `lite_bytes`); the skirt has one (`lite/skirt.glb`, see "Far field"), and so has the campus ground `context.glb` (`lite/context.glb`: its 1 m LiDAR terrain thinned by `tools/web-export/terrain_lite.mjs`, within 5 cm of the full ground up to 8 m from a path, 15 cm up to 60 m, 40 cm past that; every vertex it keeps is where the full tile has it and each material's edges keep all theirs, so no crack opens and the walker, who stands on the loaded tile, stands on the ground that is drawn). `world.load({ profile: 'lite' })` loads it in place of the tile. `world.loadAll` (Load full campus) queues the full tile and drops the light one when the full one is in, then sends `scene:complete` again, so the steps that wait for the whole campus (trees set on the ground, far trees) run then. |
| `levels` | The detail levels of every campus square (`levels/`, see "Detail levels" below): `errors` in metres and `squares`, each with `at` [x, y], `tiles` (the files its levels stand for, `leaves_` files too), `whole` (files that no level holds, drawn beside each level: tower clocks), `files` and `bytes` by level, and `cells` (`q`, `box` [x0, y0, z0, x1, y1, z1]). `viewer/levels.js` reads it. |
| `tiles[].cells`, `tiles[].levels` | Lighter levels of the land's ground, on `context.glb`, `n_context.glb` and `skirt.glb` (`land/`, `tools/web-export/land_levels.mjs`, see "Far field"). `cells`: the box of each piece of ground, `[x, y, z, x, y, z]` in the viewer's metres, by the number in the piece's node extras (`cell`). `levels`: finest first, `{ file, bytes, err, cells }`: the file, how far the whole may lie from its surface (m; loose specks of about that size are left out), and the numbers of the cells it holds. The last level holds every cell. `viewer/land-levels.js` reads them, on the full profile. |
| `landcover` | The land cover image of the 4 km skirt (`look.setLand`), read by position on the skirt and on the model's own ground (`look.js` `canopy`). `streets` names the street map of the same box. |
| `far_trees` | Positions and sizes of far-field trees, always drawn as cards (`trees.js`): one instanced mesh per 500 m ground cell (`FAR_CELL`, `viewer/trees-math.js`), each with its own bounding sphere, so cells out of view are skipped in the view and in the shadow map. The lite profile takes `lite/far_trees.bin` after its first view: about a quarter of them, wider and a little higher (`tools/web-export/farlite.mjs`); Load full campus brings the whole set. |
| `paint` | Lot markings painted into asphalt (`look.js`), up to 8 layers (8 published since #326). `tools/web-export/paint.py` makes one layer per paint-tile prefix the exported materials use (`export_web.py` `PAINT_RX`: `wsNNN_mask_tile_*`, `wsNNN_<place>_paint_tile_*`, `wsNNN_<place>_hatch_<colour>_tile*`); a tile list that replaces a file of another prefix (ws274 over ws269, Lot 33) joins that layer, and yellow tiles paint yellow. The material colour under a paint layer leaves the paint out. Only the main model's asphalt shows the layers: the scripted ground (`SW_...`) has the markings of its own plan (`viewer/tone.js` `takesPaintLayers`). |
| `lamps` | Every lamp of the campus by kind: `glows` (heads and bulbs: x, y, z) and `lights` (what lights the ground: x, y, z, strength), in the viewer's metres (`look.setLamps`, see "Night sky"). |
| `source_saved`, `source_version`, `exported`, `sources` | Provenance of the build. The info panel shows the newest date in `sources` as "Model updated" (`exported` is the site build's time, which every deploy moves); the rest stays in the manifest. |

### Shared images

An image that two or more published files carry (the leaf textures are in almost every tile, a paint sheet is in its tile and its neighbours) is stored once as `models/main/tex/<hash>.webp`: the first 20 hex digits of the SHA-256 of its bytes. The tiles refer to it by a `uri` relative to their own folder (`tex/...` from a tile, `../tex/...` from a file in a folder), as the glTF spec says; an image only one file carries stays inside it. The export does this as its last step, on the published tiles, so it needs no `.blend` (`tools/web-export/share_tex.mjs`, pure parts in `tex.mjs`; `SHARE_TEX=0` puts every image back inside its tile). It also deletes files in `tex/` that no tile names, and puts an image that is no longer shared back into its tile.

- Loading: `world.js` parses a tile with its own folder as the base (`base + dirOf(file)`), so GLTFLoader fetches `tex/` files from the right place; EXT_texture_webp reads a URI image as it reads an embedded one. A missing image fails that texture only (GLTFLoader logs it and leaves the map empty), not the tile; `check_viewer_refs.py` fails CI when a listed tile names a file that is not there.
- Images: the shared textures of `look.js` and `trees.js` load through `viewer/bitmap.js`, which decodes them to an ImageBitmap on another thread. An `<img>` is decoded on the main thread at its first draw, and the first frame draws two dozen at once. The land cover and canopy maps share the connection with the tiles; every other image goes behind them.
- Memory: GLTFLoader makes a new texture per tile. `world.js` swaps it for the texture an earlier tile already has for the same file, sampler, colour space and UV transform (`viewer/texshare.js`), so the GPU holds one copy. `free()` does not dispose a shared texture; the share disposes it with the last tile that uses it (the lite profile evicts tiles one by one). Nor does it dispose a shared material (`freeMaterials`): three.js would drop its shader, and the next frame would compile it again in view. `look.js` sets only `anisotropy` on a texture, the same for every tile. In a run that starts lite every tile texture is resized before its first upload to at most 1024 px on its longest side (`viewer/fit.js`), also after Load full campus; without `createImageBitmap`, or when a resize fails, the original stays. The scripted area's facade sheets run to 2950 px.
- Materials: a tile brings its own copy of each material, and `look.js` dresses it (`decorate`). After that `world.js` puts the material of an earlier tile in the place of each equal one (`shareMaterials`, `viewer/texshare.js`), so three.js sets a material once for all the meshes that wear it. Equal means the same text of `materialKey`: every property, the pictures, `userData` and the key of the shader program. So a shader hook may hold only numbers that follow from these; leaves (`userData.sway`: the foot of their own plant) and the glass of lamps (`userData.lampDay`: lit through the list of its tile) stay with their tile, and the scripted tiles share among themselves (`seeThrough` tells them apart). A mesh with instances, or with colours of four numbers, needs another program and does not wear the same material as one without. A common material has `userData.common` and goes with the last tile that wears it; a copy of one (a room's light, clear glass) keeps the mark and is never disposed. One material is common from the start: `CROWN`, the round crowns of the context model (`look.js`, `userData.shared`).
- Pictures (`viewer/pictures.js`): a shared file is asked for and decoded once for as long as a tile in memory uses it; it goes with the last of them, and the next tile asks again, which the browser's cache answers (the name holds the hash, so it is kept for a year). Once three.js has sent a picture to the GPU (`texture.onUpdate`, for every texture made of it) the decoded ImageBitmap is closed and the texture shows one grey pixel: the decoded pictures of the whole campus are 1.9 GB in the page beside the same on the GPU. So nothing may read `texture.image` of a tile, or set `needsUpdate` on its texture, once the tile is in the scene: its pictures are sent before that ("To the graphics chip"). A lost WebGL context needs them again: at `webglcontextrestored` the files are read anew, four at a time, and surfaces are plain grey until their picture is back; the shadows are drawn once more when all are in, for leaves throw theirs by the picture. A picture stays when nobody could bring it back: one image placed two ways in a tile (`KHR_texture_transform`), and the `<img>` elements that GLTFLoader makes in Safari before 17 and Firefox before 98.
- Tools that read published tiles (`supersede.mjs`, `compact.mjs`, `levels.mjs`, `tools/evidence/dump_tiles.mjs`) read the images through gltf-transform's NodeIO, which resolves the URI against the tile's folder. gltf-transform writes every image into a GLB, so `compact.mjs` writes through `keepShared` (tex.mjs), which points the unchanged shared images back at their files; the export's last step catches anything else.

### Shared geometry

Every tile carries its own copy of each tree mesh it plants (the instanced `Tree_*` meshes), byte for byte the same in up to 64 files: 38 MB of copies when this was written. The export's last step after the shared images (`tools/web-export/share_geo.mjs`, pure parts in `geoshare.mjs`; `SHARE_GEO=0` keeps everything inside the tiles) stores each compressed buffer view that two or more files carry once, in `models/main/geo/<name>.bin`. Views used by exactly the same set of files go in one pack, so a tile never downloads geometry it does not draw; a pack under 4 kB, or saving under 32 kB, stays inside its files, since every pack is one more request. gltf-transform writes the indices of many primitives into one view, so the step first gives each index accessor of such a view its own (decoded and encoded again, lossless: the viewer's loader gets the same index arrays); then a tree's indices match across tiles too. The tile's meshopt views then point at a buffer with a `uri` (`geo/...` from a tile, `../geo/...` from a file in a folder), as the glTF spec allows; the data is copied as bytes, never decoded, so what the viewer decodes is the same.

- Loading: GLTFLoader fetches a buffer URI through its FileLoader relative to the tile's folder, as it does images. Concurrent requests for one URL wait for the first, and the HTTP cache answers the later ones. The GPU still holds one copy per tile, as before.
- Tools: gltf-transform reads such a tile but writes a GLB with one buffer only, so `build_web.sh` puts the shared geometry back into the published tiles (`share_geo.mjs --embed`) before any step reads them, and shares it again at the end. Run the same before using `compact.mjs`, `supersede.mjs` or `drop_zero.mjs` by hand on published tiles. `check_viewer_refs.py` fails CI when a listed tile names a pack that is not there.

### Detail levels

`levels/<k>_<x>_<y>.glb` holds all campus tiles of one 160 m square (`t_`, `n_t_`, `sw_` and the areas' own tiles; not context, skirt, far files, plain, `lite/` or `leaves_`) as one light file for a distance: level 1 differs from the full tiles by at most 12 cm, level 2 by 25 cm, level 3 by 1 m. The site build writes them with `tools/web-export/levels.mjs` (one square a process; docs/STATE-MACHINES.md, site build). The viewer draws in each cell of 80 m the coarsest of them, or the full tiles, whose error is under half a pixel on this screen, and keeps what it draws until 0.6 pixels (`viewer/levels.js`, `viewer/square-math.js`; the states are in [STATE-MACHINES.md](STATE-MACHINES.md), "Detail levels").

| Level | Off by at most | Files | Triangles | On a phone on foot from | From the opening view |
|---|---|---|---|---|---|
| 1 | 12 cm | 29.0 MB | 2.64 M | 244 m | 353 m |
| 2 | 25 cm | 20.4 MB | 1.85 M | 508 m | 735 m |
| 3 | 1 m | 9.9 MB | 0.79 M | 2 km | 2.9 km |

The distances are for a picture 1372 pixels high (a phone of 915 points at 1.5 pixels a point), with the lens of a walk (68 degrees) and of an orbit view (50): they grow with the pixels and with a longer lens, and shrink while a slow GPU draws at a lower resolution. Level 3 of the whole campus loads first and stays, so the campus stands in outline at once and is nowhere empty.


- **Nodes.** Up to four, `lv<k>_<x>_<y>_<q>`, one for each 80 m cell (`q` = column + 2 x row, columns to the east, rows to the north), each one mesh with one primitive for each kind of surface. The full tiles are cut exactly at the lines between the cells before the simplifying, and the points on those lines never move, so neighbours of different levels have the same points there and no crack opens. At the outer line of a square the tiles are not cut: a triangle is in the tile of its middle, so the ground ends there in a jagged line. The points where it ends (`endsOf`: an edge that only one triangle has, up to 3 m from the line) never move either, so the ground of two squares meets at every pair of levels. A joint of up to 3 cm between two slabs of a floor is closed (`closeJoints`), for slabs that are simplified apart draw back from each other. A wall that two squares share can part there by the error of its level.
- **Materials.** Each kind of surface has the name and the `cat` of a real material of its class (`KINDS` in `level_look.mjs`), so `cat.js`, `tone.js` and `look.js` treat it as that class (snow, rain, night). The colour of each surface is in `COLOR_0`, as the colour the viewer gives the full tile's material divided by what the viewer makes of the kind's own colour: the tone counts once. Lawn and water have no `COLOR_0`; the viewer colours them itself. A change to the tones in `tone.js`, or to the constants of `look.js` that `level_look.mjs` repeats (`WARM`, `LAWN`, `WATER`, the glass), belongs in both. A cell has one metal, with the mean metalness of all its metals, and from level 2 on none: what a bare metal mirrors is then a tint in its colour (`vertexColour`), blue and dark on a level bench, warmer on an upright post, so aluminium stands stay blue grey and cost no draw of their own. A kind of which there is little in a cell joins one near to it (`joinKinds`: the rare ones first, then the smallest); mulch and gravel join plaster, for it holds as much snow as they do and paving holds half of it.
- **Windows.** A pane is never simplified. From level 2 on the panes of one window are one pane (of a grid with coloured panels in it, the panes of each row), and a pane that a simplified wall closed over comes forward to it. A blind or a door that closes an opening counts as a pane of its own colour, so no one looks through a hole into a lit hall (the plate that the panes of a window stand on is none: it stays with the walls, or it would come before the glass); so does a coloured panel on a front, or a tower with red panels between its windows would turn as pale as its wall. At level 3 a pane grows up to 25 cm behind its wall to where its frame was. `_ROOM` (four bytes) holds what `roomLights` (`window-math.js`) works out for the full tiles, so the same windows are lit at every distance. Lit decks keep a name that shines. A few lamp globes become plain glass: what shines there at night is the viewer's sprite for each lamp in the manifest's list, at every distance.
- **Markings.** The paint sheets of a square's roads and fields are one picture in the file (20 cm, 40 cm and 1.6 m a pixel, turf twice as fine). The picture is made smaller in linear light, so a thin white line keeps its share of the light and does not fade. A sheet without marks at that size is plain asphalt in its mean colour; one arrow is a mark, and so is one row of stalls on a large lot, up to level 2. No other surface keeps a picture.
- **Small things.** A solid smaller than twice the error goes, and so does a lattice whose bars are narrower than a fifth of it (not a long one: a fence stays; nor one straight bar that leans, so a lattice tower keeps its braces at every distance), if something that stays is nearer than the error: the short bars of a mast stay. The letters of a sign (`letter` in the name of their material or object) stay while they are larger than the error itself. See-through fences and nets are in every level: at 2 km they are still the grey line round a field. A slender thing becomes two crossed strips; of a row of thin pickets a few stay, as many times as wide. The bars and the frame of a window (`glassIn`: a piece that holds a pane) keep their face before the glass: a bar is one strip there, for a strip in its middle would lie inside the pane, and a frame gets a fifth of the error. A straight steel post or beam (up to 60 cm wide, up to 1.2 m at level 3) becomes the prism round its outline, as wide at each end as it was (a round one an octagon), for the simplifier's error is a mean over the faces and would press an H column to a thread. A board that the simplifier pressed flat gets its two sides apart again, or a roof would show its dark soffit in stripes. A thin layer on something of another colour (the tiles of a roof on its white body, a coping, paving on a slab) is a skin: it gets a fifth of the error (at level 1 half of it where the skin is a flat sheet, as a roof's metal strips are), so what it covers does not come through. A flight of steps (`isFlight`) gets a fifth too, or it would be a bright slope of treads, and a lattice whose bars are half to twice as wide as the error gets two fifths, so that the frame of a door does not fall together to lines with the lit hall between them.
- **Plants.** A shrub is a low dome (a large round one has more sides) in the colour one sees of it from the air: petals that lie over leaves count, the leaves under them do not. Plants too small for a dome at a level (0.18 m, 0.4 m, 1 m) that stand close are one low block for each square of 1.25 m, 2.5 m or 5 m, so a flower bed keeps its colour; the ground that shows between them counts in its tone. One that stands alone goes. The leaf cards of the old shrubs (`ShrubLeafCard`) are in no level: their cores are. A hedge is its core, grown to where four fifths of its leaves reach (about 12 cm) and lit as leaves are. The trees are not in the files: level 3 has the tree list of every tile of the square in its scene extras (`treeLists`, by tile file, as `treeList` in the tile), and `trees.js` draws them from it while a tile is not in memory.
- **Tower clocks.** The tile with a clock's dial and hands is in no level; the viewer draws it whole at every distance (`whole`, 0.1 MB together). The wall round a dial keeps its place in every level.
- **Check.** The build stops when, of 30,000 points spread over the full tiles, more than 0.5 % are farther from the level than its error, or the same the other way round, or when a point on a line between two cells, or where the ground ends at the outer line, is gone.

### Far field

What is not the campus: `skirt.glb` (the 4 km 3DEP ground; the lite profile loads its light version `lite/skirt.glb`), `context.glb` (campus terrain, roads and paths, the far
3DEP ground `BD_farfield_3DEP_ortho` out to 29 km, the mid-distance houses, street trees and canopy out to 10 km),
`skyline.glb` (New York; see "Skyline" below), `plain.glb` (what stands between; see "The plain before the city"), `n_context.glb`, `sw_context.glb`, `far_houses.glb`, `lakes.glb`, `far_trees.bin` and `landcover.webp`. Three
facts set what of it can be seen. The haze (see "Haze" below) leaves 75 % of a surface's own colour at 2 km, 59 %
in red and 43 % in blue at 4 km, 30 % and 6 % at 20 km (before it, 31 % at 4 km and nothing past 10 km). The camera's far plane (`app.js`) is 33 km. The flight limit keeps the
camera within about 2.5 km of the origin. So past 10 km the ground, the ridges and the skyline show as blue-grey
shapes, and a 30 m wide building there is under 3 px wide at the walk view's 68 degrees on a 1080 px screen.

### The town's lakes

`tools/web-export/lakes.json` holds Cedar Grove Reservoir and the pond west of Clove Road: their outlines from OpenStreetMap, their levels from
the LiDAR. `lakes.mjs` (pure part `lake.mjs`) runs in the site build before the steps that make the skirt light and stand the town on it.

- It cuts the skirt exactly at each outline and lays a bank there, from under the water up to the land. The reservoir's west dam is part of
  that bank: its profile is measured on the 2014 LiDAR, and the skirt's points, about 10 m apart, miss it. A plain bed lies 2.5 m under the water.
- `lakes.glb` (16 kB, both profiles) has the water's surface and the gatehouse in the reservoir, with its footbridge. The roof, the base and the
  bridge are measured on the LiDAR and the 2020 aerial. The walls, the door and the windows are UNVERIFIED: no photograph shows them.
- `ground_far.mjs` reads `lakes.glb` as it reads a campus tile, so the town's houses and trees that stood in the water go.

### The town: houses and trees round the campus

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
- **Trees** (`fartree.py`). Patches of canopy in the scan, 9 m wide near the campus, 12 and 16 m farther off, become one tree each, as high as the
  scan has it and as wide as its share of the canopy (the ground nearest to it that is under leaves). No trunk stands inside a house. The
  viewer draws the kind that fits the crown and stretches it by up to a quarter (`farShape`), so no tree loses height. The scans are of the bare season: a crown is 1.2 times as wide in leaf (UNVERIFIED).
- **Headstones** (`farstone.py`). The cemetery at Valley Road and Normal Avenue has rows of plain stones without a letter, off its lanes, which
  the street map draws: a slab of ten triangles within 45 m of where a visitor walks, six triangles farther in. The rows' direction
  and distances are read off the 2020 aerial, and along the avenue they run with its fence; which places are empty, and each stone's
  size and grey, UNVERIFIED.
- Nothing is placed inside a scripted area, and no building inside the university's outline on the map: the tiles have them.

### Far view: tree canopy and land cover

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
  out). On the skirt, the map's grey (roads and car parks; rail and built land keep their map colour) is drawn sharp and dark. On the model's ground it
  becomes the map's open-land colour (`LAND_BASE`), because the model has its own roads there. Near the camera
  (full under 600 m, gone by 1500 m, both meshes alike), the map is read at a coarser mip (bias 1.5), so its 2 m
  patches have soft edges and the skirt's near roads are softer. Its dark woods are lifted to the luminance of
  `LAND_BASE`, and its tone is pulled 60 % toward `LAND_BASE`, so open land reads as rough grass and not
  camouflage. From afar the map is as it was. `LAND_LIFT` brings the map to the photographs: a sunlit lawn is about a
  seventh as light as the white walls beside it, near and far. The map's water has a lift of its own (`WATER_LIFT`, UNVERIFIED,
  set by eye).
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
  Hackensack, Newark Bay and the Hudson show as lighter bands at a grazing view. Past the box the ground takes the
  box's mean built-up share. `FAR_OPEN`, `FAR_BUILT` and `FAR_WATER` in `farview-math.js`; UNVERIFIED colours, set by
  eye. The skirt and the model's ground take their land cover from `landcover.webp` (OpenStreetMap) under the crowns.
- It changes the albedo (and the water's roughness) and the specular share only, so it is lit, shadowed and hazed like
  the ground. Lawn, mulch, gravel, concrete and pavers keep part of their specular light (`SPEC` in `look.js`: grass
  and mulch 0.3, the rest 0.6; a uniform in `texturize`), so a low view toward the sun puts no pale sheen on a lawn
  and no cream glare on paving. The far 3DEP ground keeps the lawn's share, applied once; water keeps all of its. No extra
  draw: one texture lookup for the canopy, one for the land cover (`farcover.webp` on the far 3DEP ground,
  `landcover.webp` and `streetmap.webp` on the skirt and the model's ground) and, on the ground, one more noise read for the crowns' sun
  side and shade. The canopy map loads when the first far-ground or far-house material is prepared, `farcover.webp`
  with the far 3DEP ground, and `landcover.webp` with the first skirt or model-ground material once the manifest
  named it (`setLand`); until each has loaded the ground keeps its own look. A map that fails to load is tried again by the next
  material that needs it and on a timer (15 s, doubling to 4 minutes), since the far ground's tile stays loaded.

### Haze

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

### Skyline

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
  goes on: what would hang in the air past that end as seen from the campus is left out (`shows`), and the viewer fades
  the rest as the eye rises and a gap opens under it (`grounded`), so from high up the city keeps to its ground.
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
while someone looks (the one compile of every lit material at dusk, "Light after dark" below, takes the towers' along).

### The plain before the city

Between the campus and the Palisades lies a built-up plain: woods and houses, then long pale warehouses, apartment
slabs, chimneys, the Meadowlands with its stadium and its mall. `models/main/plain.glb` holds it, from the edge of the
4 km square round the campus (`EDGE`, `tools/skyline/plain.py`) out to 17 km (`REACH`), where the skyline's own file begins:
2,662 buildings, 62 masts, chimneys and pylons and 5,600 rows of houses and trees; 45,161 triangles, 17,295 lamps, 617 kB
(468 kB zipped); one draw by day, three after dark. The lite profile loads a third of it (`lite/plain.glb`, 15,395 triangles,
201 kB: `plain_lite.mjs`, in the site build). It is made with the skyline, by the same commands, and drawn by the same two materials.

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
  from the campus.

**The far ground's tone.** The 4 km square used to lie on the plain as a brighter lawn with a sharp edge. The far ground now has the
square's tone where they meet and its own from 8 km on (`FAR_RIM`, `farTone`). Almost edge on, one sees less of a plain's ground
than of the walls, crowns and reeds that stand on it, and in the golden hour these are lit while flat ground is dark. So
its normal leans toward the eye over the same distance, by `FAR_LEAN` (`farSun`; water stays flat): UNVERIFIED, set by eye
beside the drone photograph of 2020-02-17.

### Far-field steps of the export

The export applies five steps to the published files (`build_web.sh`, after supersede, before the shared images):

- `farcut.mjs`: every mesh that is not ground and lies wholly past 10 km goes, and so does the flat stand-in the step
  made of them until December 2026: the city has a file of its own (`skyline.glb`, see "Skyline"). From `context.glb`
  go also the plain boxes for houses past the campus square, WPAT's masts and the Country Club Towers, which `plain.glb`
  draws from measured outlines, and from `far_houses.glb` the larger of those two towers (`TWICE`). Without those files
  beside it the step leaves what they would draw and says so.
  It also drops the far-field filler `look.js` hides in `context.glb` (`FILLER`: the canopy carpet `WS62_crown_*`,
  its trunks and the 1,300-triangle street-tree crowns `Icosphere.001`, about 3.1 M triangles in 133,000 instances,
  never drawn because they float above the skirt): 3.3 MB that was downloaded and decoded for nothing.
- `skirt.mjs`: the skirt simplified to 5 cm (borders locked, only existing vertices kept), once (marked in extras).
- `skirt_ground.mjs`: the skirt where it is the campus's only ground. In the ring of campus tiles that no area or
  session has built (65.9 ha when this was written), the skirt was the ground, with triangles about 10 m across
  and 42.9 % of it more than 0.5 m off the 1 m LiDAR (#216). Inside the campus box (x -700..700, y -700..1700,
  60 m past the tiles) the step takes the heights of `skirt_dem.py`'s grid: 3DEP class-2 ground on a 1 m grid
  (2017, else 2014), gaps under roofs and canopy filled from round them, lightly smoothed, and OpenStreetMap
  carriageways and paths graded as the scripted build grades paving (`terrain.py`; widths from the lanes tag,
  else UNVERIFIED defaults). Where another tile's ground covers a 1 m cell the skirt lies under it and keeps its
  heights; on its own borders (the scripted areas' cuts, whose ground meets it there) and at the box edge too.
  Between, the weight eases from 0 to 1 over 1 + 4 m (50 m at the box edge), and edges longer than 1.5 m there are
  split until none is left, conforming across the skirt's primitives. The changed triangles are then simplified,
  their borders locked: 3 cm on graded paving and 10 cm on soft ground (about the LiDAR's own 10 cm RMSE).
  606,266 to 1,257,676 triangles, 2.72 to 5.31 MB. Once per exported skirt: each primitive carries the grid's id
  in its extras, and a skirt with a mark is left alone, whatever grid it names (its heights are a grid's already),
  so a new grid reaches the next skirt the export writes. Only a skirt without the mark needs the grid, made once
  on the box (`$SKIRT_DEM`, default `web/build/skirt_dem`), fetching the LiDAR in 200 m blocks and OpenStreetMap
  with `tools/evidence/fetch.py`'s sources the first time. A main-model ground patch added in
  the ring after the step ran on a published skirt stays over the re-heighted skirt until the skirt is exported
  again (a fresh skirt carries no mark).
- `drop_zero.mjs`: triangles of zero area in the stored positions are dropped from every tile
  (3.98 M of 22.4 M when this was written, 2.75 M of them in the skirt). They draw nothing. Most come from the
  main model: the skirt's `*_skirt_under_*` geometry-node patches each subdivide the mesh again (levels 2 to 5),
  so 5.3 M of the 7.0 M evaluated triangles have an edge under 6 cm, the 16-bit position step over the skirt's
  4 km; quantized, they collapse.
- `far_thin.py`: a far tree (`far_trees.bin`) whose crown is under 4 px wide (68 degrees, 1080 px) grows to that
  width, and only the share (old radius / new radius)^2 of them stays, chosen by a hash of the position: the same
  covered area, fewer crowns (37,571 to 34,812). Fog leaves 56 % even at the skirt's corners, so none is dropped
  for fog. A second run changes nothing.

The site build (`site.sh`) adds the far-field steps that depend on the skirt or need these files as they will be served:

- `skirt_lite.mjs`: the lite profile's far ground, `lite/skirt.glb`. The skirt's five primitives joined into one mesh
  (the viewer drapes one land-cover material over all of them), welded at 2 cm, simplified within 0.1 m with its
  edges free (the dense ring along the campus edge thins; an edge moves less than the 0.25 m the campus ground
  overlaps it), then within 0.5 m with its edges locked, so it meets the campus ground and the far 3DEP ground at
  2 km where the full skirt does. 606,266 to 53,229 triangles, 2.72 MB to 225 kB. The phone gets the same hills,
  roads and land cover as the desktop for one more draw.
- `town_lite.mjs`: the town's ground for a phone's opening view, `lite/town.glb` (manifest `town`). The ground, roads and
  towers of `context.glb`, `n_context.glb` and `sw_context.glb`, simplified within 2 m (8 m for the ground past the town, 0.3 m
  for the campus paths), and the campus lawns as a 4 m height grid 0.6 m under the real ground: 791,023 to 15,486 triangles,
  122 kB. It stands in for those three tiles (about 5 MB) until each is in.
- `paint_lite.mjs`: every lot-marking sheet at 5 cm a pixel for the lite profile, half the published size. 33.7 to 8.4
  million pixels in all, so about 180 to 45 MB on the GPU with mipmaps.
- `plain_lite.mjs`: the lite profile's plain, `lite/plain.glb`: every mast, and the rows, whole buildings and lamps that show
  most from the campus. `tools/skyline/plain.py` marks them (the lowest bit of their number), so the step only reads the mark.
- `lakes.mjs`: the town's lakes, before all these steps. See "The town's lakes".
- `ground_far.mjs`: the town (next section) on the ground the viewer draws, and nothing of it twice. Every campus tile's triangles
  are painted by kind into a 2 m grid (`tile_mask.mjs`), and `far_clear.mjs` asks it: a house goes when a fifth of its plan lies on a
  tile's building, a third on a road, pitch or water, or half on the ground of a scripted area; a tree goes when its trunk stands on
  any of these or on a path, or when a tile's own tree stands in its crown. So a house or tree that a new area builds leaves the
  town by itself at the next site build. What stays is moved: each house (with its wings) so that its foot is 0.3 m under the lowest
  ground below its corners, each headstone the same, each tree 0.5 m under the ground, the ground being the lower of the full and
  the light one, so both profiles stand them on it. The build prints what went and why.
- `farlite.mjs`: the far trees at 8 bytes each in place of 20 (`packFar`, `viewer/trees-math.js`: places to 4 cm), and the lite
  profile's share, `lite/far_trees.bin`: one in two up to 520 m from the campus's middle line, wider by 1.35, one in five
  beyond, wider by 1.95, so the same ground is covered. 33,822 trees in 264 kB, 8,327 of them in 65 kB for a phone.
- `land_split.mjs`: the land in pieces. A mesh is left out of a frame as one, and the big meshes of `context.glb`, `n_context.glb`,
  `sw_context.glb`, `far_houses.glb`, `skirt.glb`, `lite/context.glb` and `lite/skirt.glb` reach over the whole land, so all of them
  were drawn whichever way the camera looks. Each one with more triangles than the limit (6,000 in a file that phones load,
  12,000 in one that has a light version for them) and a radius of 120 m or more is halved across its longest side until no piece holds
  more, the pieces of one mesh of one size (`landsplit.mjs`). It works on the stored bytes, so both sides of a cut have the same vertices and no
  triangle moves. Mean of 60 views round the campus by the loader's spheres: 0.66 to 0.27 million triangles and 20 to 44 draws with
  the phone's files, 1.84 to 0.87 million and 26 to 87 draws with the laptop's. Each piece carries the size of the mesh it is cut from in its
  node's extras: `land`, its radius, and `rise`, its height, in metres. What the viewer decides by the size of a mesh it decides by
  the whole (`viewer/land-math.js`): a piece is never hidden for being small on the screen, casts a shadow only when the whole did,
  and is a wide surface for the rays that look only for those when the whole was one. `plain.glb` and `skyline.glb` stay whole: they are drawn
  from far to near in the order of their triangles, which a cut by place would lose. It runs after the last step that reads these files whole.
- `land_levels.mjs`: lighter levels of the land's ground for the full profile (`land/<file>_<error>cm.glb`; pure part `landlevels.mjs`), from
  the pieces `land_split.mjs` made: the campus terrain in `context.glb` and `n_context.glb`, and the skirt. Each piece is a cell, and its
  levels lie within 3 cm, 12 cm, 50 cm and 2 m of the whole ground; `viewer/land-levels.js` draws with `levelFor` (`viewer/level-math.js`) the coarsest whose error is under
  half a pixel (from 60 m, 240 m, 1.0 km and 4.0 km on a laptop at 1,350 pixels of height) and keeps it until 0.6. A level is made of corners of the whole with
  their stored bytes, normals too, and keeps every corner its cell shares with another, so any two levels side by side meet
  without a crack. The simplifier alone keeps a mean error only (it dropped a lawn of 20 by 36 m from a level of 2 m), so each
  level is measured (`tridist.mjs`): the corners that lie too far off are kept and the level is made again, until only loose specks
  of about the size of the error are missing. The simplifier gets the normals too, so the shade of a bank does not spread over the flat ground
  at its foot. Up and down a level stays four times closer than sideways, or the ground would come up through the roads and floors that lie
  a few centimetres over it. Through some of them it still does: 0.1 % of that paving at 12 cm, 1 % at 50 cm and 10 % at 2 m, by less than
  a pixel from where these levels are taken. A level that keeps over 75 % of the triangles of the one before it is left out for that cell,
  except in the last file. The site grows by 11.1 MB. Counted in the same 60 views with every level in: 0.87 to 0.63 million triangles of land for a laptop, as many draws. The light
  profile has no levels: its own ground files are lighter than these (0.27 against 0.41 million).

After those, `inst_filter.mjs` stores instance transforms through the meshopt filters made for them (EXPONENTIAL for
translation and scale, QUATERNION for rotation; gltf-transform filters only normals and animation). Each batch gets
the fewest bits that keep every vertex of its mesh within 1 mm of where the unfiltered transform put it, checked on
the decoded values, and records them in the node's extras (`inst_bits`) so a later rewrite re-encodes at the same
bits and the error does not add up. A rotation batch with quaternions off unit length (some shrub leaf cards: the
filter stores unit quaternions, and normalizing one moves its card by more than 1 mm) keeps its 16-bit values.

Then `pos_grid.mjs` stores the positions of the full tiles, the light ones and the land on a grid of 2^-11 m through the
same EXPONENTIAL filter. They were raw floats, and the last bits of a float are noise that no compression shortens:
positions were 79 % of the bytes that a visitor's browser takes in tiles. No point moves more than 0.25 mm along an axis
on the campus: a mesh that its node or its instances make larger (the land round the campus is stored in units of
1,980 m) gets a grid as much finer. The far ground, 12 km wide, moves by no more than the last step of its own floats,
1 mm. A point that two tiles share stays shared. Measured on the site of 28 December 2026, in gzip bytes as GitHub Pages
sends them: full tiles 66.4 to 50.5 MB, light tiles 2.9 to 2.7 MB, land 7.1 to 6.0 MB. The viewer has the same Float32 attributes as before, decoded by the same
workers. The detail levels hold 16-bit positions already.

Scenery runs only when the camera moved. Before each picture of a moving view `scenery.js` asks `trees.follow()` whether the last pick of trees and plants still holds that picture (see "What draws" under "Trees and shrubs"); four times a second it looks round: detail levels, grass tufts, the ground under a flyer. While another place is shown (Bloomfield) only the trees are looked after. `app.refreshView()` does all of it at once, with a new shadow map.

**The shadow map is drawn again only for a change that it shows** (`look.js` `update`, Medium and High). At once: the light has turned, the box has moved (below), a tile or a detail level has come into the box or left it (`mapChanged()`, `standing`), a door or a train moves (`invalidateShadows()`), trees have grown, one enters a building and its rooms show. With the next map, or when the view rests (`atRest`: nobody sees it move), or after 4 s (`throwsLater`): something that has become large enough to show, or small enough not to, a detail level that takes the place of another or of the full tiles, or gives it back (`mapChanged(true)`; `landSwapped()` for the land's ground), a tree that goes over to its card. A turn on the spot changes nothing on foot; in flight the box may follow it. What throws a shadow is chosen for the box and not for the picture: the tiles stand in the scene, and the trees and plants give a list of meshes for the frustum of the light (`look.setCasters`, `castInto` in `trees.js`) that stand in the scene for the shadow pass alone.

The box (`viewer/shadow-math.js`) lies round what an orbit view looks at, round a walker, and in flight on the ground ahead: `flightBox` makes it 2.9 times as wide to each side as the eye is high over the ground (45 to 655 m), and puts its middle up to a third of that before the eye. It is wider than what must have shadows by a slack (1/16 in orbit, 1/8 on foot, 1/4 in flight), and moves only when the view leaves that, by whole points of the map along the light's own axes, so no edge of a shadow crawls. The shadows end round the middle of the view and not at the box (`shadowAt` in the shader, `fade`), so a move does not show. Measured over the campus: 0.1 maps a second at 1.4 m/s, 0.8 at 7 m/s, 0.4 in flight at 40 and at 120 m/s, 0.3 while an orbit view goes round.

### Leaf light

This is about the leaves that the tiles bring: shrubs, hedges, ivy and bed plants. The trees have a light of their own (see "Trees and shrubs"). Leaf cards are double-sided, and three.js turns a back face's normal toward the camera, so a leaf seen from below faced the ground and took only the soil half of the sky light: overhead leaves were black blobs at eye level (#223). In the fragment shader of every leaf material (`look.js` `leafLight`) the normal is bent 65 % of the way to world up, whichever face is seen. Crowns read lit by the sky from above and below, and the sun's shadow map still darkens the leaves in a crown's own shade. The 65 % is UNVERIFIED, set by eye against the walk shots.

The leaf textures are khaki and go pale to near white where their alpha fades, so `leafLight` keeps only their light and dark and draws them in greens as light as those of the trees and a little less yellow (`LEAF_DEEP` to `LEAF_MID`), as the hedges and bushes before Chapin and Cole Halls are in photographs of summer 2026. Each plant is a little lighter or darker, by a number from its instance's origin. The bed plants of a scripted plan (`SW_foliage_clump_…`) keep the colour of their file instead (`farview-math.js` `ownLeaf`), because there the colour tells the plant: red barberry, silver lavender, straw grass. A leaf card seen edge-on is at a grazing angle, where Fresnel made it mirror the sun as a warm grey sheen; the leaves keep a tenth of their direct and a third of their sky reflection. The twigs on the bed plants of the scripted plans are drawn twice as fine as their files have them (`leafUv` in `viewer/farview-math.js`; in the shader, since a copy of the texture would keep its picture in memory), because the picture's leaf is 7 cm long and a barberry's is 2 to 3; the core of such a plant is dark, as the shade inside it.

A shrub in the tiles is a body (`ShrubCore_…`, 320 triangles) with thousands of cards of 3 to 6 cm on it, each with a whole sheet of leaves in its picture: near by it looked like moss on a stone. `viewer/shrubs.js` draws one leaf on each card, an egg shape with a vein, or a twig of needles for yew, and lets the body wear leaves of the same size and green, one over the other and dark between them, in masses of a hand's width and more (`shrubBody`): the bushes that have no cards, as before Morehead Hall, and the clipped hedges of the scripted builds too. A body whose material ends in `_own_` and six hex digits keeps that colour (`cat.js` `ownGreen`): the red and yellow bushes of Bloomfield. Toward the edge of a round body fewer leaves lie, so its corners do not show against the sky. The body's normals, one to a face in the files, are made round (`roundOff`). All of it is in the shaders, with no picture and no triangle more, and fades out where a leaf is about a pixel. In snow the shrubs hold as much white as needles do and their green is darker and greyer. `cat.js` `shrubPart` tells by the material's name what is what. The size and the shape of the leaves are UNVERIFIED.

### Water

`viewer/water.js` draws every water surface: the campus's ponds and pools, and the two lakes of the town (`lakes.glb`, see "The town's lakes").
Its waves are one square of 256 x 256 points, made in code from a spectrum of wind waves (`water-math.js` `wavePicture`), so nothing is
downloaded. A worker makes it (`aside.js`); until then the water is level.

- **Motion.** Four copies of the square, 3 to 61 m wide, run over each other with the wind of the weather, each at the speed its main
  waves have in deep water. A larger, slower pattern makes the streaks where gusts touch the water. The steepness follows the wind
  (`slopeIn`: Cox and Munk's measure for the sea, with a quarter of its growth; UNVERIFIED for a lake). In rain, rings run out where drops fall.
- **Mirror.** Water mirrors the sky, and the woods of its shore, which it reads from the map of the woods (`canopyMap`) at four distances
  along the mirrored ray. It mirrors no buildings. What a pixel is too wide to show of the waves becomes roughness, so the sun's path on the water
  is as wide as the waves are steep. Seen low, water shows mostly the slopes that lean to the eye, so it mirrors the sky higher up.
- **A still view.** `rate` asks for 24 pictures a second (15 on lite) while water is in the view, a metre of it is 2 pixels or wider and no
  building hides it. It stops as the flags do: 2 minutes after the last input, 45 s on lite, and none with reduced motion or a low battery.

### Tree sway

Leaves move in the wind, in the vertex shader: no per-tree work in JS and no extra draw. A tree's wood and leaves
(`viewer/leaves.js` `woodSway`, `leafSway`) bend together by up to 1.2 cm per metre of height, in two slow beats, each tree in
its own phase from its position. The leaf cards of the tiles (`look.js` `sway`) bend the same way where they are instances and
flutter 1 cm, faster. The trees move only in a storm and in the film (`look.setFilm`, which the teaser's page sets too); in all
other weather they stand still, so a still view needs no new pictures and a phone keeps its battery (Joe's choice, recorded in [#670](https://github.com/jamditis/campus-explorer/pull/670)).
`weather-math.js` `treeWind` gives the strength: nothing up to a weather `sway` of 1.7 (rain has 1.6), 2.2 in a storm; in the film
the weather's own `sway`, 0.2 in fog and 1 in clear weather. The weather's `gust` runs the clock faster. Far trees, which are cards, stand still. The shadow map is not redrawn for it, so shadows stay
still.

The clock (`look.setSway`) advances with every frame the loop draws anyway (moving, film, tour) and, while the view
is still in a storm, in an idle loop in `app.js`: a redraw 14 times a second (8 on the lite profile) that stops 2 minutes after
the last input (pointer, wheel, key, touch), while the tab is hidden, and on the lite profile when the Battery API
reports a battery at or under 20 % and not charging. Any input starts it again. A frame drawn only for the sway does
not force the screen-size cull or a new shadow map, and none is drawn while a lazy redraw is pending (tiles
streaming in on a slow GPU are still drawn in batches). With `prefers-reduced-motion` the sway is off and the idle
loop never runs; a change of that setting is followed at once. Cost: each idle frame is one full redraw of the view (on the lite profile at eye level by Susan A. Cole
Hall: 498 draw calls, 2.8 M triangles), where before a still view drew nothing.

### Flags

The campus's flags (before Susan A. Cole Hall, at the field by Yogi Berra Drive, on Route 46) fly in the wind of the weather. The build lays each as a still shape (`blender/scripted/furniture.py`
`flag_cloth`), one mesh for each colour. `viewer/flags.js` `dress` takes the flags of a tile when it comes (`look.js` `decorate`) and makes one mesh of them: every point knows how far along and
down its flag it lies (`flags-math.js` `readFlags`), and the vertex shader lays it for the wind of the moment. A shape that is more than 4 mm off the build's own formula stays as it is, so a
change of `flag_cloth` changes `BUILT` too (`tests/flags.test.mjs` compares the two).

- **How it hangs** (`hang`): the cloth leans where its weight and the push of the air are in balance: about 45 degrees under level at 3.5 m/s, nearly level in a storm. Under 3 m/s it gathers (`folds`): limp in still air, in folds beside its pole. Waves
  run along it, one for each two lengths of air that go by, so a stronger wind makes it beat faster. The cloth's weight, its drag and the folds are UNVERIFIED.
- **The wind** (`weather.js` `wind`): `blow` and `puff` of the weather, the mean and its gusts in m/s, from the bearing 290. Under the actual weather they are the airport's own
  numbers, with its bearing; when the wind shifts, the report names none, and 290 holds. The clouds, the rain and the snow go the same way. `windAt` makes the gusts, in beats that are UNVERIFIED.
- **Pictures:** a still view draws for a flag only when it can be seen to move: 24 a second (15 on the lite profile) for one of 24 pixels or more, 8 from 8 pixels on, none for a smaller one, one out of view or behind
  a wall (`rate`, `app.js` `swayFps`). It stops as the trees' sway does, on the lite profile after 45 s. A device that takes more than 80 ms for a picture, and a tool that takes stills (`?capture`), get none of these pictures: the flags stand there until the view moves. With `prefers-reduced-motion` the flags stand still in the mean wind.
- **Shadow:** in the pose of the mean wind (the shadow map is drawn only when something changes); a new wind asks for a new map. The detail levels far off keep the build's still shape.

### Trees and shrubs

A tree of the campus stands where a tile's file has one: its place, its foot, its height, the width of its crown and its
species come from there. What draws is not the mesh of the file but a tree that the page grows, so that the near tree, the
middle one, its card and the tree without leaves are one and the same. `trees.js` knows which tree stands where, and picks what draws
of it by the distance from the eye to its foot (metres):

| Quality | All its leaves | Middle version | Card | Shrub cards thinned (to the card batch's box) |
|---|---|---|---|---|
| Low | under 58 | 58 to 110 | 110 to 2,600 | past 35 |
| Medium | under 58 | 58 to 180 | 180 to 2,600 | past 45 |
| High | under 58 | 58 to 320 | 320 to 2,600 | past 60 |
| Lite profile | under 40 | none | 40 to 2,600 | as its quality |

The numbers are `TREE_NEAR`, `BARE_NEAR` (farther for a tree over 15 m), `SWAP` and `SHRUB_REACH` in `viewer/treelod-math.js`. The detail levels of the squares (`viewer/levels.js`) and
the screen-size cull (`look.js`) go by rules of their own: a mesh of the full tiles is hidden when its radius is under 0.8 % of its distance
(0.3 % on High).

- **From the file to a tree.** `trees.prepare(root)` takes the trees out of a tile's scene before
  `look.js` decorates it (`viewer/trees-find.js`). Three things in the files give one kind of record (`treeRecord`,
  `viewer/trees-math.js`): an instance of a tree mesh; a mesh that is one tree or a few joined ones (`treesOf` finds their crowns
  and trunks; a crown whose trunk stands far to one side counts as two trees); a line of a tile's tree list. The published tiles hold
  only the list: in the site build `tools/web-export/trees_out.mjs` runs this same code on each tile and on the land's own files (`context.glb`, before its light version is made), writes what it finds
  (`treeRows`: kind, crown, foot, height, trunk, turn) into the tile, and `levels.mjs` into each level of its square, so the trees come with the first one; it takes the tree meshes out, which
  were a third of all tile bytes. A plain tree's trunk stays as a bare solid (`Bark_tree`), not drawn, for the walker meets it. A tree whose foot
  hangs over the ground (on a bank the lowest ground under the trunk's edge counts, for the foot is flat) gets it onto the ground in the lists, and its top stays (`tools/web-export/trees_ground.mjs`): only the site build has all the ground at hand, a phone never has. The meshes are read only
  where the site build did not run (a local server on the checkout). What the file does not say (the
  turn, the form, the tint of the leaves) comes from the place to the metre. So a tree is the same tree in a tile and in its far
  version, and stays one object while one of them gives way to the other. The tree meshes of the files never reach the GPU. The bark of a
  tree that is no instance stays as a solid that nobody sees (`SOLID`): a walker still meets its trunk and a ray still finds bark.
- **Cards first.** The first view needs the cards' pictures and nothing else of the trees: `loadCards` asks for them with the first
  tiles, and `viewer/ui.js` lifts the cover when they are in too. Until a form has grown, its trees are cards at every distance.
  Once the first picture is drawn (`drawn`, `app.hold`) `trees.grow()` loads `viewer/growntrees.js`. It grows each form
  in a worker (`asideLong`, `viewer/aside.js`), those of the trees nearest the eye first; where a browser starts none, in idle time on the page, 6 ms at a time (`SLICE_MS`: more where a frame takes long). A form that has grown comes in over its cards, at the
  same place and size and in the same light.
- **The change-over.** A tree that crosses the distance of the table goes over in 0.4 s (`SWAP_S`, `viewer/treelod-math.js`): meshes and card
  share its pixels by one screen dither (`treeDither`, `viewer/treecards.js`), and no other tree is half changed, so a picture from a place where the eye rests
  shows none that is. It is by time and not by a band of distances: on a phone, 40 m from a building, a band always has some
  trees in it, and one sees the pattern of the dither in their crowns. A tree goes over 1.5 to 8 m past the distance and back as far before it (`swapTo`), so an eye that sways on the spot
  changes nothing. The pick of what draws says where each tree goes; `trees.tick()` moves the shares on every frame. A tree that comes into
  view, and all trees after a jump to another place, are what they are to be at once. Between the near version and the middle one there is nothing to
  hide: by 55 m the vertex shader has closed the sprays that the middle version leaves out. A shadow is thrown by the meshes
  or by the card, never by both.
- **What draws** (`update` in `trees.js`, `viewer/pick-math.js`). Every tree within 2.6 km has its card, whichever way the camera looks, front to back; where its meshes draw all of it the card has no
  size. The cards are written and sent again when the eye has gone some way (15 m and more), not on a turn. The meshes near the eye are the triangles, so only those in the picture are drawn: a pick takes them
  from a view that is opened wider to all sides (`EDGE`), more the way the camera turns, by what it turns in a quarter of a second (`widen`), and some metres round that (`spareOf`). The moment a picture could show
  something else, and before it is drawn, comes the next pick (`holds`): no tree or plant is missing at the edge, however fast the camera turns or goes sideways. Else a pick comes at most every 250 ms, once the eye has gone a metre. A pick
  sends only the sets of meshes that hold other trees than before. The shadows have meshes of their own (`cast` in `viewer/growntrees.js`), the same shapes with the places of all trees in the shadow map's box.
- **On High** the occlusion pass (`buildComposer`, `look.js`) draws every mesh with a material of its own, which knows nothing of
  how a leaf or a card is cut out. So it holds the trunks and thick limbs, not the crowns and cards, and its occlusion is laid
  only where the picture shows the very surface it was reckoned of: a crown before a wall does not show the wall's.
- **Which form stands where.** `formOf(species, height, x, y)` returns `{ name, age, seed, key }`; trees with one `key` share
  their meshes. A tree is young under 9.5 m, grown under 19 m, else old (`AGES`): a leaf has nearly one size on all of them, so
  a small tree is no small old one. Each age has one to three forms (`seeds`), so a row is not one tree again and again; 52 forms
  in all. `PLACES` names what stands where the tiles say something else: the old red cedars before Cole Hall's south door are
  white pines there, and the wide oak before Morehead Hall, 18.7 m high and a column in the tile, takes
  the form of an old one, 1.35 times as wide (UNVERIFIED which of the two oaks there it is). Five trees round the stone church on Valley
  Road are named there too: the low wide one at the corner, one of many stems, two broad pines and a spruce. `wideOf` gives the width of an instance, so that the crown in leaf is as wide as the tile's tree. A tree is
  turned about its trunk only, never mirrored.
- **How a tree grows** (`viewer/tree-grow-math.js` `HABIT`, `grow`, `mesh`). A trunk, limbs and three levels of branches, each into the
  emptiest part of the crown and no further than the crown's outline. The width, the outline and the trunk's foot are measured on the
  trees of the tiles. Where those have not the shape of their species (the beech, the honey locust, the plane, the pin oak, the
  old tulip tree), the outline is set by eye beside photographs of the campus; so are the branching and the colours of
  all: UNVERIFIED. Thick wood is a tube. Near by, the trunk divides into its heavy limbs (`joined`): such a limb starts
  inside the trunk, as wide as it is, and bends into its own way and width; a lighter one has a collar. Thin wood is a ribbon that
  the vertex shader turns to the eye; where a twig is thinner than the target can show, it is drawn as wide as a line can be and
  only as many twigs as keep the tree's shade.
- **Leaves** (`viewer/crown-math.js`). `leavesOf(tree)` puts a spray on each last twig. `opening()` measures how much light
  comes in at each place of the crown, from 26 ways through the leaves that stand there. A spray that gets less than its species
  bears (`shade`) goes: the inside is hollow and the masses stand apart. `cards()` makes of each spray two triangles, bent
  across the middle: leaves of 7 to 13 cm on a card of 0.5 to 0.9 m. The cards of an old tree are up to 1.3 m long and take the
  second picture of their kind, a bough with more and smaller leaves.
- **Leaf pictures** (`viewer/leaf-math.js`). `leafAtlas()` draws 24 pictures in code into one atlas of 512 x 768 px (2.1 MB with its
  smaller sizes): for each kind a spray and, to its right, a bough. The needles of the white pine
  stand in brushes on the ends of the shoots, with sky between them (`brushes`): a brush as long as its shoot closes to a feather, and the crown looks made of ferns. Every picture at every size shows the same share of leaves as
  the kind's first one (`keep`), as light and as rough (`lively`). In the small sizes a pixel is full or empty, evenly
  scattered (`scatter`): a mean of what is there, cut at one half, has one smooth edge round all leaves of a card, and a crown
  50 m away looks like a few giant leaves. One size is read at a time: a mean of two shows fewer leaves over the cut than
  either.
- **Near and middle.** From 35 to 55 m (`LEAF_FAR`) 70 % of the cards close and the rest grow to 1.76 times their size and take
  the bough one after the other, in the vertex shader, together always the same area; the middle version draws a shorter range of
  the same buffers. Measured on the leaves alone, as a share of the crown's outline, for 10 and 30 m near, 60, 120 and 250 m
  middle: red maple .87, .86, .84, .83, .82; pin oak .79, .78, .76, .75, .72; honey locust .72, .70, .66, .65, .64; Norway spruce .90, .89, .87, .86, .85.
  At 55 m a middle tree covers what the near one covers within 7 %, for all twelve species, and is as light on the mean (within
  15 % for each).
- **Light on the leaves** (`viewer/leaves.js` `leafLight`). Each corner of a card carries what `opening()` found there. The sky
  reaches a leaf by that share, and so does the sun where no shadow map speaks (level low, or past the map's box), so a crown
  has a lit and a shaded side and dark hollows on every quality level. Leaves lie more level than the crown's own shape; the sun
  and the sky light a leaf from above, and from below one sees the clearer green that comes through. The leaves cast the
  shadow of slightly smaller cards, so that light finds its way in. Needles stand every way, have no lit face and do not fall.
- **In a wood.** What stands beside a crown takes the light from its sides. `crowdBook` (`viewer/trees-math.js`) keeps for each tree how much of the
  horizon the crowns round it hide, 0 for one alone, 1 in a closed wood; a tile that comes or goes changes it for its own trees and those beside
  them. `treeAmong` (`viewer/treecards.js` `AMONG`) makes shade of it, the same for leaves, wood and cards: none in the top 20 % of a tree, most of it
  where the crowns meet, more for a low sun than for the light from above. The sun's own shadow map holds the neighbours' shade already, so near
  trees lose the light of the sky alone. When the leaves are down most of it goes. The picture has one exposure for the whole campus, and an eye has not:
  so the trees next to an eye that is lower than they are lose almost none of their light, and it is dark further in (`treeCrowd`). Set beside the wood east of
  the campus in a photograph of July 2017 (UNVERIFIED; linear luminance, the mean and what 5, 25, 50, 75 and 95 % of the pixels stay under): photograph .053 | .002, .015, .044, .080, .138;
  a wood of 700 trees in the same sun .057 | .005, .024, .047, .074, .147 as meshes and .055 | .013, .031, .048, .068, .118 as cards, and the cards without this shade
  .064 | .025, .040, .056, .076, .126.
- **Colour.** `GREEN` (`viewer/treecards-math.js`) holds the leaf's own colour for each species, set so that a crown in the viewer's
  sun measures what the photographs say (linear luminance: whole crown / hollows / lit masses). From the air the photographs
  have .057 to .063 / .011 to .020 / .093 to .105; the maples, oaks and beeches measure .051 to .063 / .015 to .021 / .078 to .100, the
  honey locust .068 / .022 / .103, the white pine .055 / .018 / .084. `leafColour(name, a, b)` makes each tree a little lighter, darker,
  more yellow or more blue. The crowns of the land beyond (`CROWN_GREEN`, `viewer/farview-math.js`) and its trees keep to the same.
- **Wood under leaves.** `mesh(tree, { leafy: true, open })` leaves out the twigs that leaves hide, about half of the triangles.
  `woodShade` darkens it by how open the crown is there, and more so in leaf than on a day of snow.
- **Cards** (`viewer/treecards.js`). A card is a square turned to the eye at the tree's middle, as high and as wide as the tree, with a picture of
  the grown tree (its middle version). `tools/treebake/bake.mjs` takes the pictures: 14 rows (ten species grown, the old pin oak and tulip tree,
  the young white pine, the old red cedar) from 15 sides each (`TREE_AZ`, `TREE_EL`: 6 round the tree at 6 degrees, 6 at 36, 3 at 70), 128 px a picture. The
  vertex shader picks the side nearest to the eye's, turned with the tree. A picture holds no colour and no light of a day. It says how
  much of a texel the tree covers (`treecards.webp`), and at half the size which way the crown is open there, how open it is and how much of it is wood
  (`treecards-n.webp`). The card is lit from that by the same sums as the leaves, for four leaves that lean about the way the crown is open. What is left between
  the two, one leaf against the mean, is measured on the meshes and kept as a third picture (`treecards-tone.webp`). So a
  card has the tree's own colour and keeps its light and its hollows in every sun, snow and weather. Measured where the meshes give way, the mean of three
  suns: as light as the meshes within 7 %, as wide and as closed within 7 %, each species, with a shadow map and without. Where a tree is another form of its age than the one in the picture
  (`seeds`), it changes its shape a little there; an old tulip tree differs the most. The share that a tree covers goes to the samples of a pixel
  (alpha to coverage), with no blending and no sorting. The three pictures are 632 kB, 18 MB on the GPU. Bake again when a
  form, `GREEN` or the light on the leaves changes.
- **Cards from close by.** On the lite profile a card stands 40 m from the eye, and for the first seconds of a visit nearer still, where a texel
  of its picture is several pixels wide. There the fragment shader draws leaves in place of the blur (`cardLeaves`): shapes as large as a leaf that lie every way, each
  with a lightness of its own, as many of them as the picture says the crown is closed there. Needles are longer and thinner. A narrow tree's
  picture is pressed together sideways, the leaves drawn on it are not (`cardSide`). A trunk has furrows in the colour of its
  bark (`trunkTone`; the mean of the wood in a picture is that of twigs), and where the shadow map draws, a high sun leaves it in the shade of its own crown (`CARD_STEM`): before that it was tan and light beside
  the dark trunks of the meshes. From 40 m on (on a screen 900 px high) tufts of leaves take their place, twice as large and then four times, each spot of a crown at a distance of its own, and past 160 to 400 m the picture is fine enough alone:
  without them a card at 90 m had less than half of the light and dark from pixel to pixel that the meshes have there. The sizes: UNVERIFIED. An eye in or under a crown would see a flat
  picture hang in the air, so a card goes from 1.5 to 0.9 times its half width from the trunk; the meshes stand there as soon as they have grown.
- **Trees with no place of their own.** The trees of the land beyond (`far_trees.bin`, from the laser scan, see "The town") are always cards: a broadleaf that grows in about the crown's shape (`farShape`, `viewer/treecards-math.js`), sized to 1.3 times
  the LiDAR crown's width, at most its height. Trees of a tile that is not in memory draw from the list in the last level of its square, near ones as meshes too.
- **Bare trees in snow.** The trees that shed (`sheds`, `viewer/treecards-math.js`) stand without leaves while snow lies; pines,
  spruces and shrubs keep theirs. As leaves come down, a card of a spray closes in its own turn, and the wood that the leaves hid comes in. The
  shadow map is drawn again in five steps as they fall and as they come back (`shadeStep`, `viewer/weather-math.js`), so the shade on the
  ground goes with the leaves. Needles hold snow on the upper side of the boughs (`SURFACE.needle`), the lighter tufts more than the dark ones, so green stands between the white; from under the crown one sees more of their dark side
  (`boughSnow`). What green is left of them is darker and greyer; the cards the same, bough by bough: where their picture is lighter than what is round it.
- **Bare cards.** The trees without leaves have a picture of their own, baked as well (`treecards-bare.webp`, 230 kB, 9 MB on the GPU; `bake.mjs --bare` writes it alone and leaves
  the others as they are), framed as the summer's, from the grown bare tree. It holds two numbers: how much of a texel the wood covers, in five steps (as many as a pixel has
  samples), and how much of that is bark, the rest twigs, one number for 4 by 4 texels. `treecards.json` says of each row how level its branches run (`level`: the snow that lies on them). The picture loads with the first view when the season has taken leaves,
  else before the first snow or with the first day that has bare trees. If it does not come, all trees stand in summer green, and the next step of the clock or change of the time asks again. While a part of the leaves is down
  the card shows the wood in patches of no regular shape, fewer than the leaves that are down (`gapsOf`, `viewer/treecards-math.js`): behind a leaf that has gone hangs another. The leaves that are left shade each other less, on the card and on the grown tree alike: the crown is as open there as its share of leaves leaves it. The card
  lights it as round branches that run every way, by the angle between the eye and the sun, with the snow on their upper side: within 8 % of the meshes. On the lite
  profile a bare tree goes over to its card at 150 m, not 40 (`BARE_SWAP`), one that has lost part of its leaves in between: a picture 128 pixels high blurs the twigs of a near tree.
- **What is kept.** On the full profile sets of meshes stay until all together pass 28 MB (`KEEP_BYTES`); then those that no tree can need go, the longest unused first: the leaves of what sheds
  while all is down and white, the bare wood while all is in leaf. So a second snow finds its trees. On lite they go at once. They grow again before the first leaf comes back or falls. In the season each kind keeps only
  what its trees wear that day (`reachOf`): no leaves grow in December and no bare wood in June; on the days between a kind has both. Wood that grows behind the leaves asks for no new picture. While leaves fall, only the trees that show their meshes get both sets. The page gives up its own copy of a shape once the GPU has it; after a lost
  WebGL context the shapes are grown again. On lite, 14 sets are kept, those of the trees last near the eye.
- **Sending the places.** Every change of what draws goes to the GPU by `upload` (`viewer/treecards.js`). three.js uploads a mesh once per frame number, and a
  picture right after one with shadows finds its number used: it drew with the old places, or with none and kept that when the list had outgrown its
  buffers, so that all cards were missing. `upload` counts the number up. What an earlier call sent and no picture has fetched yet goes with it.
- **The season.** The trees follow the day that the Explorer shows: bare in December, young leaves in April, green in summer, colours in October. `viewer/season-math.js` knows, for a day
  and a species, the share of the leaves that is down and the colour of the rest. `followSeason` (`viewer/scenery.js`) gives the day to `trees.setSeason`, which dresses each tree, near and far, and hands the woods
  to `look.setWoods` in the same frame. The land beyond has no trees to dress: `woodsOn` gives ten sorts of crown (nine shed, one keeps its needles) and their mean, and the crowns that are painted on the far ground, the rows of trees before New York and the far crowns of the model take their sort by a hash of the place (`wxCrown`, `viewer/weather-glsl.js`), the mean where a pixel holds many. They are bare by the season or by the snow, whichever took more. A wood that is open shades its trees less (`open`), and its floor is brown with leaves (`LITTER`).
  Bare wood with no snow about it is darker and browner than beside snow (`BARE`, `viewer/treecards-math.js`). Lawns, beds and shrubs stay as they are: the shrubs of the tiles carry no species, so which of them shed is not known.
  "Sun and weather" > "Trees" has the choice: by the date, or summer. It is kept on the device (`campus-trees`), a link holds it only for summer trees (`s=1`), and `?season=0` or `?season=1` goes over both. The day and the trees of a link are set before the campus loads (`applyDay`, `viewer/ui.js`), so its first view has them. The default light of `?live=0` is a day in September: green.
  Dated photographs of the campus set the frame (October 2020 and 2024, December 2020, April 2023); the days of each kind, the sorts of the woods and all tones: UNVERIFIED.
- **Cost.** Triangles / draw calls of the trees alone (Medium, 1000 x 600, the picture | the shadow map). Lite, with the tiles' tree meshes as it was and now: the
  quad .09 M / 33 | .14 M / 23 and .02 M / 7 | .02 M / 7; before Morehead Hall .23 M / 62 | .14 M / 21 and .08 M / 13 | .08 M / 13; the Alumni Green .29 M / 76 | .22 M / 27
  and .04 M / 11 | .04 M / 11; the campus from the air .31 M / 146 | .35 M / 178 and .01 M / 1 | .01 M / 1. The full profile
  now: the quad .23 M / 88 | .22 M / 71, Morehead Hall .36 M / 74 | .34 M / 56, the Alumni Green .15 M / 72 | .14 M / 52, the campus from the air .03 M / 28 | .03 M / 17.
  A form takes 52 to 67 ms to grow, in idle slices of 6 ms each. The meshes of a visit are up to 23 MB on the full profile and 3 to 14 MB on lite.
- **Shrubs.** A shrub is a core and thousands of instanced leaf cards of about 2 x 5 cm (876,000 cards in 12 batches on the sw16 tiles),
  drawn whole at any distance before. Past the reach one card in 8 is drawn (`thinPick`, a hash of the index), grown by the
  square root of 8 about its own origin: the same covered area from an eighth of the cards. At 45 m a full card is 0.28 x
  0.61 px in the walk view, a grown one 0.8 x 1.7 px. The shrub's mean colour and covered area stay the same (rasterized: 111.7
  to 111.8 / 255 red, 209 to 210 px at 45 m); its speckle changes.

- **Bed plants** (`viewer/plants.js`, `viewer/plant-math.js`). The scripted beds hold thousands of plants (names with
  `clump`): 25 to 180 small pieces (twig cards, blades, blossoms), most of them round a closed core, 100 to 360
  triangles a plant. Plants out of the view are left out, by the same pick as the trees; their shadows come from meshes of their own, which hold the plants in the shadow map's box. A pick writes and sends a kind of plant only when others of it draw. From 30 / 40 / 60 m
  (Low / Medium / High) a plant keeps one piece in 2, from 80 / 110 / 160 m one in 6, and the pieces that stay grow so
  that the plant covers the same area in the same outline: a card both ways, a blade only across. A plant of more than
  1 m radius changes farther off, in proportion. Past 1,000 times its radius, where a plant is about a pixel, it is
  not drawn. The lighter versions are made from the tile's own mesh in idle time, once per mesh, without a download;
  until then every plant in view draws whole.

## Daylight against the photographs

By day the campus has the lightness and the colours that it has in photographs, not in one part by itself but as a whole: lit
walls, clay roofs, walks, lawns, trees, sky and the land to the horizon. The numbers come from ten drone photographs of
August 2016 to October 2024 and, for the lawns, from ground photographs of summer 2026 (© Montclair State University, looked
at for reference and not in this repository).

- **How it was measured.** The camera of each photograph is known to a few pixels. The viewer draws the same view at the same
  date and hour twice: once lit, once with one flat colour per material. Where the second picture holds one material, the median
  of the photograph is set against the median of the viewer. A photograph has its own exposure and its own white: each one is
  first divided by its own sunlit white walls, set to 0.58, the lightness they have in the viewer.
- **Exposure** (`exposureAt`, `viewer/haze-math.js`). 0.756 in broad day, so sunlit white walls keep their shape instead of
  burning out; 0.9 with the sun under 7 degrees and under a grey sky; 1.26 at night.
- **Sky** (`daySky`, `viewer/sky-math.js`). The clear sky of broad day follows six photographs read at the horizon, at 5, 15 and
  40 degrees and overhead: pale blue at the horizon, a full blue above, brighter toward the sun. It is laid over three's own sky,
  which is white near the horizon at any exposure that suits the campus, and only over the sky that is seen and that colours the
  haze; the sky that lights the shade is as it was. It fades out as the sun goes from 24 to 7 degrees (`broadDay`), so
  golden hour, dusk and night are as they were.
- **Surfaces** (`MEASURED` and `CLAY_ROOF_TONE`, `viewer/tone.js`; `COLOUR`, `blender/scripted/ground.py`). One clay for the red
  roofs, a warm sand grey for the walks, red-brown mulch, and the brick of the plazas, of Calcia Hall, Freeman Hall and
  Sprague Library.
- **Land** (`LAND_LIFT`, `STREET`, `viewer/farview-math.js`). Lawns and the open land have one tone by position, about a
  seventh as light as the white walls. The drone photographs show the lawns of October, December and April (olive, 0.05 to
  0.09) and of August (0.08); photographs from the ground of July and August 2026 show them as a fresh green, a sixth to a
  fifth as light as the concrete beside them. The viewer has the lawns of summer, as its trees. Modelled asphalt lies
  between the old streets of the photographs (0.11) and grey lots (0.19: `ASPHALT`, `viewer/tone.js`). The streets past campus
  have the tone of the scripted roads (0.19), lighter than the old streets were in the photographs: US 46 and its side roads go
  over from one to the other, and a change of tone there read as the end of the road.
- **Air** (`STATES.clear`, `viewer/weather-math.js`). See "Haze".

| Lightness (linear, 0 to 1) on a sunny day, white walls set to 0.58 | Photographs | Viewer |
|---|---|---|
| Walks of concrete | 0.33 to 0.38 | 0.34 to 0.35 |
| Brick paving | 0.28 | 0.27 |
| Clay roofs | 0.12 to 0.19 | 0.19 |
| Lawns (photographs of autumn, winter and spring; the viewer has summer) | 0.05 to 0.09 | 0.08 to 0.11 |
| Mulch | 0.04 | 0.04 |
| Land from 1 km to the horizon | 0.07 to 0.12 | 0.10 to 0.12 |
| New York, 21 km away | 0.19 and 0.27 | 0.25 |

What is left: the houses of the town stand out at 0.17 to 0.40 where the photographs have 0.08, because in the
photographs trees hide nearly all of them.

## Night sky

What the sky shows after sunset, for the date and time chosen under Sun and weather. Nothing here runs per frame except
following the camera; a still view is not redrawn.

- **Stars** (`viewer/sky.js`, `viewer/sky-math.js`). The 892 stars of the Yale Bright Star Catalogue brighter than
  magnitude 4.5 (`viewer/stars.json`, 24 kB, 10 kB compressed), at their J2000 positions turned to the campus horizon
  by the sidereal time (IAU 1982; precession since 2000, about 0.3 degrees, is left out). One `Points` draw on a
  sphere 31 km out, inside the camera's far plane, so buildings and ridges hide them. Brightness follows the
  magnitude scale, compressed (`starBrightness`), colour follows B-V (`starColor`, kept pale). They fade in from
  the end of civil twilight to nautical dusk (sun 4 to 12 degrees down), and out toward the horizon where haze and
  the region's lights hide them. The file loads the first time stars are due, so a daytime visit never fetches it.
- **Moon.** Its position from the low-precision series of the Astronomical Almanac (about 0.3 degrees), corrected for
  parallax (up to 1 degree from the campus). It is drawn at its real angular size (0.52 degrees) as a disc facing the
  camera and lit from the sun's real direction, so its phase and the side it is lit from are right without a phase
  formula. Its dark patches are a rough sketch of the maria (UNVERIFIED shapes). By day only its lit part shows,
  pale. It brightens the night sky with its lit fraction (`look.setMoon`).
- **Twilight** (`look.js`, the sky shader). three's sky gives no light once the sun is 2.3 degrees down, which left dusk
  darker than midnight. From sunset until the sun is 13 degrees down the sky shader adds the sun's light from under the
  horizon (`twilight` in `viewer/sky-math.js`): a deep blue over the whole sky, an orange band where the sun went and a
  rose band opposite, over the earth's own shadow. The hemisphere fill has a rise of its own for the blue hour (`light` in
  `viewer/weather-math.js`), so the ground only gets darker from sunset into the night. Fair-weather clouds lose their
  last colour as the sun goes and then stand dark before the blue. Set by eye beside a photograph of the campus taken 23
  minutes after sunset; UNVERIFIED colours and strengths.
- **Golden hour, opposite the sun** (`goldTint` in `viewer/sky-math.js`). three's sky is one flat grey there while the sun
  is low, and under 4 degrees it fell to a brown darker than the dusk that follows. Two photographs of New York from the
  campus (2023-02-11, and 2020-02-17 at sunset) show it cream to orange over the horizon, pale from about 4 degrees up and
  bright until the sun is gone. So the sky away from the sun is multiplied by a tint near the horizon (from sunset until the
  sun is 14 degrees up) and by up to 2.2 with the sun between 3 degrees down and 6 up. A test walks from golden hour to dusk:
  it only gets darker. How strong the colours are from day to day is UNVERIFIED.
- **Light dome** (`nightSky` in `viewer/sky-math.js`). The night sky over Montclair is never black: a navy glow low in every
  direction under a dark blue zenith, in two peaks with a dip between (`domeShape`): a broad glow and a bright core toward
  Midtown Manhattan (bearing 124 degrees), a weaker core over Newark and its airport (168 degrees), standing higher over the
  cities, and at the feet of the towers a pale band half a degree high. The colours and the band are set by a photograph of
  the towers from the campus (2019-11-13, an hour and a half after sunset); how the glow goes on above 1.5 degrees, where the
  picture ends, and away from the city is UNVERIFIED. The sky never gets brown between blue dusk and night (a test walks
  through it by quarter degrees). The environment sky has it too, so night reflections and the haze colour follow.
- **City lights.** The far houses (`far_houses.glb`, the house proxies in `context.glb`) light windows on their walls
  (the same panes that are dark by day; the proxies in cells of 3 m by 2.8 m storeys) one by one as it gets dark, up to one in four, from the sun 2 degrees up to 6 down. Which
  windows are lit is a hash of position: a pattern, not data. The materials' own shaders, no extra draw. New York
  comes on over the same time (`skyline.light`; see "Skyline").
- **Light after dark** (`look.js`). The hemisphere fill rises at night (sky `#5a6d96`, ground `#262a33`, up to 1.1). The one
  key light, by day the sun's, turns while its strength is 0 (`keyDirection`, `viewer/weather-math.js`): after dark it is a cool
  light (`#bcc8e2`, 0.3) from high toward the light dome over New York, so paths, lawns, walls and trees keep their shape at eye
  level and from the air. The warm light that the ground throws up onto the walls falls to a fifth, so lit windows stand out. The scene has the same lights at every hour, so nothing compiles at dusk. The exposure grows from
  0.9 to 1.26 while the sun goes from 1 degree up to 5 down (`exposureAt`, `viewer/haze-math.js`; broad day has less).
- **Lamps** (`look.js`, `viewer/lamp-math.js`, `viewer/lamp-glsl.js`). A lamp is known by its glass: posts placed as
  `Lamp_` instances, and every body of lamp glass in the scripted ground's meshes, by its material's name (`lampKind`,
  `bodies` in `viewer/lamp-math.js`; glass longer than 3 m is a pane). Its kind says how large its glow is, in what
  colour, how much light it throws and how high it hangs: a post on a walk, a light over a car park, a bollard, a festoon's
  bulbs (`clusters`: a string lights the ground as a few lights), a canopy light, a blue emergency phone. The globe and collar of one post count once (`onePerPost`);
  heads less than a metre apart are the letters of a lit sign and light nothing. The site build lists the lamps of all tiles once (`tools/web-export/lamps.mjs`, `lampsOf`) in the
  manifest, because the viewer holds only the tiles near the eye and a detail level has no lamps; a checkout without the list takes each tile's lamps as it comes in. They
  go on round sunset at full strength (`lampsUp`), as a photograph of the campus from three minutes before sunset shows. Each
  head gets an additive glow sprite just before its globe (a post's is 2.5 m, never more than 6% of the view's height; in rain, snow and fog it
  swells into a halo and dims with distance). **The light they throw** is one map seen from straight above (`paintLamps`), so
  every lamp of the campus lights the ground, walls, crowns and wet paving round it and none costs a light of its own. A
  texel holds the way to its lamp, the lamp's height and the light on level ground; every Standard material makes one light
  of it. The map lies round the view, a kilometre wide, two from the air (1024 texels, 512 on a phone); it is painted on the
  CPU after dark only, when the view has moved an eighth of it or lamps came in with a tile. It has one colour, so a blue phone
  keeps its glow alone, and no shadows: light reaches round a corner. Falling rain and snow shine in the lamps
  nearest the view (`nearestLamps`; 4 on Low, 6 on Medium, 8 on High, `QUALITY.lamps`). UNVERIFIED colours and strengths, set by eye.
  Inside an open parking deck the build names what the deck's own lamps light (`deck_lit_…`, `redhawkdeck/materials.py`): those
  walls, slabs and tubes glow in their own colour after dark (`litSurface`), so its floors stand lit behind the openings. The gas station on US 46 is
  lit the same way (`station_lit_…`, `route46/materials.py`), with the lit signs there; the lamps in its roof are lamps like the others.
  The ceiling over the pumps (`station_lit_ceiling…`) shows pale by day too (`groundLit`): in the world the sunlit ground lights it from below.
- **Floodlights** of the sports fields are lamps too (`field` in `viewer/lamp-math.js`), but off (`look.setFloods`): the film turns
  them on for a shot, and Sprague Field for a walker at dusk (see "Finds"). All heads of one mast are one light. The map of
  the lamps' light holds a lamp no more than 18 m over the ground, so a mast stands in it at 8.5 m (`MAST_LOW`) with the reach
  of its real height. No lamp shines on a material from lower than 30 degrees (`viewer/lamp-glsl.js`), and artificial turf keeps
  the lawn's small share of sheen (`SPEC` in `look.js`): else a floodlit field turned white far from the eye, like plastic.
  Floodlights are aimed so that the light lies even: where many lamps add up, `evenLight` in `viewer/lamp-math.js` holds
  the sum under 2.1 times one lamp's light, so the seats and walks under a mast keep their colour, and on snow the lamps'
  light is damped the more the brighter it is (`viewer/lamp-glsl.js`), as in a camera set for snow (UNVERIFIED numbers, set by eye).
- **Obstruction lamps** (`viewer/beacons.js`). Glass whose material name holds `lamp_beacon` is a red lamp on a tall tower
  (kind `beacon` in `viewer/lamp-math.js`). It comes on with the campus lamps, and by day in rain, storm, snow and fog
  (`beaconsUp`). It lights nothing round it and costs no light of the scene: all of them are one draw call of points,
  painted over what is behind them, because an added red vanishes against bright fog, and never smaller than about 0.6% of the
  view's height, so the lamps show from all over the campus. The glass itself stays plain red glass. On each tower the
  lamps at the top and at the middle height flash together, 30 times a minute, with a fade of half a second on and off
  (`flashing`, `flashAt`); those between burn steadily, as a [lamp maker's summary](https://www.flashtechnology.com/wp-content/uploads/2020/01/FAA-Advisory-Circular-70-7460-1L-key-changes.pdf)
  gives FAA circular AC 70/7460-1 for a tower of this height before its edition of 2015. Which lamps the real tower has and which of them flash is UNVERIFIED: no photograph shows them. A still view draws one frame
  for each step of a flash, 4 a second, and only with a flashing lamp on the screen; under reduced motion, on a low battery and 2 minutes
  after the last input (45 s on lite) all of them burn steadily.

## The campus as it is now

The campus opens at the time and in the weather it is in Montclair (asked for by Joe Amditis, 22 December 2026): after dark
with the lamps and the windows lit, in rain when it rains. Neither is stored; both hold until the visitor chooses another.

- **Time** (`viewer/clock.js`). `app.followTime()` puts the sun where it stands now and goes on with it once a minute, from
  the frame loop, so not while the page is hidden. Any other `setTime` ends it (`app.time.live`). Under Sunlight, Now goes back to the clock and Afternoon is the default light (`app.resetTime`).
- **Weather** (`viewer/weather-now.js`). `app.weatherNow.follow()` asks for the last hour's reports from the airport in
  Caldwell (KCDW), 4 miles west of the campus, takes the newest that says something (`readReports`, pure) and sets it with
  `by: 'live'`: what falls first, then fog that hides a kilometre, then the cloud (few clouds count as clear, scattered and
  broken ones as cloudy). Light and heavy rain and snow fall as such (`stateAt`), and what stopped within 45 minutes leaves
  the campus wet. It is there at once under the loading screen, else as a change of 6 s. It asks again every 10 minutes
  while the page is in front. The report's wind (`windOf`: speed, gusts, bearing) flies the flags and carries the clouds and what falls. The panel names the report, its wind and time, and the service.
- **One other host.** Besides the trains' relay, `api.weather.gov` is the only host other than the page's own that the viewer asks, approved for this one
  use (Joe Amditis, 22 December 2026). The request is one fixed public address with no cookie, no page address
  (`no-referrer`) and nothing about the visitor or the view; the service sees the visitor's internet address and the site's
  origin, as every host a page asks does. The info box's notes say so. Nobody is asked while a chosen weather shows, and
  `sw.js` leaves the answer alone. No answer within 8 s, or no report younger than 3 hours: a clear sky, and the panel says that.
- **Links** (`lightFor`, `lightIn` in `viewer/permalink.js`). A link to the campus as it is now holds neither time nor
  weather, so it opens as it is then. A chosen weather is in it, and a chosen time takes the weather it was seen in with it.
  A link with a time and no weather is from before there was any: its sky is clear.
- **The opening still** is of an afternoon, so the page's first script shows it only while the sun stands over 12 degrees;
  the welcome card says the time and the weather, and after dark offers the campus by day.
- **`?live=0`** opens the campus in the default afternoon under a clear sky and asks nobody. Every check, still and film
  opens the viewer that way (`still` in `tools/viewer-test/lib.mjs`; a test holds every tool to it), so that none depends on
  the hour. A check of the live opening gives the page a clock and reports of its own (`open(url, { now, reports })`).

## Tower clocks

The clocks on University Hall's tower (north, east and south sides) and on the tower of the NJ Transit deck (north side)
show the time the campus shows (`app.time`), as the clocks in Montclair show it: the real time, a chosen one, the default
afternoon or the film's. `viewer/clocks.js` turns their hands; the pure parts are in `clocks-math.js`.

- **Nodes.** The build (`blender/scripted/clocks/`) makes a dial, the mesh `SW_clock_<clock>_dial_...`, and two hands,
  the nodes `CLOCK_<clock>_hour` and `CLOCK_<clock>_minute`. The hands stand at twelve and carry extras `clock` in Blender
  world axes: `{ id, hand: 'hour' | 'minute', centre, axis }`, the middle of the dial and the way it faces.
- **Turning.** The hands are set when their tile arrives (`tile`) and at every `sun` event. A picture is asked for only
  when an angle changed. Nothing runs per frame. Seconds count too, so a hand may stand between two marks.
- **One pair of hands.** A tile with a clock is in no detail level (`hasClock` in `tools/web-export/pack.mjs`): it is drawn
  whole at every distance and stays in memory on lite. The dial and its hands are culled together, as if their radius
  were 20 m (`CLOCK_R` in `look.js`: to 1,000 m on Low), so a dial never stands without its hands.
- **No obstacle, no shadow.** The hands are left out of the collision (`world.js`). Dial and hands cast no shadow: they
  hang closer to the wall than the shadow map can tell apart.
- **In front of the wall from afar.** From 650 m the depth buffer cannot tell a dial from the wall 5 cm behind it, so dial,
  hour hand and minute hand are drawn a few of its steps ahead (`stepsAhead` in `clocks-math.js`, `look.js`).
- **After dark** the dials are not lit. No photograph shows them lit (UNVERIFIED).

## Weather

`app.weather` (`viewer/weather.js`) puts one of seven weathers over the campus: clear, cloudy, overcast, rain, storm, snow
or fog. It opens with the one over Montclair now (see above); one a visitor chooses is made up for the view. The buttons are under Sun and weather, the key is U (Shift+U goes back in orbit, where Shift is no run key), and a link holds a chosen one as `w=rain`.

`set(name, { seconds = 6, by = null, after = null, amount = 1, wind = null })` eases to a weather and emits `weather` `{ name, by }`; `seconds: 0` cuts to
it, ground and all. `after` goes with 0: as if that weather had stopped this moment, so `set('clear', { seconds: 0, after: 'rain' })`
is a wet campus under a rainbow. `amount` makes rain or snow light (under 1) or heavy (over 1). `hold(t)` stops the weather's clock at `t` seconds for stills; `step(dt)` moves everything on by
`dt` seconds, the change included, for films made frame by frame; `hold(null)` gives the clock back.
`keep()` returns a function that puts the weather back as it was, a change half way and the snow or the wet on the ground
included (the film). `ready` is false while the falling rain or snow is still loading or the bare trees are growing. `state` holds the numbers of the moment.

- **Only numbers change.** Every material carries the weather's shader text from the start (`viewer/weather-glsl.js`,
  joined to three's chunks once by `look.js`), and each block is skipped while its uniform is 0. A weather changes uniform
  values, light strengths and colours, the direction of the one shadow-casting light, and whether its own meshes show. It
  must never change the set of lights, `castShadow`, `shadowMap.enabled`, a define or a cache key: each of those compiles
  every material again while the visitor watches. The smoke test draws every weather twice and checks that none compiles the
  campus's own materials again.
- **State** (`viewer/weather-math.js`, pure). One flat record of numbers per weather (`STATES`); `between` blends two of them
  in the order the eye expects: wind, cloud from the west, light, distance, and the rain last; when rain stops it stops
  first and its cloud leaves last, to the east. The ground remembers (`stepGround`): wet in 8 s and dry again in 90, white
  in 20 s, then the snow lies a minute and melts in another. All looks are UNVERIFIED, set by calculation and by eye.
- **Light** (`look.js` `applyLight`). Under a grey sky the key light turns to the sky overhead while it is dark, with a 512
  pixel shadow map: soft dark patches under trees and eaves. The horizon colours of the haze are the clear sky's with the
  cloud's laid over them in JavaScript (`mixHorizon`), so nothing is read back from the GPU while the weather moves. Cloud,
  drops and flakes grey the haze (`hazeBlue`): a ridge that is blue on a clear day is grey in rain.
- **Wet and white ground.** One block at the top of three's `lights_physical_fragment` darkens and glosses what is wet, stands
  puddles on level paving and lays snow on what faces up. How each surface takes it is in `SURFACE`, by texture category. Soft ground
  takes snow whatever its normal says, so the low steps of a lawn drift over, and near the eye the snow lies in low drifts.
- **Leaves.** Between a tenth and half white (`bareOf`) the trees that shed lose their leaves, each leaf by a number
  of its own, the far cards texel by texel. From the first one on, branches grown for that day stand inside the leaves
  in place of the summer wood (see "Bare trees in snow" under "Trees and shrubs"). They are asked for with the first
  weather that brings snow (`loadTwigs`); until they are in, the leaves stay on, and then take at least 4 s to come
  down (with reduced motion they are gone at once). When the snow melts, they come back the same way.
- **What is under a roof** stays dry: `look.js` draws one depth picture of the campus from straight above (240 m wide, 128 m on
  phones, four times as wide for an eye in the air; trees, glass and moving things left out) when the view has moved an eighth of it or a tile came or went, at most
  twice a second, and only while something falls or lies.
- **Fog** is a layer 45 m deep over the lower campus, not a distance: from the air the roofs and Manhattan's towers stand
  out of it, and the sky over an eye above it stays open (`low` in `STATES`). After rain a thinner one lies in the valley.
- **What falls** (`viewer/precip.js`, loaded with the first rain or snow): instanced draws. Rain and snow have two boxes round
  the eye each: a small one with drops you can follow, and behind it a wide one that makes the curtain; splashes have a third.
  The shader keeps each drop at its place in the world while the box moves with the eye. In a lens longer than the usual
  50 degrees the boxes move ahead into the narrow view (`fallAhead`), so that about as many drops show.
- **Drawing.** Rain and snow draw a still view 30 times a second (15 on the lite profile) and drifting cloud 4, for 2
  minutes after the last input (45 s on lite; as long as a film or the tour runs); a drying or melting ground draws 2 until
  it is done. A closed sheet of cloud, but for a storm's, draws 1: it drifts so slowly and is so soft that no pixel changes by more
  than 2 of 255 in a second (`drawRate`). The film draws its clouds 8 times a second (4), and so does a night view toward New
  York, whose red lights pulse with the frames that are drawn. A GPU that makes most of the draws of 4 s later than an eighth of a second is spared the falling, until the next weather. With reduced motion or a low battery nothing moves: the sky and the ground still
  change. Lightning is left out with reduced motion; its flashes are 7 s or more apart, two pulses at most.
- **Sound** (`viewer/weather-sound.js`): recordings of rain, of a near strike, of thunder at a middle distance and far off, through the ambient sound's gain, so silent until
  that is on, and as loud as the weather is then. `rainMix` (`viewer/sound-math.js`) mixes four recordings of rain: soft rain on leaves (`rain`), single drops, most under a tree within 7 m
  (`drops`), a heavy shower (`downpour`), and rain on the window of the room the walker is in (`pane`). The rain swells and falls without a pattern, so steady rain turns into a shower and back; how much is UNVERIFIED. Thunder comes with the speed of sound, up to 50 s after its flash; a cut to other weather, or the speaker going off,
  takes back what is on its way (`hush`). Birds, insects and traffic give way (`STATES` `birdS`, `bugS`, `roadS`, `windS`).

## View owner

One module at a time drives the view (`viewer/view-owner.js`, wired in `app.js` as `app.view`): the user (null),
the guided tour, measure, the film or follow me. A module that moves the camera or the walker by itself, or holds the
view in one mode, registers with `app.view.define(name, { stop, mode, userDriven })`, takes the view when it starts
(`take`) and releases it when it ends (`release`). Taking the view stops the owner before it and cancels any eased
move and its landing. Input on the view (pointer, wheel, touch: `app.view.input`) stops any move and landing and
gives the view to the user. `app.flyTo` and `app.cancelFly` report who asked for each move: a move the owner did not
ask for (search, a label, the map, a share link, the overview) gives the view to the user. Measure and follow me,
which the user works in (`userDriven`: clicking measure's points, dragging to look while following), keep the view
through the user's input and moves; a move to a place still ends follow me, because it switches to orbit. `app.setMode` reports each switch: an owner that runs in another mode
(tour, measure and film in orbit; follow me in walk) gives the view to the user. What an old owner does while it
stops (its own release, a mode switch back) does not take the view from the new one. No module stops another by
name; walking directions are not an owner. The flow and the table of who ends how are in
docs/STATE-MACHINES.md "View owner".

## Film

`viewer/cinema.js` (Film, key N) is an idle screensaver: a slow camera over the campus, the city behind it and the railway,
in the light of a real sunset or sunrise and in four kinds of weather. It starts from the Film button or N, from a link with
`?film=<programme>`, and by itself after 30 seconds with no input (`IDLE_SECONDS`). Any pointer press or move, key, touch or
wheel stops it and gives back the pose, the navigation mode (fly looks from the old camera; walk stands where the walker
stood), the lens, the time, the weather and the trains. A pointer move counts past 12 px, and not in the first 2 s after a
start (the hand leaving the button). The film is a view owner (see "View owner"): starting it stops the tour, measure or
follow me; the tour, measure or follow me starting, a move another module asks for, or a mode switch stops it where the view
then is, giving back all but the pose and the mode.

**Shots are data.** `SHOTS` in `viewer/film-shots.js` holds the film's own 69 shots, each chosen from renders: keys for the
camera and for the point it looks at, its seconds, its lens in degrees (or `hold`, a dolly zoom: the subject keeps its size
while the city grows behind it), its light in minutes from sunrise or sunset, and what else it needs. The file's head
explains every field. `shotPose` (`viewer/shot-math.js`) turns a shot and a time into a pose: centripetal splines walked by
their length, an eased speed that never falls to nothing under a cross-fade, no roll. The teaser (`tools/teaser/path.mjs`)
uses the same splines. A lens is given for a 16:9 screen; `lensFor` gives a narrower screen part of the lost width back.

**Each film is drawn anew** (`planPlay`, `viewer/film-plan.js`). The maintainer asked for a film that answers to the place of
the visitor or to chance, or to both, over the whole campus, with a list of shots that keeps growing (Joe, 27 December 2026,
[recorded in #722](https://github.com/jamditis/campus-explorer/pull/722)). So a film has no fixed list. It begins near the visitor (`NEAR_YOU`, 300 m): with a shot of the library
there, or with a move made round one of the three nearest places. From there it goes over the campus. Each next shot is drawn
at random from those that fit the hour and the weather, and these make a shot more likely:

- this visitor has not seen it (`newness`). What played is kept on the device (`campus-film` in `localStorage`: the names of
  the last 200 shots and 16 programmes, nothing else), so the next visit begins with what is new;
- it is of another kind than the shot before it (`theme`: skyline, train, building, detail, art, stadium, lights, place, plan,
  walk, inside), and the film has had few of its kind;
- it looks at a place at least 200 m from the last one (`APART`);
- it does not look at the middle of the campus when a third of the film has done so (`MIDDLE`). Most of the well known
  buildings stand there, and without this a film stayed round them.

A film has one interior at most, and three views of the skyline. `tests/film-plan.test.mjs` holds the planner to all this over
some hundred films.

**To add a shot**, add one entry to `SHOTS` with its `theme`, its light and the other hours it suits (`hours`), and the weathers
if it needs particular ones (`air`). Then write its name into `tools/viewer-test/poses/film.json`, look at its pictures, and
let the tests and the smoke test check it. The planner needs no change.

**Programmes** (`PROGRAMMES`, in `viewer/film-shots.js`). A programme is a day and its weather: acts, each an hour (`HOURS`), a
number of shots, a weather, and whether the train comes by.

| Programme | The day it goes through |
|---|---|
| `evening` | the day shown: gold light with the train, dusk, night |
| `front` | a weather front: clouds, rain that begins in a shot, the train in rain, the sun on wet ground, a storm at night, a clear end |
| `fog` | fog at sunrise that lifts, then a clear day |
| `spring` | 28 April 2027, in young leaves: from sunrise to dusk |
| `summer` | 10 July 2026: a hot day, clouds, the train in rain, a thunderstorm, a clear night |
| `autumn` | 24 October 2026, in full colour: from morning to night |
| `night` | the day shown, from the last light on: rain comes, goes, and leaves wet streets |
| `winter` | 12 January 2027: sunrise over a white land, new snow, the train and the night in snow |

The first programme of a film suits the weather the user has on; else any can come, those shown longest ago more often, and never
the last one again (`nextProgramme`). With a date the user set, the seasons play only in their months, and a programme whose
weather the viewer does not have is left out. A row whose shot cannot show is skipped. Once 20 minutes have gone the film stops
at the end of its programme. A programme goes one way through the day; only the train comes when it comes.

**Shots made from the campus data.** One shot in each act, and sometimes the first, is made while the film runs, so new buildings
and interiors in the data get shots with no code change. None goes to a building that the film has shown, nor to the plants and
yards that serve the campus (`subjects`):

- a move round a building, quad or field of `viewer/places.json` (`moveFor`): round it, up and away from it, down to it, or
  from straight above, on the side of the sun. The other three are its alternates, should something stand in the way;
- `walk`: a glide at eye height along footways of
  `viewer/paths.json` (no streets, no steps) toward a building: from a node 30 to 120 m out, each step the edge
  heading most directly at it, up to 60 m, ending at least 15 m from its edge and before its roof leaves the frame
  (`frameWalk`: nearer, the picture is a piece of wall). The corners are smoothed; the camera looks at the building
  4 m above the ground where the walk ends, higher where its roof asks for it. Up to eight walks per building from
  different starts;
- `inside`, an interior glide in a `viewer/rooms.json` volume, one storey at a time: lines from each room on that
  floor and from a 4 m grid over the plan, in 16 directions, wherever the plan leaves 12 m ahead. The player ranks
  them by the clear space it measures ahead (the partitions are not in the plan), keeps those that start over the
  storey's floor, and fully checks the 40 with the most room. The glide stops 8 m short of the first wall and
  1.5 m short of where the floor ends, so a ledge over a double-height hall looks out over it. A storey where no
  line passes falls back to the other storeys. No glide is made in a building where one of the film's other shots stands. Housing has no interiors in
  rooms.json, so it gets none here (AGENTS.md rule 16).

**Floodlights.** A shot with `floods` turns on the masts of the sports fields (`look.setFloods`), and only for that shot.

**Light.** Each row stands at one moment of the day (`lightInstant`: minutes from the real sunrise or sunset), or runs a time
lapse through its shot (a light with a third number; the skyline shots run up to 56 minutes of dusk in 50 seconds). The lights of
the scene are the same at every hour, so nothing compiles at sunset. A light that stands still keeps clear of the last 12
minutes before sunset and the 4 after it: the sun is then lower than its light goes (`LOW_SUN` in `viewer/weather-math.js`,
1.15 degrees, or shadows would run for ever), so the shadows would no longer lie as the sun does.
`tests/film-shots.test.mjs` holds every row to that on every day of the year. In a time lapse the shadows follow the sun four
times a second (`app.setTime` with `step`, `look.update`), but the haze must change with the sky in every frame. Behind the still, `look.setLapse` runs through the light of the shot and reads the sky's horizon at 25
moments, so nothing waits for the GPU while the shot plays. Without it the haze stood still and then jumped: at sunrise the
land before the skyline went from gold to blue in one frame.

**Weather.** A row sets its weather behind the still, at once; with two names the second begins while the shot plays (`turn`:
seconds into the shot, and seconds it takes). `after` is the weather that has just ended: its snow or its wet ground still
lies. In a long lens little of the rain near the eye is in the frame, so `viewer/precip.js` moves the middle of its boxes
ahead (`fallAhead`) and about as many drops show as usual. 

**The train.** `railFor` takes a through train from New York of an ordinary weekday (`viewer/service.json`): the one that comes
nearest to 45 minutes before sunset (over the year 14 to 74 minutes before it), when the sun is low but still lights the
level ground. A film takes two or three of the shots with a train, each later than the one before (`trainShots`), others the next time:
along the foot of the campus, below its hill, in the station as its doors open, and out of it. The caption gives its time, on a day when that train runs. `app.trains.film(second)` puts
the trains at a second of that day and lets them run on with the frame's own time; the film gives the real clock back.

**Lens.** `app.setLens(fov, { near })` holds a lens until `app.setLens(null)`. The big views have a far near plane (3 to 10 m),
because the depth buffer cannot tell a path from the lawn 2 cm under it through a 12 degree lens. What the viewer decides by
size on the screen counts the lens in (`zoomOf`): small things culled, detail levels, the glow of lamps and trains. The
skyline needs no setting: each pixel shows the floors and lit windows it can hold through the lens at hand. `look.setShadowHalf` holds the size of
the box that casts shadows, so that their edges stay as sharp all through a shot. The ambient occlusion of the High setting
fades out from 1.5 to 3 km (`buildComposer` in `look.js`): beyond that the depth buffer is too coarse for it, and a long lens
showed the faults as black specks on the skyline.

**Joins** (`show`, `stage`, `compileNew` in `viewer/cinema.js`). The last frame of a shot is drawn and copied to a page canvas
(same task, so the drawing buffer is still there). Behind it the camera goes to the next shot's start, the tiles under it are
asked for first, up to 8 s, and light, weather, train, shadow box and lens change in one task; the shot starts once two
frames are drawn. Until then nothing is drawn behind the copy (`app.covered`): frames of rain that nobody sees would hold up
the tiles, the collision and the compile (a slow renderer took 4 minutes to find an interior in rain, now 12 s). The copy
fades out over 1.4 s as the shot moves, on an ease-out curve: most of the old frame is gone in the first half second, so a
dark frame over a bright sky does not linger as a pale double image. `join: 'match'` fades evenly over 2.2 s between two
frames of the same shape (Life Hall's round paving, Cole Hall's ring; `then` in the library). The film asks ahead (`expect`, over
`world.foresee`): for the full tiles and the levels that the shot sees through its lens, at its start and after each quarter,
then for those of the next shot, which come while this one plays, then for the place the user comes back to, where the cap
of the memory has room, else for the first levels there, so that it stands no more than a few pixels off as the film ends. A shot waits for its own within the same 8 s; when they do not come (a slow line), the next
shot waits 2 s at most, until one has all in time again: it shows with what stands. Nothing else of the campus is asked
for, so a film that starts by itself brings only what it shows. Three films of one programme, one after the other, load at most 108 MB
on a computer, 102 MB on a phone with the small ring and 106 MB on one with the large ring (`nearcount.mjs`, December 2026). Measured on a line of 50 Mbit/s: the first shot of the
evening comes after 9 s, the train on the line after 0.8 s, its approach after 4.5 s. With every tile asked for (`world.whole`) the big views (`far`) wait for `scene:complete` instead, once a film. A shot of one place whose tiles are not in, or failed, is skipped; the other candidates
on an interior's storey go with it. What came to the campus since the
last compile is compiled behind the copy too, in parallel (`compileReady`, `viewer/compile.js`, no longer than its 30 s
limit): else the first frame that shows it does so in one go, with nothing drawn and no input handled. A place name fades in at the lower left and
out again.

**With reduced motion** each shot holds one pose (`still`, the share of the move that stands for it) with its train
standing and its weather's sky and ground, and only the cross-fades move. The film plays in orbit mode with orbit's polar
limit lifted, so an eye-level camera can look up at a building on higher ground; stop puts the limit back.

**On a phone** the same films play, over the whole campus, with their weather and trains. The film asks ahead for each picture
within the phone's own ring and memory cap: the tiles round the camera and round what it looks at, and only those that the
picture shows. Beyond the ring the detail levels stand. A lens under 20 degrees is left out there (`NARROW`): it brings near what
the phone holds in little detail.

**Checks.** The film's own shots are checked in CI, not while a visitor watches (`hits`, run by `tools/viewer-test/smoke.mjs`
through `cinema.check`): nothing across the camera's path, every surface at least 0.6 m away (one and a half times the near
plane where that is more), no tree within 3 m of the lens (one mesh of a whole group of trees does not say where its crowns
are and is left out), nothing within 10 m ahead (`ahead`) at the start and the end. The same step runs through each time lapse
and measures that the haze never jumps. The checks do not see a wall or a pier
that crosses the picture: look at the moments between, too. `tests/film-shots.test.mjs` holds the pan to 15 % of the frame a
second and the camera inside the flight limit. A shot made while the film runs is checked before it shows (`settle`,
`clear`). Collision for it is built with `world.warm` (6 ms in a task, so input still stops the film at once): round the
whole path for walks and interiors; under each camera point and round the subject for a flyover. The checks then use built
collision only:

- flyovers: at least 25 m over the surface under each camera point;
- the subject in sight from each point: the first surface toward it lies within its radius plus 15 m (a walk must
  reach a wall; one blocked point in nine or thirteen is allowed);
- walks: at least 20 m from which the whole height of the building shows, ground under every point, no jump over 1.5 m
  between neighbours (a covered walk or bridge), no wall between neighbouring camera points, and nothing within 7 m in the
  sides of the frame (rays 12, 25 and 38 degrees off the view; 8 degrees down, level and 12 degrees up) at any point. Trees
  are not in the collision: their crowns and trunks (`app.treesNear`, ellipsoids of each crown's half-size and a 0.5 m trunk)
  may not come within 4 m in the frame's sides (rays up to 25 degrees up, the frame's top corners) or 6 m ahead and overhead,
  unless a wall stands in front of it, and the camera's path never passes through one (each segment between the points checked
  is tested too). A tree is let closer than a wall because campus paths are lined with them;
- interiors, at the start, middle and end of the glide: the storey's floor under the camera, a ceiling over the
  start, the first surface ahead (glass included) at least 8 m away, nothing within 2.5 m in the sides of the frame or within 2 m beside the camera (a wall or pane along the glide), no
  tree within 6 m in the frame (seen through the glass), and a subject
  with depth in view: glass within 30 m (rays pass through see-through materials), a void or stair ahead (a ray
  25 degrees down finds no floor at the storey), or an opening out of the plan. A look along a blank room fails.

A shot that fails tries its alternates, then is skipped (`skips` lists the last 20, with the reason; `joins` how long the
last joins took; `row` what plays now).

**Pictures.** A pose file's film strip takes a shot at given moments in a given light and weather, without playing the film
(`"strip": { "film": "city", "at": [0, 0.5, 1] }`, `tools/viewer-test/README.md`); `poses/film.json` has every shot of the
library in its own light. Look at them before a change of the shots, of the ground or a building near them, or of the light.

**Idle start** is checked once a second. It needs `idleSeconds` of no input (camera moves no event reports, such as
a gamepad, restart the wait) and nothing else going on (`idleBlock`, facts gathered in `viewer/ui.js`): the campus
ready, the tab visible, no view owner (tour, measure, follow me), no route or guidance, no search or place picker in use,
no dialog, the phone sheet closed, and no low battery. `?idle=N` sets the wait in seconds (0: off); automated
browsers (`navigator.webdriver`: the screenshot and smoke scripts) get 0 unless the URL says. When the film stops by
itself the idle start waits for real input before it fires again, so an unattended tab does not draw
forever. A hidden tab stops it.

## Finds

`viewer/finds.js` loads once, after `scene:ready` (`app.js`), with its data `viewer/finds.json`: four real places that answer a walker, each with the reason and its sources (`why`, `sources`; nothing of it is shown). In walk mode a place is met within its radius `r` and left at 1.4 times it, or 12 m past it for a wide one; where circles overlap, the place nearest in radii (distance over radius) takes over once it is 0.15 radii nearer than the current one, so a small place inside a wide one's circle is still met. The check runs on `camera` and `mode` events only, and while every place is far it waits as long as a fast walker (8 m/s) needs to reach the nearest one, so nothing runs far from them. There are no plaques, no notebook and nothing kept on the device: the viewer had them until the maintainer took them out (Joe, 27 December 2026, recorded in #716). Each place has a moment made for it (`viewer/finds-moments.js`); it runs only while the walker stands there and stops when they leave. Every sound of a moment is a recording (`viewer/sound/CREDITS.md`) and goes through the ambient sound's way out, so it is silent until the sound is on and follows its fades and pauses; it joins in if the sound is turned on while you stand there. `practice` (Chapin Hall, the music school): students who practise behind the windows, an instrument and singers by turns, with pauses, 9 AM to 9 PM Montclair time; that they are heard outside is UNVERIFIED, and the recordings come from two other conservatories. Cole Hall's bell is no moment of a place: it is heard over the campus (Ambient sound). `field-night` (Sprague Field): at dusk (`duskLevel`, the sun below 4°) the floodlights of the sports fields come on (`look.setFloods`), with a crowd across the field. `rink` (the ice arena): an ice hockey match, muffled by the walls. `hawk` (the TV Tower): a hawk shape circles 25 m up on a 70 m circle for a minute, low enough to show in a level walk view (one draw call, not with reduced motion or on the lite profile), and its call.

`viewer/finds-art.js` adds the art on the lawns that the tiles lack, from `finds.json` `art`: Secret Totem (one mesh, about 800 triangles, from the artist's dimensions; its spot UNVERIFIED) and 35 painted rocks from the university's Campus Rocks map near the Student Center and the Diner (one mesh per 160 m square, 720 to 1,620 triangles a rock, 8,820 for the one with several coats: an angular boulder cut by flat faces, `finds-math.js` `rockShape`, as three photographs show them, with bare stone at the foot and in worn patches; a rock with `colours` has several coats in patches, `rockCoat`; each leans with the slope and is sunk until no part of its foot is over the ground). Each stands on the ground once the tile under it is in, and is stood again if that tile had failed its retries and comes in later; the walker collides with both (`world.addSolid`). Visitors never read UNVERIFIED or other working words: the totem's plaque says its spot is approximate and the quarry's that the rocks' sizes are; the word itself is in `finds.json` (`art.about`) and the mesh names.

## Trains

`viewer/trains.js` runs NJ Transit's trains on the modelled Montclair-Boonton Line. It loads once, after the first `scene:ready`, and reads two files: `viewer/service.json` for the trains of the day and `viewer/tracks.json` for the tracks. The maintainer asked for the real service of each day and for late trains that are late here too (27 December 2026, recorded in #711).

- **Every day's schedule.** `python3 tools/places/build_trains.py` writes `service.json` from NJ Transit's open rail schedule (GTFS, no login): for each date the times at the station, the train numbers, and the minutes at Montclair Heights and Little Falls. So weekends, holidays and early closings are NJ Transit's own: 64 trains on an ordinary weekday, 63 on 31 December 2026, 12 on Martin Luther King Jr. Day, none on a weekend. Days that run the same trains share a timetable, the ordinary weekday's first. **Run it again when NJ Transit gives out a new schedule.** On a date the file does not hold (it ends on 30 April 2027) the ordinary weekday runs, and nothing on weekends and rail holidays (`timetableOf` in `service.js`).
- **Late trains.** `live-trains.js` asks a relay (`tools/live-trains`, #711) for the delays, because NJ Transit gives them only for a login. `RELAY` holds its address; when it is empty, nothing is asked and the trains keep the schedule. `readLive` checks the answer: agreed form, not more than 10 minutes old. A late train is late everywhere on the line (`planDay`'s `news`), a departure is never early, a cancelled train is not there. News must not make a train jump: it stays where it is and runs at half or one and a half times its speed until it keeps its new time, and waits at a stop until its new time to leave (`carryOn`, `settle`; more than 10 minutes at once are not made up, it is put where it is). A train that turns back is one train with two numbers: it stands at the platform through the news of either. A new plan keeps what each train did until then (`planDay`'s `had`): a train that came from the yard does not become another one's next run, one that waits for its departure waits however late that gets, and one whose departure is cancelled stands 45 s more before it goes to the yard. So news of one train moves no other. One train at a time stands at each side of the platform (`share`): when a late one holds a side, the next comes from the yard later or leaves for it sooner, takes the other side while its track still leads to both (`FORK`), or waits, a westbound one at Montclair Heights. These rules are chosen here and UNVERIFIED; two trains one behind the other can still come too close at Montclair Heights when the first is very late. The rate and the limit are chosen here.
- **What is asked, and when.** Every minute, only while the page is in front, the clock is the real one and a train comes within the hour or is on the line, and never with `?live=0`. The relay asks NJ Transit at most once in two minutes for all visitors together, which is enough for a line that shows whole minutes. The page asks less and less often, down to every 10 minutes, while the relay does not answer. The request is one fixed address with no cookie, no page address and nothing about the visitor. When the relay's host changes, change it in the list of approved hosts in this file too.

- **Bloomfield's trains.** The same script writes `bloomfield-trains.json`: the minutes at Bloomfield and Glen Ridge for each date, weekends too, in the form of `service.json`. While Bloomfield shows, `trains.js` (`visit`) runs this line in place of the campus's: `town-trains.js` `planTown` makes the day's trains, late ones late, and a train behind a late one waits before the map until the track is free. The relay gives the lateness at Bloomfield for trains that do not stop at the campus (`tools/live-trains/`). The tracks and stops are `routes` in `bloomfield.json`, made with the town from the model's own rails (`tools/town/bloomfield/rails.py`). UNVERIFIED: that trains keep to the right-hand track, their speed and their stand of 45 seconds.
- **Tracks.** `tools/places/build_tracks.py` makes `tracks.json` from the OpenStreetMap ways (ODbL, credited with the rest of OpenStreetMap), the modelled rails' tops where the tiles have rails, and the 3DEP ground beyond them. Four routes: away from or toward New York, by the main track (east face of the island platform) or the yard track (west face). Each holds its points, its stops with the platform's side, its speed limits and where the model has rails. Run it again when the rails in the model change; it needs a dump of the published tiles (`tools/evidence/dump_tiles.mjs`).
- **Track past the model.** The model has rails from south of Montclair Heights to just north of the campus platform (`rails` in `tracks.json`). Beyond them `bareTrack` lays a plain ballast bed and two rails on the same lines, one mesh for all of it, so a train does not run over a lawn; its height is the 3DEP ground's, so the ground can cover a part of it.
- **The day.** `planDay` turns a timetable into runs. A time toward New York is a departure, a time from New York an arrival. Trains stop at Montclair Heights when the timetable gives a time there. A through train (Little Falls) runs the whole line. A train comes and goes at the ends of the track data, where it fades.
- **UNVERIFIED** (chosen here, no source): right-hand running (the crossovers and OpenStreetMap's track numbers fit it), speeding up and braking, a 45 s stop, which platform face a train uses, six coaches with the locomotive at the end away from New York, the pantograph down on through trains, the crossover speed, and what a train that ends here does next: it becomes the next train that begins here 5 to 35 minutes later, or goes to the yard at Great Notch. The look of the cars is measured, see "The cars"; what no source shows is marked in `train-paint.js` and `train-model.js`.
- **Parked trains.** The source model has two trains parked at the station. `world.js` (`PARKED`) leaves them out of each tile, by their `NJT_` materials, so they do not stand where the running trains stop.
- **The cars.** A MultiLevel coach, its cab car and an ALP-45DP locomotive. `PLAN` in `train-paint.js` gives each place in metres with its source: the makers' main dimensions (Wikipedia), or measured in photographs through a plane fitted to the window corners. The photographs are references and are not in the repository. The main things to keep: eight separate windows on each deck, the side that reaches down between the bogies, one door leaf near each end, one broad stripe that changes blue, magenta, orange by lines and has its blue end at the viewer's left on both sides, a locomotive front that leans back with black wedges beside it. `tests/trains.test.mjs` holds them, and that the bodies are closed and no two faces share a plane.
- **The drawn sheet.** One 2048 x 1024 canvas (1024 x 512 in the lite profile) with a region for each picture (`REGION`); a cell of a wall shows one region, or the plain white one times its vertex colour. Glass has alpha 0.4 in it: the shader reads that as the mask for gloss and light after dark, so a window's frame and round corners stay dark; nothing is blended. The letters and 'NJ' are drawn with canvas paths and the device's own sans-serif font. Each car's number is one of eight in its row (`NUMBER_STEP`), picked by the train's number, so it stays as long as the train runs. 4518, 7522 and 7020 are in the photographs; the others are of the same series (UNVERIFIED).
- **Drawing.** Seven instanced meshes (locomotive, coach, cab car, bogies, door leaves, pantograph, lamps) and one set of points for the lamps' glow serve all trains, with one material and one texture; no light is added. A train is about 23,000 triangles. Each car sits on its two bogies, so a train bends through the curves; the locomotive's bogies, of another size, are part of its body. Doors open on the platform's side only: a leaf slides into the wall toward the car's end (UNVERIFIED). Windows and doorways glow with `duskLevel` of the sun shown. A standing train is solid for the walker (`world.addSolid`); a moving one is not.
- **Cost.** With no train on the line the module sleeps until the next one (at most 30 s at a time). With one, it asks for a frame (`app.redraw`) only when a train within 3.5 km (1.2 km on lite) is in the camera's frustum, is not hidden by buildings, and has moved half a pixel. Lite asks at most 30 times a second, 12 on a low battery. Trains cast shadows on the full profile; a moving train near the view redraws the shadow map at most 10 times a second. With reduced motion a train shows only while it stands at a platform.
- **In a film** (`film(second, { held })`): the trains stand where they are at `second` of the timetable's day and run on with the frame's own time, or stay there with `held`; `film(null)` gives the clock back. Drawn frames are not held back while a film runs, and the lamps' glow grows with a long lens (`zoomOf`), as everything else in it does.
- **Panel.** `#trains-row` gives the next train at the campus station (`trainRow`): the minutes to it within the hour, else its time, and only news beside that (late, early, cancelled), looked at every 5 s and not read out by itself; under it, one button for each station flies to a view of its platforms and both tracks (`WATCH` in `trains.js`).
- **Bloomfield.** The university's other campus and the town round it (`viewer/bloomfield.js`). The panel's switch "Montclair | Bloomfield", "Bloomfield campus" on the start card and the search go there: while a film of the train plays (docs/STATE-MACHINES.md "The film of a trip"), the squares that the visitor sees on arrival, the street kit and the far country come in (5 MB at the station, 8 MB at the start, half of that on the line), then the other squares follow, the nearest first (`bloomfield-math.js`). The switch and the start card play the station's scenes of that direction (`scenes`); a link and the search ask for a spot and show the train along the line. The film is the loading screen: it shows no words about loading, the place appears at the end of a shot, past the last shot a blurred picture drifts until it is ready, and "Skip" shows once it is. Until a square is there, plain lawn lies in its place, on a net of heights 40 m wide (`ground` in `viewer/bloomfield.json`). They stand at their true place in the campus's frame, 7 km south. What only a near eye can see (gutters, downspouts, the courses and pots of chimneys) is in a second file of each square (`near` in the list, `bloomfield_near_X_Y.glb`): a computer loads it 160 m from the eye and shows it from 100 m, and the light profile never asks for it (`closeUp`). The way back leads to the view that the visitor left. `viewer/away.js` puts the town in the campus's place and brings the campus back. The town's names (`places` in `viewer/bloomfield.json`, `tools/town/bloomfield/names.py`) take the place of the campus's for the labels and the search until the visitor goes back; `floor` is the ground at a place whose square is not there yet. The map (M) shows the town from above by its own model, without the walking paths, which only the campus has.
- **Small rooms.** A building of Bloomfield can have a room behind its door (`viewer/smallrooms.js`, pure part `smallrooms-math.js`). Each room is a model of its own in `models/rooms/`, listed in `viewer/smallrooms.json` with its door, its outline, its heights and its hash; `tools/town/rooms.py` and `tools/web-export/room_pack.mjs` write both. A room comes for a walker within 40 m of its door and goes when the walker is 70 m away. Until it stands, its door stays shut (`app.doors.free`), so nobody walks into an empty shell. While it stands, its volume is one of the interiors of `look.setInteriors`. Nodes named `MOVE_*` with extras `move` (a door's extras, `seconds` for the way and `rest` at each end) go to and fro while the camera is in the room; with reduced motion they stand still halfway. A room whose download fails is asked for again with growing pauses (`retryWait`).
- **Street kit.** Lamps, benches, signs, parked cars, poles, bushes and fences of Bloomfield are not in its squares. `models/kit/street.glb` (1.1 MB, `tools/kit/`) holds each kind once at three levels of detail, and comes with the first visit, before the squares. A square lists its props (`propList` in the scene's extras: kind, place, turn, size, tint, pitch, roll; `tools/town/props.py`). `viewer/props.js` draws each kind at each level in one call for each material, as instances, and picks the levels again when the eye has gone 3 m (`LEVELS` in `props-math.js`, by profile); a turn of the head writes nothing. Each square also gets one unseen mesh of boxes, so that a walker stops at a car or a pole, and the glass of its lamps for the light after dark (`look.js`). When the kit does not come, the place shows without it, and the next visit asks again. UNVERIFIED: where each prop stands but for the map's own stops, crossings and poles, and which car, bush or fence it is.
- **Hidden ride.** `viewer/ride.js` loads after the trains. Nothing on the opening screen names it. In walk mode, standing within 14 m of a train stopped at Montclair State University or Montclair Heights shows "Board to Bloomfield" (the maintainer's choice, [recorded in #741](https://github.com/jamditis/campus-explorer/pull/741)): with the key cap B on a computer, as a button to tap where there is no mouse. `app.toBloomfield({ arrive: true, shots })` plays the film (`ride-film.js`) while the town loads, then sets the walker down on Bloomfield station's platform (`platform` in `bloomfield.json`). Beside a train that stands at Bloomfield or Glen Ridge the two campus stops, Montclair State University and Montclair Heights, stand as "Board to" (`ride-home.js`), with E and H on a computer, and with no train the next one's time. The wide view offers it too while it looks at a station with a train at its platform (`watchedTrain`), as the panel's station buttons do. The ride waits for a real train, on weekends and holidays too, when none runs (the maintainer's choice, 27 December 2026, recorded in #713); so a walker on either platform with no train at it reads when the next one comes (`#ride-next`; `trainRow` with the stop's own minutes, as some trains go past Montclair Heights), looked at every 5 s and not read out by itself. The platform is known from where a train would stand on each track (`berths`). The film: the train that stands at the platform and leaves, then the same from above as it runs away down the line, and a short fade to the place. A town that is ready after the first scene is shown at its end; one that still loads after the last gets a blurred, drifting picture until it is there. The scenes are played in the viewer, not from a video, so they have the hour, the weather, the season and the train's sound of the moment; they take the trains of the timetable's ordinary weekday (`app.trains.film`). "Skip" shows once the town is ready, and it or Escape ends the scenes; while the picture stands, "Go back" or Escape returns the visitor to the platform. A visitor who asked for less motion sees one still picture of the train. The maintainer wants no black loading page beside the film (30 December 2026). `tests/ride-scenes.test.mjs` holds that each stop has such a train on the track its scene names, that it pulls away, that the camera is never in one, and that it looks at it. The maintainer asked for a cutscene that also covers the loading (29 December 2026, recorded in #713). The trip is a round trip, as the maintainer asked (27 December 2026, recorded in #713). The ride back disposes of the town, restores Montclair and sets the walker down on the platform of the stop, looking along it (`STOPS` in `ride-math.js`); the next trip needs no reload. `tests/ride-view.test.mjs` holds the way there and back, what happens when the town does not load, and both places against the committed tiles: the floor's height, the room under the canopy, the free way ahead, the trains beside it. When a station is rebuilt and the test fails, measure its place again. The phone step of the smoke test (`tools/viewer-test/smoke.mjs`) boards a train at the campus station and rides back to Montclair Heights. `ride-math.js` is pure and tested.

## Ambient sound

`viewer/sound.js` plays the campus's sound behind the speaker button at the top. It is off by default; the choice is
kept in localStorage. Every sound is a real recording, free of copyright or under a Creative Commons licence; nothing is
synthesised, and the walker's steps make no sound (Joe, 27 December 2026, [recorded in #721](https://github.com/jamditis/campus-explorer/pull/721); `tests/sound.test.mjs` holds
the modules to the first). Everything goes one of two ways to the master gain: what sounds outdoors through `outside`, a
low-pass filter and a gain that stand for the walls, and what sounds in the room through `inside`.

**Beds** (field recordings, `viewer/sound/CREDITS.md`). `layerGains` in `viewer/sound-math.js` sets each
bed's gain from the day of the year, the sun, the height and the place; `season` holds the days (UNVERIFIED, set from
what these animals do in New Jersey, not measured on the campus):

| Bed | When |
|---|---|
| `spring`, `birds`, `winter` | by day; most at sunrise (`birds`); April and May, spring to autumn, November to March |
| `cicadas` | July to September, most in the heat of the afternoon |
| `insects`, `crickets` | after dark, summer and to October |
| `peepers` | spring nights, loud at the two ponds (`PONDS`), faint elsewhere |
| `leaves`, `dry` | trees in leaf; dry leaves in autumn; more in wind |
| `traffic` | a faint hum everywhere that rises within about 100 m of a street (`viewer/paths.json`), 8 dB softer at night |
| `wind` | under everything, louder high up |
| `room`, `vent` | indoors: the air of a large empty hall, the ventilation of a small room (`indoorGains`) |

Animals fade as the camera rises, full at 40 m over the ground and gone at 400 m. The weather's shares apply on top.
A bed is fetched the first time its gain is over 0.005, stops 12 s after it falls under that, and leaves the memory after 2
minutes more.

**No people without people.** The buildings stand empty, so nobody is heard in them: no voices, no steps, no busy hall (Joe,
28 December 2026, [recorded in #725](https://github.com/jamditis/campus-explorer/pull/725)). The crowd at Sprague Field at dusk, the match in the ice arena and the practice at
Chapin Hall belong to "Finds".

**No loops to the ear.** `viewer/sound-bed.js` plays each recording as two voices, to the left and to the right. Each voice plays
passages of up to 16 s from random places (`passage`), each 3 % faster or slower at most, faded one into the next with equal
power; six seconds are always laid out ahead. On top of that each bed's gain swells and falls by itself (`breath`), by 1 to 7 dB over
9 to 24 s, and the leaves with the wind.

**The mix is layered: each sound as loud as it is beside the others** (Joe, 28 December 2026, [recorded in #725](https://github.com/jamditis/campus-explorer/pull/725)).
No module sets a loudness of its own. `viewer/sound-levels.js` holds one table for every recording, `LEVELS`, in dB(A) as in the
world: light wind 28, leaves 30, a spring chorus 50, a wren 65 and a crow 70 at 10 m, a train 88, near thunder 97. A few are known from
published figures (the file names them); the others are UNVERIFIED, set between those. One law leads from there to a gain:

- **Distance** (`fromAfar`): 6 dB less for each doubling, and a little more for the air. It holds for each call, the train, the bell, the
  doors, the hawk; the air also takes the high tones of what is far.
- **The loudspeaker** (`played`): the world has 100 dB between a leaf and thunder, a room with a loudspeaker about 30. So 10 dB in the world are 6 dB
  here, over 60 dB(A) 3 dB, and nothing goes over -11 LUFS. The order stays, the steps are smaller. HDR audio in games does the same.
- **Depth** (`DEPTH`, `viewer/sound-bed.js`): in one recording too, not every bird is as near as the next. Each passage has its own distance: near and
  clear, or up to 14 dB softer and dull. A sound that is all round, such as the air of a room, has none.

The recordings are stored equally loud (beds -23 LUFS, calls -20 LUFS at their loudest 0.4 s), only so that the table means the same for each.
To change a balance, change its line in `LEVELS`; to add a sound, add its line (a test asks for it). The master goes through
one gentle compressor (`GLUE`): thunder or a near call pushes the rest down a little and nothing clips; `TRIM` takes its make-up gain
back. Measured with the real modules in an offline audio context, 40 to 100 s for each scene: a spring dawn -26 LUFS, a July afternoon -23,
a summer night -26, a winter day -27, rain -27, a storm -19, the College's lobby -35, an office -36. Alone, in the spring dawn: birds near and
far -27 (from -43 to -17 as they come and go), the street 12 m away -31, wind and leaves -36.

**Single calls** (`viewer/sound-life.js`): a robin, a song sparrow, a wren, a nuthatch, a woodpecker, a jay, crows, a flicker, a killdeer, red-winged
blackbirds at the ponds, geese overhead, an owl on winter nights. `callsNow` lists what can be heard now and `callGap`
says when the next comes. A bird sings on from the same tree for a few calls (`bout`), never the same take twice in a row, some loud and
some soft. A call comes from a real tree near the visitor (`app.treesNear`) through a panner, so it has a
direction and a distance. The nearest running train within 900 m is heard from where it is, and one that slows into the
station with its bell and brakes.

**The hour bell** (`BELL`, `strokes` in `viewer/sound-math.js`): while the campus goes by the clock, the bell in the south
gable of Cole Hall strikes the full hours, one stroke for each: three at 3, twelve at noon and at midnight (Joe,
27 December 2026, [recorded in #723](https://github.com/jamditis/campus-explorer/pull/723)). It is heard from its place, so it is loud on the lawn before the hall and
faint at the stadium, and through walls inside. A time that the visitor chose stands still, so nothing strikes then, and
a recording that comes more than 5 s after the hour is not played. The stroke is another college's bell tower, and how far it carries is UNVERIFIED.

**Screech's call** (`viewer/sound-walk.js`): on `jump`, in third person as Screech, one take of `screech`, never over the last one, and none
when it comes more than 0.2 s late. It is the one sound that is made in code (`tools/sound/screech.py`), stored as a file like the others.

**The walker** (`viewer/sound-walk.js`): in walk mode, rays to the ceiling and the walls give the room's size every
0.4 s. In a building with rooms (`viewer/rooms.json`) the outside is dull and quiet (`throughWalls`), less so near an open
door; a deck or a canopy counts by how closed its sides are. Entrance doors are heard as they open and shut (the `door` event of `viewer/doors.js`).

**For other modules** the sound gives its recordings: `clip(name)`, the takes of a single sound, and `loop(name, out)`, a loop
that runs into `out`, silent until its gain is raised. The rain and the thunder (`viewer/weather-sound.js`) and the moments of
"Finds" use them; each file is fetched the first time it is wanted.

All levels are UNVERIFIED: set by meter from the recordings, not measured on the campus.

The gains follow the sun and the date of the time shown, so the film's clock moves them too. They are worked out again on
a camera move (at most four times a second, and once a second while the sound plays so the last move counts; the height
over the orbit target in orbit, eye height in walk, and over the built collision under the camera, twice a second, in
fly) and on a new sun position, and glide to the new value. The browser loads one format: Opus in WebM where it plays it,
else AAC (Safari on iOS); if decoding the Opus file fails it falls back to AAC. The passages stay inside `loopBounds`,
which skips the silence an encoder adds at either end.

Autoplay rules: the AudioContext is created only on a tap or key. With the saved choice on, the sound starts at
the first tap or key on the page. A hidden tab, a low battery (the sway rule), and a browser interruption (a phone
call) silence it; it comes back when they end. The film keeps the sound as it found it: silent if it was off.
States: docs/STATE-MACHINES.md "Ambient sound".

## Moving to a place

Search results, place labels and the guided tour fly to a place through `app.placePose` and `app.flyTo(pose, { land: true })`; the minimap keeps the current camera offset and lands too. The first guess of the ground uses collision that is already built (it never stalls a frame), else the full lookup where the tiles are in, else the last detail level there, within 1 m (`world.roughGroundAt`), else the campus floor (`bounds.min.y + 20`; far-field ground wider than 1 km does not count toward `bounds`, `inCampusBox`: the north model's `BD_farfield_3DEP_ortho` reaches y -54 and had put that floor 150 m underground). That guess is often wrong: far from the view the collision is not built and the tiles may not be in, and before this rule a camera framed on the floor fallback could end under a hill or a roof. On arrival the landing step waits for the tiles under the target and the camera, builds their collision, and applies `landPose` (`viewer/pose-math.js`): a target off the ground moves to the highest surface there and the camera moves with it; a camera less than `CLEARANCE` (3 m) above the highest surface under it is lifted. The landing is the last step of the move: user input on the view, a new move or a mode change stops it, and `flyTo` resolves after it. Permalinks, the overview and the top view are poses, not places: they are not landed.

## Walking character

`viewer/player.js` moves the walker and both cameras; `viewer/avatar.js` is what third person shows. The first walk loads the module
and the chosen character (`models/walkers/<id>.glb`, 125 to 165 KB), not the page's start.

- **Gait** (`gait` in `avatar-math.js`): the character's speed is the ground it really covered, so it stands while it pushes against
  a wall. The speed gives the mix of standing, walk, jog and sprint, and the mixed stride (from the file, measured by
  `tools/walker/rig.py`) gives the pace of the cycle: the foot on the ground does not slide.
- **Feet:** a ray down at each foot, up to 0.55 m over and 0.6 m under the walker. The hips come down for the lower foot, two-bone legs
  reach for the ground, soles lie along a slope.
- **Turning:** the body turns the way it goes and leans into it; the head turns to where the visitor looks, up to 63 degrees.
- **Camera:** 3.6 m back over the right shoulder, right behind on an upright phone, where the thumb is on the left. It trails the walker a little, and stairs and
  jumps more softly. A ray from the head keeps it on this side of walls, first behind the head. When something comes between, the camera
  comes in within about a fifth of a second with no jump (`createReach` in `avatar-math.js`), so it can look through a wall's end for a few frames; it goes out gently. While the walker moves, it also looks 0.3 s ahead along the way they go and turn, and draws in before the wall is there. A post with room on both sides is no wall; a tree's trunk is (`app.treesNear`). The body thins out from 1.1 m and is gone at 0.55 m.
- **Walls beside it:** the walker is 0.3 m wide to each side for every character, so all go through the same doors. The body is drawn up to its
  `GIRTH` (`avatar-math.js`: the hands in a run) off walls and posts higher than 0.55 m, and in the middle of a narrow way (`beside` in `avatar.js`);
  while it stands and the page draws for something else, a door that opens, it looks again four times a second.
- **Curbs:** a step is up to 0.5 m. A steep face stops the walker, unless level ground lies within 0.32 m up its slope and at most one
  step over the last level ground (`overFace` in `player.js`): the sloped face of a curb, or a thin ridge.
- **Shadow:** each file holds a second mesh, the same points in a third of the triangles or a little more; only the shadow map draws it.
- **Screech** (`viewer/screech.js`, loaded with him): a cyclops 1.1 m high, on a skeleton of his own without knees. His feet hang from the hips
  and move by themselves, and on a stair he stands between them. The eye goes first to where he looks and blinks while he moves; the mouth
  opens and the tongue comes out in a run and a jump. After a run of more than 4 m/s he wobbles for 1.15 s; he stumbles through a landing.
  After 15 to 20 s of standing he looks the wrong way and scratches his belly for 3.4 s, and nothing is drawn between; never with reduced motion
  or a hidden page. All of it is his look: the walker's place, speed and control stay the same as for the others.
- **Rest:** when the walker, the turn, the landing and the feet have settled, `step` returns without a ray, a draw or a new shadow map.
  The character does not breathe while it stands, for nothing is drawn while nothing moves.
- **Phone:** the stick walks up to its ring and runs past it (`stickLeash`); beyond that the ring follows the thumb.

## Follow me

In walk mode the "Use my location" button (top left) lets the phone drive the walker (`viewer/follow.js`). It reads `navigator.geolocation.watchPosition` (high accuracy) and the compass. **The position stays on the device:** the page sends nothing, and nothing stores or logs it unless the page was opened with `?sensors=1` (`viewer/sensorlog.js`, #271): then a "Sensor log on" button under it (shown on phones too) keeps the raw compass and GPS values in memory until the page closes or the next follow session starts; tapping it copies them to a file or the share sheet. The page itself sends nothing. From the first fix until the view moves to a place (any `fly` event: search, overview, a share link), the address bar holds no view (`app.follow.private`), so a copied link or the browser history cannot carry the user's position; Share says the link leaves it out.

- **Position.** Each fix goes through `latLonToLocal` (`geo.js`) into a constant-velocity Kalman filter (`createTrack` in `follow-math.js`, the fix's accuracy as its noise), so a ±5 m jitter does not shake the view. The first fix uses `player.teleport` (waits for the tiles there); after that `player.guide` holds the filtered point and walk mode eases toward it (rate 3/s) with no wall collision, since GPS crosses what the model gets wrong. The eye stays 1.65 m over the surface under the walker (a ground ray from 1.5 m above the feet). A fix with accuracy worse than 80 m is not used. A fix more than 150 m outside the campus tiles leaves the walker where they are and says how far away the user is. A blue ring on the ground shows the accuracy radius.
- **Level.** A fix carries the phone's altitude: W3C height over the WGS84 ellipsoid on Android, CoreLocation's height over mean sea level on iOS. `navd88` (`follow-math.js`) turns the ellipsoid height into the model's NAVD88 with the GEOID18 geoid height on the campus (`GEOID_N`, -32.324 m, NGS). On each fix `pickLevel` chooses, among every walkable surface there (`world.groundsAt`: ground, deck levels, floors, stair landings), the one nearest the floor under the phone (that altitude less `HOLD`, 1.3 m, the phone in the hand) when `altitudeAccuracy` is 8 m or better, read at the walker's own point (another level there is another storey over the same spot, never the next stretch of a slope), unless the walker's own level is within 2 m of being as near (no flipping between floors on altitude noise). It goes to `player.guide.y`, and the glide reads the ground from that level when it is another storey (`glideFrom` in `ground-math.js`: more than 2.5 m away), else from the higher of the walker's feet and that level. Without a good altitude the walker stays on its own level; the first placement then takes the ground floor inside an interior (`standY`), else the lowest surface. The readout shows the walker's own height, so it shows the chosen level.
- **Heading.** Held up, the view looks where the back of the phone points; held flat, where the top of the screen points: the top edge, or a side edge when the screen is turned to landscape (`screen.orientation.angle`). `phoneView` takes both from the W3C rotation matrix of alpha, beta, gamma as one vector: the screen's top edge weighted by how far the back points down, plus the back weighted by (1 + the top edge's up part) / 2. The two never cancel, so the view turns smoothly through every tilt and roll, and held upright sideways it follows the back. The iOS offset is learned on the portrait view, so the screen's turn never enters it (`orientHeading`). Pitch follows the tilt (-60 to 45 degrees). Android sends `deviceorientationabsolute` (alpha from north); iOS sends a relative alpha plus `webkitCompassHeading`, so the offset between them is learned and eased, only while the phone is clearly flat or clearly upright. Both report magnetic north; `DECLINATION` (-12.4 degrees, WMM2025 for the campus in late 2026) turns it into true north, then the grid convergence into the viewer's yaw. The GPS course (`coords.heading`) is not used: a compass that is off stays off. Heading eases at 10/s, half that for turns under 1.5 degrees, so a still phone does not shimmer. iOS asks for motion access only from a tap (`DeviceOrientationEvent.requestPermission` runs first in the button handler). With no compass the user turns by dragging as usual.
- Tapping the button again, or leaving walk mode, stops it, clears the watch and cancels a placement still waiting for its tiles; a stop while the iOS motion prompt is open wins over the prompt's answer. The first fix stands the walker on the ground floor of a building with an interior (`standY` in `rooms-math.js`), and elsewhere on the lowest surface there (the ground), not on a roof. A fix under the roof of a building with no interior (`outsideRoof`) puts the walker, and each later fix's glide point, on the nearest open ground outside it; without a compass the first placement faces the building (#584). A good altitude, or the walker's own level, on the top surface there keeps the walker on it (a parking deck's top level). The outside point keeps its side of the building (`openGroundNear` with `toward`, within 60 degrees of the side taken) and moves along it with the fix, until the other side is 10 m nearer (`keepAim`, `AIM_SLACK`), so GPS jitter in the middle of a roof does not swap it. A parking deck's top level (`isDeck`: its object or material named as a deck, ramp, parking or garage, `world.topAt`) is not a roof.

## Path network

`viewer/paths.json` is the graph walking directions route on. `python3 tools/places/build_paths.py --cache DIR` builds it from the same OSM API calls and cache as `build_places.py`: footways, paths, pedestrian ways, steps and crossings, and streets at a cost (motorways, trunks, private and `foot=no` ways left out), split at shared nodes (two ways between the same junctions both stay, such as stairs beside a ramp), clipped to the campus tiles, shapes simplified to 0.6 m, and pieces under 60 m long in total dropped. Ways marked indoor, corridors, ways on another level, and any stretch that runs inside a building outline or crosses one of its walls, multipolygon buildings and their courtyards included (unless OSM maps it as a passage through the building, or `tools/places/known_walks.json` lists it, such as the walk under the bridge between Schmitt Hall and Finley Hall; one marked `bridge` there counts as level, because the heights are bare earth, and one with a `grade` has the slope measured on it, such as the ramp to the Kasser Theater's terrace; `steps` marks a stair, `free_end` a walk that stops at a door; its `closed` list takes out paths of the map that no longer exist, such as the one through the hedge on the School of Business's south lawn) are left out, so a route never goes inside a building: it ends at the entrance (AGENTS.md rule 16 for housing). Where the map draws a path the walker cannot follow on the model (seating or a ledge higher than a step across it, ground steeper than the walker climbs), `viewer/paths-blocked.json` names the edge and the way it is shut, and `parsePaths` routes round it that way (`oneWay`; down the same edge is fine; shut both ways, `blocked`). A place with no route left keeps its route over the blocked edge (`route.js`, the graph without the list). `node tools/viewer-test/routecheck.mjs` writes that list (a door where a path ends does not shut it): it walks every edge each way on the whole model as the walker moves (`player.js` `tryStep`: 0.2 m substeps from the top surface, or, where a bridge, its barrier or the roof of an open arcade is on top, also from the ground under it (`tools/viewer-test/standing.mjs`), a step of 0.5 m, rising ground steeper than `normal.y` 0.45 or no ground ahead stops it) and checks its body at knee height against wide, low pieces (`bigOnly`) whose top stands more than a step over its feet. At a stop it steps aside, up to 1 m to either side, as a walker does round a post, a litter bin or a stair's middle rail. Run it again after a model change near paths.

- `nodes`: flat `[x0, z0, x1, z1, ...]`, 0.1 m, in the frame of `places.json`.
- `edges`: `[a, b, flags, grade]`. Flags: 1 steps, 2 steep, 4 street, 8 crossing. `grade` is the steepest 20 m stretch along the OSM edge in percent (end to end for an edge under 20 m, and over the last 20 m before its end; under 2 m is level), from the USGS 3DEP 1 m bare-earth DEM sampled every 10 m (0 on bridges and tunnels, where the DEM is not the walking surface; -1 where the DEM gave no height, which is unknown, not level). Only a complete DEM answer is cached; a failed, partial or unreadable one is tried three times, then those heights are unknown. Steeper than 8.33 % (1:12, the ADA ramp limit) sets the steep flag. A DEM cell on a wall or kerb can still read steep: the grade is evidence, not a survey.
- `entrances`: `{ osm, node, mapped }` for each building in `places.json` the graph reaches. A door the model has and OSM does not, listed in `tools/places/known_doors.json` (Cole Hall's north gable doors, the Kasser Theater's porch doors, and Red Hawk Deck's glass door, the one parking deck with an entrance), comes first: the path point nearest it within 15 m, `mapped: true`, and the path on each side of that point gets a grade of its own (past the door the DEM is filled in under the building), beside the building's usual entrances, which a step-free route uses when it cannot reach the door (`goalsFor` in `route-math.js`). OSM maps no entrances on the campus yet (Nov. 2026), so every other one is `mapped: false`: a footway dead end within 6 m of the outline, or a path point within 3 m of it, else the nearest point on a path within 25 m, which splits that edge (UNVERIFIED). An `entrance=*` node on the outline in OSM replaces the guesses for that building the next time the file is built.

## Walking directions

In walk mode "Go to a place" (under "Use my location") opens the same search as the main one (`app.finder`), over the campus alone. With an empty box it offers the last two places walked to and then the places most visitors look for (`suggestPlaces` in `places.js`), nearest first, each with its distance in a straight line; the arrow keys step through the list. The main search and the place labels lead there too: a pick is a walk in walk mode and a flight in the other modes (`app.pickPlace`), and the small button beside each result does the other of the two (Shift and Enter on the keyboard). `app.walkTo` starts a walk from any mode: at the campus's start when the view is a wide one or looks at the place itself, else where the view looks. Choosing a place routes from the walker: the GPS point when follow me is on (`player.guide`), else where they stand. `route-math.js` snaps the start onto the nearest usable edge within 120 m (part way along it; if that piece of path cannot reach the place, the next of the six nearest edges), then runs A* to the place's entrances from `paths.json` (a place with none, such as a lot or a field, ends at the nearest point on a path beside it). When the route starts more than 8 m from the walker, the card says how far. Streets count 1.25 times their length, so a footway is preferred where one runs alongside. The step-free box leaves out steps and steep edges; if nothing is left, it says there is no step-free route on the path map. The card gives the walk in metres and minutes at 1.3 m/s, and says "Entrance approximate" when the entrance is a guess from the path map (UNVERIFIED), and when the route has stairs or steep stretches. The graph is fetched the first time the picker opens (29 kB gzipped). Leaving walk mode clears the route. A room routes on inside the building (see "Directions to a room").

### Navigation HUD

`viewer/nav.js` follows the `route` event. The route is a ribbon 1 m wide on the ground (a point every 2 m on the walkable ground under it, read from 1.5 m over the point before it, and from over the steepest walkable rise when that finds nothing or falls through a slope, under any roof or deck that read reaches (`groundAhead`), 0.1 m up, rebuilt as tiles arrive) as a blue band with light edges and white chevrons every 2.5 m pointing the way: one mesh, one 64 px canvas texture. The chevrons run along it on the frames that are drawn anyway (a still view is not redrawn; none of it with reduced motion). The part already walked is cut off with the draw range. The banner (at the top of a wide screen, between the search and the controls; under the buttons on a narrow one) shows an arrow that points at the route 12 m ahead relative to the view and turns with every frame drawn (`easeAngle`), how far the next turn is and the turn (`turns` in `nav-math.js`: bends the same way within 6 m add up, a bend the other way is a turn of its own, under 30 degrees is no turn; "Slight", "Turn" or "Sharp" left or right) with the building or place that stands by it (`landmark`: "40 m · Turn right by Life Hall"), the step after it ("Then turn left"), the distance and minutes left, the destination, and a bar for how much of the way is done; the words update five times a second. With no turn left it says "Straight on to" the place, and with the route more than 125 degrees round from the view "Turn around" (not with follow me, where the compass holds the view). A tap on the banner opens the route card, its × ends the directions. A new route turns the walker to face the way. A marker with the name and the distance stands over the end of the way (the next stairs or lift, else the place), seen through walls, and waits at the side to turn to when that is out of view (`viewer/nav-marker.js`, `markerAt`). The minimap draws the way still ahead, with a dot at its end or at the map's edge toward it. A screen reader is told each step once. Progress is searched only up to 40 m past the last position on the route, so GPS noise near a later, parallel stretch does not skip ahead. Within 10 m of the entrance itself it says you have arrived. On a route to a room the card also tells going in ("Go in to CCOM") and each floor change ("Take the stairs to floor 2", "Take the lift to floor 2") as steps of their own, ahead of a turn at the same place; the arrow points no further than the next landing. Indoor points carry their floor's height: the ribbon lies on the floor read from 1.5 m over that height (not on the roof), has no piece across a floor change, and progress is searched only on the walker's floor, so floors that lie over each other do not mix. The plans model stair and lift cores as closed blocks, so within 2.5 m of a landing, on its floor, the walker is taken to the landing on the next floor (`player.teleport`) with a toast. Arrival at a room is within 3 m of its point on its floor; the card gives the floor and says the room's position is UNVERIFIED (read off a plan). At a room the plan draws with no door, the card says the walker is beside it, not in it. A route that ends at an entrance with no door cut says so, and a route to a room in a building with no indoor map says on the card and at arrival that it ends at the building. A walker more than 10 m off the route for 0.8 s gets a new route from where they are, without a message; with follow me, 20 m plus the GPS accuracy for 3 s, since GPS wanders. When there is no way from there, the old route stays and the next look is 5 s later. A short cut that meets a later part of the route (`rejoin`, within 4 m, not with follow me, not past a floor change) counts as progress. The arrival card goes by itself after 12 s.

**Walk mode on a phone** (narrow screens, `body.walking`, style.css): the view stays clear for the path ahead. Under the header the turn banner is slim and as wide as the screen; a tap on it opens the route card (notes, Clear route). Follow me and Go to a place are round icon buttons in one row under it, with the accuracy chip between them. At the bottom only the compass dial stays up; while the minimap is on, a tap on it shows or hides the minimap (otherwise, and everywhere else, it turns the view north). While follow me is on, the Jump button is gone: GPS drives the walker.

## Directions to a room

`viewer/indoor.json` holds a walking graph for each building with a published interior and at least one room. The site build writes it (`tools/places/build_indoor.py`, pure Python, about 13 s, right after `build_rooms.py`); it is not committed, and the tests build it the same way (`tests/built-rooms.mjs`). The builder reads the same plans as `build_rooms.py` (only those whose objects are in the tiles) and, per floor, lays a grid of 0.2 m cells over the plan. A cell is walkable inside the shell's inner line (`inside`, else the outline), on a slab of that floor (the lowest floor stands everywhere; a floor above stands only on its slabs, so an atrium void is not walkable) and at least 0.2 m from every obstacle that reaches between 0.3 m and 1.8 m over the floor: wall pieces (`rooms.run_pieces`, so door openings stay open and their lintels do not block), the leaves of doors that stand open, glazing, stair and lift cores of every floor, piers and fitted items. On the grid it finds the shortest walks (8 neighbours, no corner cutting) from each entrance and each landing to each room and landing, joins them into one graph and cuts each run into straight legs by line of sight. A landing is the walkable cell within 1 m of a core, in the floor's largest open area, nearest the point the plan names as the core's `landing` on that floor, else nearest its middle; each stair or lift core links its landings floor to floor. The floors of a plan that is `part_of` this building join the grid of the same level, so a walk leads on through the doors where the two plans meet. A room is the walkable cell nearest its label point (within 3 m) when an entrance or landing reaches that cell; a room the plan draws with no way in (its cells walled off) ends at the nearest reachable cell within 10 m (`door: false`, the card says so; CCOM has five). The graph does not know the walls of another model's interior inside a plan's `keep_out` areas (CCOM's atrium and newsroom come from the main model): there the route runs straight across.

- **Entrances.** Each door cut into the published model within reach of the plan's outline: the door index the export writes beside the tiles (`models/main/doors/<tile>.json`, the records `viewer/doors.json` merges, #119), one entrance per door id at the middle of its opening, on the floor nearest its sill (`cut: true`). Each rough entry's `entrances` with no cut door within 4 m (`cut: false`: the model's wall there is not open). A new door export makes its entrance open in the next site build, with no change to the plan. Each has an inside node (1 m in from the door's middle) and an outside point 1.5 m out, where the outdoor route ends; the outdoor route joins the path network within 40 m of it.
- **The file.** `buildings[]`: `{ id, building, short, osm, levels: [{ floor, y }], nodes: [x, z, floor, ...], edges: [[a, b, kind]], entrances: [{ name, node, x, z, cut }], rooms: [{ name, node, door }], unverified }`, kinds 0 walk, 1 stair, 2 lift (`kinds`), viewer metres. 9 kB gzipped today (CCOM 226 nodes). Fetched the first time a room is picked.
- **The route** (`roomRoute` in `indoor-math.js`). Indoors, Dijkstra over the graph: walking by length, a flight of stairs counts as 12 m, a lift ride as 30 m (with its wait); step-free leaves stairs out. From inside the building (`volumeAt`, the walker's feet), the route starts at the node of the room the walker stands in (`roomHere`) when the plan draws a door into it, else the nearest node on their floor within 15 m; it starts at that node, not with a line from the walker, since the graph knows no walls. From outside, the outdoor A* ends at the entrance whose walk to the room is shortest when added (each goal carries that walk as `extra` cost, `route-math.js`); only cut entrances count while the building has one. The route's points run on from the entrance's outside point through the indoor nodes, `[x, z, y]` with the floor's height, and `indoor.events` mark going in and each floor change. Today only CCOM's main entrance is cut.
- Everything indoors is UNVERIFIED: rooms, doors and stairs are read off plans, and door widths are not on them.

## Flight limit

The camera can fly well beyond the campus but not out to the far stand-ins (New York's towers hold only the faces that show from the campus and from the air over it, up to 600 m high and 1.9 km out). `viewer/flight-math.js` derives the limit from the manifest: the box of the campus tiles (`FRAME` in `viewer/schedule.js`: not the highway's tiles beyond it, which run to the edge of the near land; the overview and the minimap leave them out too) grown by `MARGIN` (1000 m) sideways, cut back to `SKIRT_INSET` (150 m) inside the far-field skirt (`landcover.half`, 2000 m from the origin, so its edge does not come into view at the side; today this cuts the north side to 250 m past the campus tiles and the east side to 730 m), and a ceiling `CEILING_SPAN` (1.25) campus spans over the campus floor, above the top view (1.05 spans). Today: x -1640..1850, z -1850..1640, ceiling about 2800 m over the floor. In fly mode the outward part of the velocity slows over the last `SOFT` (250 m) before the limit, so the camera eases to a stop and slides along the limit; motion back toward the campus is never slowed. Everything else (orbit zoom and pan, eased moves, share links that point outside) is clamped to the limit each frame. Walk mode needs ground, so it needs no tighter limit.

## Interiors

Most buildings are shells, and they read as solid until their interior is built: their windows are opaque panes with nothing drawn behind them (`glassInterior` in `look.js`, also for the instanced window units). By day a pane is calm dark glass that mirrors the sky, with a soft sky sheen that is stronger where the camera looks up at it (its mirror image there is the ground); after dark each room's light is on or off (`viewer/window-math.js`): panes with no more than a frame between them are one window, a window is one room, and a glass wall is many (`roomLightsOf`: up to 5.5 m wide and a storey high); a pane larger than that shines as one, and the doors that stand in it take its light; a tile's glass meshes are read together, so a door leaf that opens has the light of the glass beside it; a room's number says whether its light is on, how strong and how warm, and the glass is brighter toward the ceiling. About 60 % of the rooms are lit until half past nine, 14 % before dawn (`litShare`, by Montclair's clock); a tall, wide window that stands by itself is a hall's or a stair's and stays lit. UNVERIFIED, set by eye beside photographs. Small meshes are hidden by the screen-size cull (a mesh is drawn while its radius is more than distance × 0.02 / 0.008 / 0.003 for Low / Medium / High). A building with a real interior (the scripted College of Communication and Media, floors 1 and 2) is listed in `viewer/rooms.json`, and inside it the viewer works differently:

- **Volumes.** `volumes[]`: `{ id, building, short, ring: [[x, z], ...], y0, y1, ceiling, edge, levels: [{ floor, y }], blocks: [{ ring, y0, y1 }], unverified: [...] }` in viewer metres. The ring is the floor outline of the interior plan; `y0` is its lowest floor (the foot of an auditorium whose rows step down), `y1` the top of the shell that holds it, or half a metre over the highest ceiling where the plan names no shell of its own; `levels` are the floor heights; `blocks` are the closed stair and lift cores of the plan (from the lowest floor to their top), where nobody can stand (`standY`). `edge` is the shell's wall in the plan (the least distance from its inner line to the outline: 0.75 m for Nursing, 0.4 m for a rough interior by default).
- **Closed buildings.** `closed[]`: `{ id, building, ring: [[x, z], ...], door: [x, y, z] }` in viewer metres, from `blender/scripted/closed.json`: a building whose interior did not make sense at eye level, with no volume, rooms or indoor graph. A walk that would start inside its ring (an old share link, a pick through its glass) starts at its `door` instead (`closedDoor`, `app.setMode`).
- **Culling.** While the camera is inside a volume or within 40 m of it (`INTERIOR_REACH`), meshes whose centre lies in the volume grown by 1 m are not screen-size culled, so partitions and furniture stay drawn. Everything else is culled as before. The rule is checked in the same cull pass as the size rule (at most five times a second while the camera moves, and once when it stops), so the view still draws on demand.
- **Glass.** A glass mesh whose box reaches into a volume (grown by 1 m) gets a copy of its material. In another model's shell (not the `sw_` tiles), dark glazing (`isDarkGlass` in `cat.js`: glass that is not clear only because it is dark) is looked through there, darker than clear glazing (35 % opaque face on, against 16 %): a model's dark pane behind its windows stood in for rooms, and the real rooms now stand behind it. A rough volume (`rough`) is the exception: its shell lays its dark panes on its own wall, a few centimetres in front of precast, stucco or brick (the Student Center, Feliciano, Partridge and CCIS), so seen through they read as a flat pale band. There dark glazing is looked through only from inside the volume (grown by 1 m), where its wall is behind the lining; from outside it stays solid, as on a building with no interior. Per pixel, vertical glass inside the grown volume is real glass; clear glazing (`isClearGlass` in `cat.js`: not a screen, lens, frosted, dark or opal glass) is drawn see-through from both sides, with its slight tint and a sky reflection that grows at grazing angles (Schlick Fresnel), and such meshes cast no shadow, so sunlight comes in. The test is per pixel because the export joins meshes by material across buildings; the volumes reach the shader through a float texture (see "Volumes in the shaders" below).
- **Volumes in the shaders.** The glass and interior-light shaders read every volume from one float texture (`packVolumes` in `rooms-math.js`: rows of 256 texels holding each volume's ring range and heights, its grown box, its ceiling, then all ring points), so up to 256 volumes with any number of ring points reach the shaders. Per pixel, each volume is tested by its box first, and only a volume whose box holds the pixel runs the ring test.
- **Interior light.** Inside a volume a room gets only sky and hemisphere light, so ceilings took the dark ground colour and walls sat in shade. Each material of a mesh that reaches into a volume gets a copy whose shader adds an even warm-white indirect light (`INTERIOR_LIGHT` 0.6 in `look.js`, colour 1, 0.95, 0.86) to every pixel that `interiorLit` accepts: inside the outline and more than the volume's `edge` from it (`EDGE`, 0.2 m, when it has none), so the shell's outer face and its window reveals are not lit (a surface facing down takes it up to the outline: a ceiling reaches a wall thinner than the edge, and a dark strip stood along it), from 0.3 m under the lowest floor to the top of the shell (in its top half metre only surfaces facing down: the underside of a flat roof is lit, the parapets are not), and not a surface facing up above the interior `ceiling` (the roof). Ceilings take all of it, walls 0.8, floors 0.55 (`ambientFactor`), so floors keep their colour. The sun still comes in through see-through glass, with its shadows. While the camera is inside a shell, a back face inside it, or within `SHELL_GRACE` (0.5 m) of its outline (`shellInside` in rooms-math.js), is a single-sided wall or roof seen from inside (from outside, a back face is a model's facade drawn the wrong way round, and keeps the daylight; the parts of instanced window units, made to be seen through their glass, take the interior light from outside too) (the scripted buildings draw their walls as one face): it gets no direct sun, which would show the outside's sunlight and leaf shadows through the wall, and takes the interior light. The ambient occlusion pass draws its depth and normals from both sides for the same reason: with only front faces it looked through such a wall and laid the occlusion of the trees outside on it. See-through glass (a mesh whose materials are all transparent) stays out of that pass, so the occlusion behind a pane is of what stands behind it. The light is electric: the same by day and by night, so after dark a building with rooms reads as lit from inside through its windows. A rough interior (a volume `rooms.json` marks `rough`: a plan made from a footprint by `rough.py`, not drawn) is lit so that a doorway shows a room darker than the facade: every surface in its volume, its own and the shell's (a shell's back face within `SHELL_GRACE` of the outline too), takes no direct sun (the main model's single-sided walls cast no shadow it can trust), the outdoor sky light falls off from the walls inward to `IN_DAY` (0.25) of it over `IN_FALL` (2.5 m) (`interiorDepth`, `roughDaylight` in rooms-math.js), and half the electric light (`IN_LAMP`). The volume texture carries the flag (`packVolumes`, texel 2W + v). Drawn interiors such as CCOM's are lit as above. No light objects and no extra draw calls: only the shader of those materials changes. `rooms.json` volumes carry `ceiling`, the highest interior ceiling. Under a ceiling the sky's own light, diffuse and mirrored, keeps its strength and a fifth of its colour (`roomSky`): a floor faces up and would take the whole blue of the sky.
- **Instanced window units.** The carried-over window units of the north wing are instanced glass, which is solid like any other window. A unit set whose box centre lies in a volume grown by 1 m gets clear glass instead: 22 % opacity, both sides, no shadow.
- **Doors.** Entrance doors open in walk mode (`viewer/doors.js`, pure parts in `doors-math.js`; #119), on the campus and in Bloomfield, whose squares `away.js` hands over (`app.doors.add`, `forget`). The build marks each moving leaf as a node named `DOOR_<building>_<entrance>_<leaf>` with extras `door` in Blender world axes: `{ id, building, kind: 'swing' | 'slide', hinge, axis, open (degrees) | travel }`. Leaves with the same `id` move together. A door opens over 0.6 s for a walker within 3 m who faces it (within 70 degrees) and closes once the walker is 4.5 m away. Outside walk mode every door is shut. A door open past 60 % does not collide (`world.js` skips meshes with `userData.doorOpen` in `pushOut` and `raycast`); while it moves, `world.refit` keeps its leaves' collision boxes where the leaves are. Nothing runs until a loaded tile has a door leaf.
- **Collision.** Glass walls, glass doors and balustrades hold the walker (`world.js` `pushOut`), as everywhere; the way in is a door that opens (`doors.js`) and, inside, a doorway of the plan, whose leaf stands open. Only while no volumes are known is all glass open (`throughGlass`).
- **Walk mode.** Floors above ground work: the ground ray follows the slab you stand on and steps up stairs of up to 0.5 m a step. Walk mode started from fly mode stands you on the storey under the camera (`walkStartY`), not on the roof. A stair core the plan models as a closed block cannot be entered.
- **Room labels.** `rooms[]`: `{ name, x, z, y, floor, building, unverified }`, `y` the floor height. `labels.js` puts each number 2.1 m above its floor (no ground lookup) and shows it only within 20 m, only for the floor the camera is on (from the camera height against `levels`: the highest floor at least 0.5 m below it), and only in walk mode or while the camera is inside the volume. Of those, a label shows only when a ray from the camera to its label point reaches it without hitting solid collision first (`sightPass`: at most 12 rays a label pass, rooms never checked first, only when the camera moved, on collision already built), and the room the camera stands in always shows (`roomHere`: the nearest room point on its floor within 5 m, inside the volume). Glass is not solid, so rooms behind glass show. Room labels take part in the same declutter as place names, ahead of them; while the camera is inside a volume, place names are hidden (unless one was just chosen), since they would show through the walls and roof. Their tooltip says the number comes from the building's signs or plans and the position is read off a building plan (such as an evacuation plan for CCOM) and may be a little off.
- **Search.** A query with a digit also searches the rooms, as `CCOM 2007` (the building's `short` name, else its full name) with the alternative names `Room 2007` and `2007`. A room with a name, in place of its number (the vMix studio) or after it (2025 WMSC radio studio), is found by every query. Choosing one glides to eye height on its floor and starts walk mode there.
- **The file.** `python3 tools/places/build_rooms.py` writes `viewer/rooms.json` from every `blender/scripted/<area>/interior.json`, through the plan's own label rule (`blender/scripted/rooms.py` `labels`), without Blender. The building name is the place from `places.json` inside the outline; its short name comes from `SHORT` in the builder. A plan with `part_of` (the storey of Life Hall that belongs to the College) takes the name of that area's building, so one building can have more than one volume: its room labels follow the floors of all of them, and the film goes only into the first, the building's own. The site build (`tools/web-export/site.sh`) runs it into `_site/viewer/rooms.json`; the file is not committed. `tests/py/test_build_rooms.py` and `tests/rooms.test.mjs` build it and check that every room lies inside its volume.
- **Tiles.** A rough interior (an area with an `interior.json` and no `footprint.json`) is exported into a tile of its own, `sw_in_<area>_t_<x>_<y>.glb`, which the manifest marks `interior`, with `squares`: the 160 m squares its bounds reach (`manifest.py`, `ground_box` in `glb_refs.py`; meshes drawn as copies do not count). The first batch takes it with the tiles of each of those squares (`nearestTiles`, `viewer/schedule.js`), and on the lite profile it counts as near when one of them is; no level holds its rooms, and the shell hides it from afar. CCOM, whose area also rebuilds the shell, stays in the `sw_t_` tiles.

## Styles

One stylesheet. Colours and sizes come from the custom properties at the top of `style.css` (`--ink`, `--muted`, `--line`, `--card`, `--accent`, `--radius`, `--shadow`). Each module prefixes its classes: `hud-`, `lbl-`, `tour-`, `msr-`, `touch-`. Overlays live in `<div id="overlay">`, which ignores pointer events; give interactive children `pointer-events: auto`. Respect `prefers-reduced-motion`. Controls need visible focus and an accessible name.

## Testing

- `node --test` runs the unit tests in `tests/` for the pure modules. CI runs it in the `viewer` job.
- `node tools/viewer-test/smoke.mjs` serves the checkout, opens the viewer in headless Chromium, loads a few tiles, exercises each mode and tool, walks every passage under a building in `tools/viewer-test/passages.json` both ways, checks that a computer holds the tiles near the eye, lets go of the rest and has something in every square (on a site with detail levels), and fails on any console error. CI builds the site once (`viewer-smoke site`, 6 to 15 minutes: the longer time when tiles or tools changed and the cache does not hold them) and runs the test on it in five parallel `viewer-smoke part N` jobs of `.github/workflows/ci.yml` (`--part N`, 5 to 20 minutes); the required `viewer-smoke` job passes when all five do. Each step waits for its condition, not for a fixed time, because software WebGL can take seconds per frame.
- `node tools/viewer-test/shots.mjs <poses.json> <outdir> [--compare]` takes screenshots from a pose file (`tools/viewer-test/poses/standard.json` holds the standard views), and with `--compare` the same views of `origin/main` and side-by-side pictures. One Chrome per machine, a hard time limit, waits on tile loading instead of sleeps: [tools/viewer-test/README.md](../tools/viewer-test/README.md).
- `node tools/viewer-test/offline.mjs` checks the offline cache on the built site (`tools/web-export/site.sh` first): install criteria, an offline reload after one visit, the model budget, a manifest error and change, a shell update at the first start after a deploy (only changed files come down), the conditional refresh, the kill switch and `?sw=0`. It takes no screenshots and shares the `shots.mjs` lock (one Chrome per machine, 20 minute limit). About 4 minutes in software WebGL. Run it after a change to `sw.js`, `viewer/offline.js` or the site build's shell step.
- URL switches for testing: `?quality=low|medium|high`, `?lite=1|0` (force the phone profile on or off), `?tiles=N` (load only the N nearest tiles), `?all` (every tile of the campus, and none goes: `routecheck.mjs`, `poster.mjs` and the trailers' stage ask so), `?capture` (keep the drawing buffer for screenshots, and run no trains unless `trainclock` or `train` is given, so pictures compare), `?trainclock=2026-12-22T17:07` (start the trains' clock at that time in Montclair and let it run; seconds are optional), `?train=now` (the same at a busy minute of a weekday), `?interiors=0` (leave `rooms.json` out: no interior rule, no room labels).

## Words on the screen

A control shows its name, a readout its value. No sentence beside it says how it works, where it comes from or how exact it is: a control that needs one is the wrong control. A tooltip is the name and the key, a message (`app.toast`) says what happened. Sources, estimates and privacy stand once, short, in the info box (`#info`, its Notes). `tests/words.test.mjs` holds the lengths.

- **How to move** shows once on a device, at the first walk or flight (`HINT` in `viewer/ui.js`); all controls are in the Controls dialog.
- **Load full campus** stands in the panel with the megabytes to download (`detailWords`, `downloadOf`, `viewer/near-math.js`), on phones and computers; while they come it shows the share, and it goes when all is in.

## Review checklist

Before you open a viewer PR:

- [ ] `node --test` passes and new pure logic has a test
- [ ] The viewer opens locally with no console errors (the `viewer-smoke` CI job checks this and every mode and tool)
- [ ] Before/after screenshots of the same views for any visual change
- [ ] No new network host (`api.weather.gov` for the actual weather is an approved exception, and `campus-explorer-live-trains.jamditis.workers.dev`, the trains' relay, is another), no build step, nothing hand-edited in `models/` or `vendor/`
- [ ] No explainer text ("Words on the screen"): a new control or readout shows its name or value only. What is inferred is named in the info box's notes, and is UNVERIFIED in object names and this PR
- [ ] A change to culling or glass is shot from outside and inside a building with an interior (entrance glass at 30 m, eye height in its atrium), with draw calls and triangles with and without `?interiors=0`
- [ ] A change to look.js, trees.js or the weather is shot in clear weather too, where it must not differ (`poses/weather.json`)
- [ ] A change to the time, to how tiles load or to the export is looked at on the tower clocks: at a chosen time the hands of each dial are right, near and from afar, and there is one pair
- [ ] A change to the film, or to ground, buildings or trees that a film shot shows, is looked at in the film's strips (`poses/film.json`)
- [ ] Works with keyboard only, and at 360 px width
- [ ] This file, `README.md` and `docs/ROADMAP.md` match the code
