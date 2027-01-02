# The app object and the page

## The `app` object

`app.js` builds one object and passes it to every module factory (`createHud(app)` and so on). Modules talk to each other only through it.

```js
app = {
  THREE, renderer, scene, camera, canvas,
  controls,          // OrbitControls; enabled only in orbit mode
  look,              // see look.js
  pictures,          // viewer/pictures.js: decoded pictures go once the GPU has them, and come back after a lost context (campus.md "Shared images")
  world,             // see viewer/world.js
  input,             // see viewer/input.js
  player,            // see viewer/player.js. player.guide = { x, z, look } makes walk mode glide to (x, z) (follow me)
  walker, wear(id),  // the character of third person ('hawk', 'hawkette', 'screech'), kept on the device; wear(): bring it in. Event `walker`
  follow,            // viewer/follow.js: { start(), stop(), active }
  route,             // viewer/route.js: { go(place, { stepFree }), clear(), current, graph }
  landing,           // viewer/landing.js, where a walker is put down: { go(x, z): for a press on the map, aim(x, z, prev): for a phone's fix, spot(x, z, y): another
                     //   place to stand, or null (both promises: the search is done in pieces of 10 ms), stands(x, y, z), passes(x, y, z): a public way under a roof or a bridge,
                     //   here(at), bring(): the walking paths are in, or did not come }
  places,            // array from viewer/places.json, limited to places a tile covers (set before the `places` event)
  rooms, roomPlaces, // viewer/rooms.json parsed ({ volumes, rooms }), and its rooms as places (kind `room`); set before `places`
  interiors,         // the volumes with the light and the sound of an interior: of `rooms`, and of the small rooms that stand
  state,             // { mode: 'orbit'|'fly'|'walk', view: 'first'|'third', ready, complete }
  bounds,            // THREE.Box3 around the campus tiles
  home,              // { x, z }, with { y } where a roof lies over it: where loading began, or where a trip arrived
  sun, time,         // { azimuth, elevation } in degrees (true north), and { date, preset, live }
  live,              // the campus opens as it is in Montclair now; false with ?live=0. See "The campus as it is now"
  setTime(date), resetTime(), followTime(), putTime(time), // a moment, the default afternoon, the clock, an `app.time` from before. setTime(date, { step: true }): one of many small steps of a time lapse; `sun` carries it as detail.step
  openTime(), openWeather(opts), // the time and the weather the campus opens with
  setLens(deg, { near, ease }), // a lens and near plane of the film's own, at once; null gives the mode's back
  refreshView(),     // trees, detail levels, grass and shadows for the camera as it is now, not at the next look round (a cut)
  on(type, fn), off(type, fn), emit(type, detail),
  invalidate(),      // ask for a redraw; the loop draws only when something changed
  redraw(),          // ask for one plain frame (no forced cull, no new shadow map): something that moves by itself, a train. False on a slow GPU that needs a rest first: ask again
  setMode(mode, { at, put }), setView(view), // at: where a walk begins; put(): who asks puts the walker down there (follow me)
  flyTo(pose, opts), // pose = { position: Vector3, target: Vector3 }; resolves true, or false if interrupted.
                     //   opts.land: on arrival, once the tiles there are in, re-set the height (see "Moving to a place");
                     //   it resolves after that step
  placePose(place, from), // the pose a move to a place starts from: along the heading, or 'southwest' (the tour)
  hold,              // viewer/hold.js: run(fn) calls fn now, or once the first walk view is up on lite; opened by ui.js
  limit,             // the flight limit { x0, x1, z0, z1, y1 } (see "Flight limit"), null before the manifest
  land,              // m, the usual height of the ground of the place shown: where its fog lies, and the guess where nothing tells a height
  goToView(view), openView(view, { opens }), // the view of a link (permalink.js) at once: in the place that is shown; in its own place, gone to first; `opens`: the link that opens the page, whose trip to a town runs under the loading cover, with no film
  goToFound(place, { map, walk }), // to what the search found, in its own place, gone to first
  goToPlace(place),  // fly to a place from places.json; emits `place`. A room: glide to its floor, then walk there
  overview(), topView(),
  isIdle(),          // true when the camera has been still for a moment
  view,              // who drives the view (viewer/view-owner.js): .owner is null (the user), 'tour', 'film', 'follow' or 'ride';
                     //   .define(name, { stop, mode, userDriven }), .take(name), .release(name). See "View owner"
  focus(out),        // point of interest: orbit target, or the camera position in fly and walk
  heading(),         // camera bearing, degrees clockwise from true north
  toast(text, { hold, ends }), // short status message; hold: it stays until toast('', { ends: text })
  say(text),         // tell a screen reader only (a hidden status line): what the screen already shows elsewhere
  trunksNear(x, z, r), // circles { x, z, r, low, high } of the trunks there that stop a walker, those of the far trees too (trees.js, trunks-math.js)
  treesNear(x, z, r), // tree crowns (and trunks) within r metres (trees.js crownsNear): not in the collision; the film's checks
  instead,           // null, or a function that draws in the world's place while it is set: a card in the hand (viewer/card-held.js)
  treesIn,           // asked last before the cover lifts (viewer/ui.js): lays out the trees whose lists came, and tells whether the cards' pictures are in and their shaders are built, or their load has failed
  season, setSeason(on), // whether the trees follow the day shown (viewer/season-math.js), as the page opens; off: summer green. Event 'season' { on }
  sound,             // viewer/sound.js: { state, on, toggle(), readout(), context, output }
  weather,           // viewer/weather.js: { name, names, amount, by, state, ready, set(name, { seconds, by, after, amount, wind }), hold(t), step(dt), clock(now), wind(now), keep() }. See "Weather"
  weatherNow,        // viewer/weather-now.js: { follow(opts), on, asking, report }. See "The campus as it is now"
  clocks,            // viewer/clocks.js: { count, forget(root) }. See "Tower clocks"
  sinceInput(),      // seconds since the last input
  stillFor(),        // seconds since the last input or move of the camera: a stick that is held moves it without a new input
  rests({ saving }), // whether what moves by itself rests now: the one rule (pace.js atRest). `saving: false`: a low battery alone does not count
  finds,             // viewer/finds.js, set once it loads after `scene:ready`: { finds, here }
  trains,            // viewer/trains.js, set once it loads after `scene:ready` (null if its data failed): { now, plan, clock(), watch(), setClock(text), film(second, { held, clock }) }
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
| `cover` | `on` | The loading cover came over the view, or went from it (`app.covered`). |
| `scene:start` | `{ manifest, focus, base }` | The campus began loading. |
| `places` | none | `app.places` is ready. |
| `progress` | `{ loaded, total, tiles, count, first }` | Download progress in bytes and tiles. |
| `bytes` | none | A chunk of a detail level or of the light town came in (not counted in `progress`). |
| `town:bytes` | `{ share }` | Part of a trip to a town: how much of what it waits for has come, 0 to 1. |
| `town:missed` | | A square of a town that has never stood did not come. Said once, until one comes. |
| `town:complete` | | All squares of a town are in, or given up, and none is on its way. |
| `campus:start` | `{ base }` | The first file of the campus is asked for: after the choice on the start card, or with the way back from a visit that began in Bloomfield. |
| `scene:ready` | none | The first batch is in (the ground; for a shared view also the squares round it) and the view is interactive. |
| `tile` | `{ tile }` | One tile was added to the scene. Its objects stand still (`viewer/still.js`): three.js does not bring their matrices up again. A module that moves one writes its `matrix` and calls its `updateMatrixWorld(true)`, as `doors.js` (through `world.refit`) and `clocks.js` do. The same holds for the squares of Bloomfield (`viewer/away.js`), the street kit and the far trees. `tests/still.test.mjs` has the list of all that moves. |
| `level` | `{ square, level }` | A file of a square's detail levels was added, or its download failed. |
| `scene:complete` | none | The round of loading is over for the tiles near the visitor, or every one (`world.whole`). A tile that failed is not in. Sent again after `world.loadAll`. |
| `mode` | `{ mode, view }` | Navigation mode or walking view changed. |
| `jump` | `{}` | The walker leaves the ground by a jump, once for each. |
| `glide` | `{ on }` | The walker of third person opens the wings in the air (`true`), or the glide ends: by a press, a wall, the ground or a move (`false`). |
| `sun` | `{ azimuth, elevation, date, preset, live, step }` | The sun moved: once a minute while the campus follows the clock. `step`: one of many small steps of a time lapse (the film), so what costs a while can wait. |
| `weather` | `{ name, by }` | A weather was set (`app.weather.set`); the change itself takes some seconds. `by`: `live`, `link`, `film`, or null for the visitor. |
| `weather:now` | `{ on, asking, report }` | The campus began or ceased to follow the actual weather, or a report came. |
| `resize` | `{ width, height }` | The canvas size changed. |
| `place` | `{ place }` | The view is going to a place. |
| `before` | `{ place }` | The walker stands before the place that was picked. |
| `room` | `{ id, root, card }` | A small room (`viewer/smallrooms.js`) stands in the scene, or is about to go (`root` null). `card`: where its card lies, if it has one. |
| `card` | `{ id }` | A walker picked up a card (`viewer/cards.js`). |
| `patch` | `{ patch }` | The warm patch that the small map shows now (`viewer/card-patch.js`): `{ id, x, z, r }`, or null. |
| `sound` | `{ state }` | The ambient sound changed its state (`viewer/sound.js`). |
| `travel` | none | A trip between Montclair and Bloomfield is over, there or not (`app.travelling` is true while it runs). |
| `walker` | `{ id }` | The visitor chose another character for third person. |
| `player:unstuck` | `{ x, y, z }` | A walker who pushed 2 s without moving, or who was in a pocket of the model, was put back on an open spot (`viewer/unstick-math.js`), or a walker in the box of a parked car or another prop was put on the nearest free ground. |
| `player:walks` | `{}` | In walk mode, each frame in which the user's own keys, touch stick or gamepad move the walker. Follow me stops with it. |
| `stats` | `{ fps, triangles, scale }` | Once a second. |
| `toast` | `{ text, hold, ends }` | A short message for the user. |
| `say` | `{ text }` | Read out by a screen reader through a hidden status line (`#say`); nothing shows. Used where a card already shows the words (nav arrival). |
| `cinema` | `{ running }` | The film started or stopped. |
| `view` | `{ owner, previous, reason }` | The view changed hands (`app.view`): reason `take`, `release`, `move`, `mode` or `input`. |
| `route` | `{ route, place, stepFree }` or null | Walking directions were set or cleared (viewer/route.js). |

### Drawing on demand

How often and how sharp a moving view is drawn is `viewer/pace.js` (docs/STATE-MACHINES.md "Frame loop"): an even 60 pictures a second on 60 and 120 Hz screens; on a device that cannot hold them first a lower resolution, if that makes its frames shorter, then an even slower rate down to 30. A hitch now and then changes neither. A still view is always sharp. `window.__campus.pace` shows the measured `refresh`, the `interval` from picture to picture (ms) and the `step` of the resolution.

The loop does not draw when nothing changed. What moves by itself and is seen asks for its own pictures, for example a train (see "Trains"), weather (see "Weather"),
flags and water (see "Flags" and "Water"), the flashing lamps on the towers (`viewer/beacons.js`) and, in a storm, the tree sway (see "Tree sway"). If a module changes something visible that is not the camera (adds a mesh, moves a marker), it calls `app.invalidate()`. That also wakes the loop, which sleeps between two looks when a view has stood still for 15 s: a handler of `frame` is then called about 15 times a second, so whatever must start at once calls `app.invalidate()` or `app.redraw()` from its own event or timer. `app.invalidate(true)` is the lazy form for changes that can wait a moment, such as a tile that arrived: on a slow GPU the redraw is put off for a few frame times so that loading is not held up by drawing. DOM overlays do not need it.
While `app.covered` is set (the loading overlay is up, `viewer/ui.js`, or the film's still hides the next shot as it loads, `viewer/cinema.js`) nothing is drawn.

## View owner

One module at a time drives the view (`viewer/view-owner.js`, wired in `app.js` as `app.view`): the user (null),
the guided tour, the film or follow me. A module that moves the camera or the walker by itself, or holds the
view in one mode, registers with `app.view.define(name, { stop, mode, userDriven })`, takes the view when it starts
(`take`) and releases it when it ends (`release`). Taking the view stops the owner before it and cancels any eased
move and its landing. Input on the view (pointer, wheel, touch: `app.view.input`) stops any move and landing and
gives the view to the user. `app.flyTo` and `app.cancelFly` report who asked for each move: a move the owner did not
ask for (search, a label, the map, a share link, the overview) gives the view to the user. Follow me,
which the user works in (`userDriven`: dragging to look while following), keeps the view
through the user's input and moves; a move to a place still ends follow me, because it switches to orbit. `app.setMode` reports each switch: an owner that runs in another mode
(tour and film in orbit; follow me in walk) gives the view to the user. What an old owner does while it
stops (its own release, a mode switch back) does not take the view from the new one. No module stops another by
name; walking directions are not an owner. The flow and the table of who ends how are in
docs/STATE-MACHINES.md "View owner".

## Styles

Each area of the page has its own sheet in `styles/`. `style.css` names them in the order in which one overrules another, and the site build puts them all into it (`tools/web-export/join_styles.mjs`), so a visitor loads one file. An address in a sheet starts at `styles/` (`url(../viewer/...)`). Colours and sizes come from the custom properties at the top of `styles/base.css` (`--ink`, `--muted`, `--line`, `--card`, `--accent`, `--radius`, `--shadow`). Each module prefixes its classes: `hud-`, `lbl-`, `tour-`, `msr-`, `touch-`. Overlays live in `<div id="overlay">`, which ignores pointer events; give interactive children `pointer-events: auto`. Respect `prefers-reduced-motion`. Controls need visible focus and an accessible name.

## Words on the screen

A control shows its name, a readout its value. No sentence beside it says how it works, where it comes from or how exact it is: a control that needs one is the wrong control. The menu's controls, their words and their keys are the rows of `viewer/controls.js`. A tooltip is the name and the key, a message (`app.toast`) says what happened. Sources, estimates and privacy stand once, short, in the info box (`#info`, its Notes). `tests/words.test.mjs` holds the lengths.

- **How to move** shows once on a device, at the first walk or flight (`HINT` in `viewer/ui.js`); all controls are in the Controls dialog.
- **Load full campus** stands under About in the menu with the megabytes to download (`detailWords`, `downloadOf`, `viewer/near-math.js`), on phones and computers; while they come it shows the share, and it goes when all is in.
