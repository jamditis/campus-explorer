# State machines

How each flow in the viewer and the pipeline works now: its states, the events that move it, where the state lives and what happens on failure. Every line cites the code on `main`. A PR that changes one of these flows rewrites its section here in the same PR (AGENTS.md). This file describes the present only; git history holds the past.

Marks: **In flight (#n, owner)** names open work that is not on `main` yet. The mark goes when that work lands, and the section is rewritten to match.

Contents: [viewer](#viewer) (camera modes, view owner, frame loop, tile loading, interiors, labels and places, time and panels, ambient sound) · [pipeline](#pipeline) (scripted build, export, manifest, review and deploy, daily model release) · [implicit, duplicated and contradictory state](#implicit-duplicated-and-contradictory-state).

## Viewer

### Camera modes

Three navigation modes exclude each other: orbit, fly, walk. Walk has two views: first and third person.

- **State:** `app.state.mode` and `app.state.view` (`app.js:40`). `app.setMode` (`app.js:188-215`) keeps the copies in step: `controls.enabled`, the input module's own mode (`viewer/input.js:497`, `viewer/input.js:513`), `camera.near`, avatar visibility, and `document.body.dataset.mode` for the page (`viewer/ui.js:84`). The field of view eases to `FOV[mode]` (`app.js:35`) each frame.
- **Events in:** buttons and keys 1, 2, 3 (`viewer/ui.js:299`); V switches the walk view (`app.setView`, `app.js:216-219`); any eased move (`cam.flyTo` forces orbit, `viewer/camera.js:26`); a room search result (`goToRoom`, `app.js:174-182`, flies and then enters walk); the welcome's Walk around campus and opening from the home screen (`app.walkIn`, `app.js`: glides to the spawn, then enters walk); `app.load` forces orbit (`app.js:225`); a share link (below).
- **Event out:** `mode { mode, view }` (`app.js:203`).

```mermaid
stateDiagram-v2
  [*] --> orbit
  orbit --> fly: key 2 / button
  orbit --> walk: key 3 / button / room result / walk-in
  fly --> walk: key 3
  walk --> fly: key 2
  fly --> orbit: key 1 / any eased move / load
  walk --> orbit: key 1 / any eased move / load
  state walk {
    first --> third: V
    third --> first: V
  }
```

**Entering walk** (`app.js:241-275`, `faceOpen` `:226`): from a wide orbit view (camera more than 200 m from the orbit centre, `WIDE_M`) with no `at`, no view owner and a spawn, `setMode` hands over to `app.walkIn`, so the welcome's view and the overview start at the spawn, not at a far wall. Otherwise the spot is the `at` argument, else a pick at the screen centre (from orbit), else the orbit target or the camera. A spot inside a closed building (`closed` in `rooms.json`, from `blender/scripted/closed.json`) becomes that building's door (a walk to a given `at` first waits for `rooms.json`, `app.roomsReady`, before any state changes), and the walker faces the wall that holds the door once standing (`closedDoor`, `viewer/rooms-math.js`). `player.teleport` (`viewer/player.js:127-146`) waits until the tiles there are in, builds collision and stands on the surface at or below the storey under the camera (`walkStartY`, `viewer/rooms-math.js:118`). It resolves `true` (standing), `false` (nothing to stand on) or `null` (a newer teleport or a mode change cancelled it). On `false`, `respawn` tries seven spots around the spawn (`app.spawn`), then around `app.home`, then around the middle of the campus, and faces the spawn's landmark when it lands there (`viewer/player.js`, `respawn`). After a drop with no `at` that stands (`true`), a wall within 4 m ahead at eye height (`NOSE_M`) turns the walker, level, toward the clearest of 16 directions (`faceOpen`, rays to 40 m on built collision). `app.walkIn` enters walk at the spawn (see Tile loading, Welcome and Spawn). Falling more than 60 m under the campus also respawns (`viewer/player.js:97`).

**Moving the walker from the minimap** (`viewer/hud.js:352`): the height comes from `standY` (`viewer/rooms-math.js:167`), the rule for every walker sent to a spot with no height of its own (minimap, follow me). A spot inside a building with an interior (`viewer/rooms.json`) gets the walker's own height when it already stands in that building, so it stays on its floor, else that building's ground floor. A spot inside a closed block at that height (a stair or lift core, `blocks` in `rooms.json`, built by `tools/places/build_rooms.py` from the interior plan) gets the top surface, so the walker stands on the block. Outside every interior (`standY` null) the walker goes to the top surface in the open; a spot under a roof (`roofed`: a walkable surface there more than `ROOFED_M`, 2.5 m, over the lowest, from `world.groundsAt`) goes instead to the nearest open ground outside the building (`openGroundNear` via `outsideRoof`: 16 bearings, rings every 2 m out to 40 m, the bearing whose edge of open ground, with no roof over it, is nearest, 3 m further out when that is open too, so the walker sees the building, not only its wall), facing the spot tapped, never on the roof (#584). A parking deck's top level is no roof (`isDeck` on `world.topAt`: the object or material named as a deck, ramp, parking or garage): the walker stands on it, as before. No open ground within 40 m leaves the old rule: the top surface. The lowest surface is not a safe default: under Sprague Library it is a void 2.9 m below the ground floor, and in a building with no interior it is inside a closed shell.

**Leaving for orbit** (`app.js:192-196`): the orbit target goes where the view points (a ray on built collision, else 60 m ahead), so the view does not jump.

**Eased moves and landing** (`viewer/camera.js`): one move at a time, from `flyTo` (`viewer/camera.js:29`) to arrival, and with `land: true` (moves to a place) on through the landing step: wait until the tiles under the target and the camera are in (`world.isLoaded`), build collision there, then apply `landPose` (`landing`, `viewer/camera.js:48`). `seq` names the current move through both steps (`viewer/camera.js:11`). `stop` bumps it and ends the eased step, so any of these ends the move at whatever step it is in: pointer, wheel and touch on the canvas (through the view owner, `app.view.input`, `app.js:98`), a newer `flyTo`, a change of view owner, `cam.cancel` (`app.cancelFly`, and `app.setMode` on every mode change, `app.js:187`). `app.flyTo` reports the move to the view owner and emits `fly { by }` first (`app.js:85-89`). The move resolves `true` when it has arrived (and landed) and `false` when it was stopped, so a caller that awaits it (the tour) goes on only after the landing.

**Share links** (`viewer/permalink.js`, `viewer/ui.js:176-203`): the hash holds mode, camera, target, time and labels. It is applied on `scene:ready` (`viewer/ui.js:55`), except its pose and mode when the user already left orbit or a tool owns the view (a phone user who tapped Walk and Use my location while the campus loaded keeps that; its time and labels still apply, and the overview jump is skipped the same way), and on `hashchange` (`viewer/ui.js:203`); a fly or walk link sets the pose and then calls `setMode`. The hash is written 700 ms after the last camera, sun, mode or labels change (`viewer/ui.js:178`). The walk view (first or third) is not in the link.

**Button names** (`viewer/tips.js`, started by `app.js` after `createUI`): an icon button (a picture, or one or two symbols for text such as the map's ×, and about as wide as it is tall, `iconOnly` `:18`) gets its name as a `title` the first time a mouse is over it. On touch, `pointerdown` on one starts a 450 ms hold (`HOLD_MS`, `:39`); a move of 10 px, the finger lifting or a cancel ends it with no bubble. A hold that lasts shows the name in a bubble under the button, or over it where the screen ends first, and the holding finger's next click on that button is swallowed, so the tap that ends the hold does not press it (`:52`); another finger's click goes through and leaves the swallow waiting. Only the finger that started the hold moves it: another finger's down, move, up or cancel leaves it alone, while a mouse or pen `pointerdown` ends it, so its own click goes through. After the hold, the next `pointerdown`, the holding finger's cancel or a key press clears the swallow, so a hold that sent no click never eats a later tap.

**Follow me** (`viewer/follow.js`): in walk mode the phone's GPS and compass drive the walker.

- **State:** `course` (the course check, new on each start) and `correction` (degrees taken off the compass), `active`, `starting` (the iOS motion prompt is open), `placing` (the first teleport is waiting for tiles), `placed`, `shown` (the view shows where the user is), `gen` (a token that every start and stop bumps), the compass's `offset` (iOS, reset on start), the last fix's `altitude` (NAVD88, `navd88`) and `altAccuracy`, and `player.guide` (`{ x, z, look, y }`, `viewer/player.js`; `y` is the level chosen by altitude, or null).
- **Events in:** the button (start or stop); geolocation fixes (`watchPosition`); orientation events; `mode` (leaving walk stops it); `fly` (a move to a place clears `shown` when not active).
- **Effects:** while `player.guide` is set, `player.step` glides toward it with no collision instead of reading the sticks, its height from the walkable ground ahead (`groundAhead` in `viewer/ground-math.js`: never a tree's branches or a roof over it); the compass (`orientHeading`: the view of the back and the screen's top edge, the iOS offset learned on the portrait view) plus declination, less the course check's `correction`, sets `player.yaw` and `player.pitch` each frame. The course check (`createCourseCheck` in `viewer/follow-math.js`, #271) reads each fix's GPS course, speed and accuracy with the compass's heading: a steady leg (walking at 0.9 m/s or more, accuracy 20 m or better, course and compass-to-course gap each within 15 degrees for 8 s and 6 fixes) is judged as it grows. Two legs within 5 minutes whose courses differ by 45 degrees or more and whose gaps agree within 10 degrees set the target to their mean gap, or back to 0 when that mean is within 8 degrees of zero; a change drops every leg so far, the open one too, so only two new legs after a turn change it again; any other leg changes nothing, so a look aside on one leg never sets or clears it. Known limit (UNVERIFIED until real readings): a phone held at the same angle to the path on both legs sets a false correction of that angle. `correction` eases toward the target over 15 s and the readout shows it as a guess ("compass −25° (guessed from GPS)"). While `app.follow.private` (`active` or `shown`), `viewer/ui.js` writes no view into the address bar. With `?sensors=1` (`viewer/sensorlog.js`), each start clears and each orientation event (at most ten a second) and fix adds a row of raw values (alpha, beta, gamma, `webkitCompassHeading` and its accuracy, the heading the view eases toward; the fix in model metres with the GPS course and speed); a "Sensor log on" button, shown whenever the flag is on, saves them through the share sheet or as a download, as a JSON file; the page itself sends nothing.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> starting: tap (iOS asks for motion access)
  starting --> off: tap, or walk mode left (gen changed)
  starting --> waiting: prompt answered, still in walk
  off --> waiting: tap (no prompt)
  waiting --> placing: first fix on campus, accuracy 80 m or better
  waiting --> waiting: fix off campus or weak (says how far / waits)
  placing --> following: under a roof with no interior (outsideRoof), the open ground nearest outside, unless a good altitude picks the top surface (a deck); then the level nearest a good altitude (pickLevel), else standY inside an interior, else the lowest walkable surface there
  following --> following: fix (guide.x, guide.z; guide.y the level at the walker's own point nearest the floor under a good altitude, else null: the walker's own level)
  placing --> off: tap or walk mode left (cancelMove of its own teleport)
  following --> off: tap or walk mode left
  waiting --> off: tap, walk mode left, or location refused
```

A late answer never starts anything: each await is followed by a `gen` check.

**Walking directions** (`viewer/route.js`, `viewer/route-math.js`, `viewer/indoor-math.js`): in walk mode "Go to a place" picks a place or a room and routes from the walker (`player.guide` when follow me is on, else `player.position`) along `viewer/paths.json` to the place's entrances (where `tools/places/known_doors.json` lists a door the model has, such as Cole Hall's north gable doors, `build_paths.py` adds the path point nearest it, within 15 m, as a mapped entrance beside the usual ones; routes end at the door, and a step-free route that cannot reach it ends at the others), never up an edge the way `viewer/paths-blocked.json` shuts it (the walker cannot follow it on the model, or it crosses planting, shut by hand as `planting`; a missing list blocks nothing; a place with no other way keeps the route over it); to a room, on through `viewer/indoor.json` to the room.

- **State:** `graph` (the parsed path map, fetched on first use), `loading` (its promise, dropped on failure so the next try fetches again), `indoor` and `indoorLoading` (the indoor graphs, fetched the first time a room is picked, the same way), `current` (`{ route, place, stepFree }` or null), `ask` (a token bumped by each request and by `clear`).
- **Events in:** a picked place or room (`go`); Clear; `mode` (leaving walk clears). A request that was cleared while a map loaded stops at its `ask` check.
- **A room:** a walker inside the room's building (`volumeAt` in `rooms.json`, at the walker's feet) starts at the node of the room they stand in (`roomHere`) when the plan draws a door into it (a doorless room's node lies outside its walls), else the nearest indoor node on their floor; anyone else gets the outdoor route to the entrance whose indoor walk to the room, added to the walk there, is shortest, counting only entrances cut into the model while the building has one. With no cut entrance the route ends at the entrance and the card tells the walk inside (`indoor.cut` false). A building with no indoor graph gets the route to the building (`buildingOnly`): a toast, a card note and an arrival message say it ends at the building.
- **Event out:** `route { route, place, stepFree }` or `route null`.

```mermaid
stateDiagram-v2
  [*] --> none
  none --> loading: place picked, map not loaded
  none --> routed: place picked, route found
  loading --> routed: map in, route found
  loading --> none: cleared or walk mode left (ask changed), or map failed
  none --> noroute: no route (card says why)
  routed --> routed: another place picked
  routed --> none: Clear or walk mode left
  noroute --> none: Clear or walk mode left
```

**Navigation display** (`viewer/nav.js`, `viewer/nav-math.js`): follows the `route` event.

- **State:** `nav` (`{ line, turns, place, stepFree, s, seg, along, indoor, events, wall }` or null; `wall` is where along the line a wall across an outdoor route's last stretch stops the walker, null for none, undefined until looked for; `events` are the route's go-in and floor changes, each with `s` and `done`), `arrived`, `offSince` (when the walker first went off the route), and on a phone in walk mode whether the route card is open (`route-open-card` on the `.follow` box: a tap on the banner or its details button toggles it, each `route` event closes it).
- **Each frame in walk mode:** progress along the route (`progress`, searched only up to 40 m past `s`, and on a room route only on the walker's floor), the walked part of the ribbon hidden (draw range), the card text and arrow updated five times a second. Within 2.5 m of the next stair or lift landing, on its floor, the walker rides it: `player.teleport` to the landing on the next floor. When that move succeeds, the ride is done and `s` moves past the hop; a cancelled or failed move leaves the ride to do.

```mermaid
stateDiagram-v2
  [*] --> idle
  idle --> guiding: route event with a route
  guiding --> guiding: next turn passed, went in / new route
  guiding --> riding: within 2.5 m of a stair or lift landing on its floor
  riding --> guiding: teleport to the next floor's landing done (ride done) or cancelled (ride still to do)
  guiding --> rerouting: more than 25 m (plus GPS accuracy) off the route for 3 s, not while a teleport places the walker
  rerouting --> guiding: route.go from here
  rerouting --> idle: no route from here
  guiding --> arrived: within 10 m of the entrance (outdoors, `arrival` in `nav-math.js`, once: a mapped entrance is faced, "Entrance nearby"; a guessed one, or none, turns the walker to the building, "Entrance nearby (approximate)" or "No entrance is mapped here"; with Follow me on, no turn; the note gives no direction or distance, so it stays true as the visitor moves), or 3 m of the room on its floor with no ride left
  guiding --> arrived: within 10 m of the last open point before a wall across the route, more than 10 m short of the entrance (looked for once within 40 m of the end, with every tile on the way in)
  arrived --> guiding: new route
  guiding --> idle: route null (Clear, walk mode left)
  arrived --> idle: route null
```
**Unstick** (`viewer/unstick-math.js`, fed by `walk` in `viewer/player.js`): a walker wedged in the model is put back where it last walked freely, never moved through a wall. A step refused at a closed building's outline counts as blocked, like a wall. While grounded it keeps a spot every 1 m it moves (the newest 12). A teleport clears them.
```mermaid
stateDiagram-v2
  [*] --> free
  free --> pushing: grounded, the move stick or keys held
  pushing --> free: moved more than 0.25 m from where the push began (the push starts again from there), or let go, or in the air
  pushing --> back: 2 s pushing within 0.25 m
  back --> free: set on the newest kept spot 1.5 m or more away and within 1 m of its height (never another storey), and emits player:unstuck; none kept that far: stays
```
**In flight (#119 and PR #140, a4k-ceopt; door leaves from the export, a4k-cebldg):** entrance doors that open for the walker in walk mode.

### View owner: tour, measure, film, follow me

One module at a time drives the view: `app.view.owner` (`viewer/view-owner.js`, `app.js:95`) is null (the user), `'tour'`, `'measure'`, `'film'` or `'follow'`. Each registers once with `app.view.define(name, { stop, mode, userDriven })`: how it ends when another takes the view, and the navigation mode it runs in (`'orbit'` for tour, measure and film; `'walk'` for follow me). No module stops another by name: the exclusion is this one state.

- **take(name, reason)** (`viewer/view-owner.js:25`): sets the owner, stops any eased move and its landing (`cam.cancel`), then calls the old owner's `stop(reason, next)`. While that stop runs, the moves and mode switches it makes are its own and do not take the view from the new owner (`handing`). Emits `view { owner, previous, reason }`.
- **release(name)** (`:42`): the owner ends by itself; the view goes back to the user. A no-op for a module that does not own the view.
- **moved(by)** (`:50`): every `app.flyTo` and `app.cancelFly` reports who asked (`app.js:86`, `:100`). A move the owner did not ask for (search, a label, the map, a share link, the overview) gives the view to the user, except from measure and follow me (`userDriven`); a move to a place still ends follow me, because it switches to orbit.
- **input()** (`:56`): pointer, wheel and touch on the canvas (`app.js:98`). Any move and landing stop; the user takes the view, except from measure and follow me (`userDriven`: the user clicks measure's points, and drags to look while following). The film, ended by input, gives back the user's pose, mode and time.
- **mode(next)** (`:62`): `app.setMode` reports first (`app.js:186`). A switch to a mode the owner does not run in gives the view to the user.

```mermaid
stateDiagram-v2
  [*] --> user
  user --> tour: G / button (take)
  user --> measure: R / button (take)
  user --> film: N / button / idle 30 s (take)
  user --> follow: Use my location in walk mode (take)
  tour --> film: take (the tour stops)
  film --> tour: take (the film stops, keeps the view)
  tour --> follow: take
  measure --> tour: take
  follow --> film: take
  tour --> user: release (input, Esc, last stop) / a move by another / a mode switch
  measure --> user: release (Done, Esc) / a mode switch
  film --> user: release (input, stop, limit) / a move by another / a mode switch
  follow --> user: release (tap) / a move by another / leaving walk mode
```

Every owner can take the view from every other; the diagram shows a few of the pairs.

| Owner | Takes the view | Ends by itself (release) | Ended by `take` |
|---|---|---|---|
| Tour (`viewer/tour.js`) | `start` (`:105`), then orbit | Esc or a movement key (`:152`); input on the view (`app.view.input`); an interrupted flight; after the last stop, at the overview (`finish`, `:124`) | stops where it is (`:166`) |
| Measure (`viewer/measure.js`) | `setActive(true)` (`:248`), then orbit | Done (`:106`); Esc with no points (`:223`) | clears the path (`:245`); the user's input and moves leave it running |
| Film (`viewer/cinema.js`) | `start`, before it waits for a walker to land (`:393`) | any pointer press, wheel, touch or key but N (`:460`, `:468`); a pointer move past 12 px after 2 s (`:461-466`); a gamepad; N or the button; a hidden tab (`:470`); the 20 minute limit (`:370`). It gives back the pose, mode and time | input: gives back the pose, mode and time; another owner, a move or a mode switch: the light only, the view stays with the new owner (`keepView`, `:478`) |
| Follow me (`viewer/follow.js`) | `start` (`:114`), in walk mode | the button (`stop`, `:133`) | stops following; the user dragging to look leaves it running (`:159`) |

The buttons and keys only start or stop their own tool (`viewer/ui.js:238`). The route and its guidance draw the walking directions and do not move the camera; they belong to walk mode (`viewer/route.js` clears on leaving it). The film's idle start waits while anyone owns the view (`idleBlock`, facts from `viewer/ui.js:271`).

Tour per stop: emit `place`, ask for its tiles, fly with `land` (`by: 'tour'`, so the owner's own moves keep the view), hold (circle 7 s, or 5 s still with reduced motion), next (`viewer/tour.js:88-99`). `app.flyTo` with `land` resolves after the landing step, so the hold starts with the camera already landed. With no stops loaded it shows a toast and stays off (`:109`).

**Film.** `phase` names the state: `off`, `starting` (a walker still landing has no place to come back to yet), `joining` (a frozen frame on screen while the next shot loads and is checked) and `playing` (`onFrame` puts the camera on the shot's pose every frame, `:374-386`). The idle start runs beside it: a one-second check (`:480-484`) starts the film when `phase` is `off`, the start is armed, `idleSeconds` have passed since the last input and `idleBlock` (`viewer/cinema-math.js`) finds nothing going on. Input re-arms it and restarts the wait. Camera moves no event reports (a gamepad, the tour) restart the wait but do not arm it, so the restore after the play limit, which moves the camera, cannot start it again.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> starting: N, button, or idle 30 s with idleBlock null (takes the view)
  starting --> off: input, another owner, a move, a mode switch, not ready
  starting --> joining: walker landed; saved pose, mode, time; orbit; frozen frame
  joining --> joining: shot fails tiles or checks (skipped, next shot)
  joining --> playing: shot passes; place name; frozen frame fades out
  playing --> joining: shot ends (next shot; after the closing, the next play)
  joining --> off: input, hidden tab, another owner, a move, a mode switch
  playing --> off: input, hidden tab, another owner, a move, a mode switch, 20 minute limit
```

Per shot (`show`, `viewer/cinema.js:283-320`): freeze the frame, put the camera at the shot's start, ask for its tiles until they are in or 8 s pass (the wide shots also wait for the whole campus; a generated shot whose tiles are not in is skipped), build the collision the checks use (`world.warm`, one mesh per task), look up the heights, run the checks (`settle`, `clear`), try the alternates (an interior: the 40 roomiest, `roomy`, then the other storeys); on a pass, start the shot clock and fade the frozen frame out. Each play starts by compiling the night light sets in parallel (`prewarm`, `:337-351`). On stop (`:428-454`) it releases the view, puts back orbit's polar limit, the time (`restoreOf`: the default light or the user's date) and, when it ended by itself, the pose and mode it started from: fly looks from the old camera, walk stands where the walker stood. A mode key during the film stops it first (any key does), then switches from the restored view.

### Frame loop

`requestAnimationFrame(loop)` runs on every tick (`app.js:280-305`). Each tick emits `frame`, steps the orbit controls or the player, clamps the view to the flight limit and eases the field of view. It draws only when one of these holds (`app.js:296`):

- **changed:** the camera matrix or projection differs from the last frame (`cameraChanged`, `app.js:269-277`). Emits `camera`.
- **settle:** the first still frame after motion: one full-resolution frame with fresh culling (`app.js:294`).
- **dirty:** a countdown set to at least 2 by `app.invalidate()` (`app.js:54-57`, `app.js:64`); each draw takes one off.

```mermaid
stateDiagram-v2
  idle --> moving: camera changed
  moving --> moving: camera changed (draw)
  moving --> settle: first still frame
  settle --> idle: one sharp draw
  idle --> dirty: invalidate()
  dirty --> idle: two draws
  idle --> lazy: invalidate(true) on a slow GPU
  lazy --> dirty: lazyAt reached, or any draw
```

- **Lazy redraw:** `invalidate(true)` (a tile or a far version arrived, or a far version failed, `viewer/world.js`) puts the redraw off to `lazyAt` when the smoothed frame time is over the slow threshold (`app.js:54-56`, `app.js:285`). Any draw clears it.
- **Idle:** `app.isIdle()` is true 400 ms after the last camera change (`app.js:60`). Collision warm-up and the minimap's pictures from above wait for it (`viewer/hud.js`, `tryMap`): one of the whole campus, and one of 400 m round the focus whenever the map shows 280 m or less, drawn again when tiles arrive or the focus moves 50 m from its middle (`nearDue`). The minimap itself is redrawn from that picture and the paths (`viewer/paths.json`) at most every 50 ms while the view moves: centred on the focus, north up, 220 m across on foot, 600 m in flight and a little more than the camera's distance in orbit (`mapSpan`, `viewer/hud-math.js`), with an arrow for the heading.
- **Who calls `invalidate`:** texture arrival and interior setup (`look.js`), sun and time (`app.js:120`), resize (`app.js:128`), mode and view (`app.js:203`, `app.js:218`), scenery refresh at most every 250 ms while the camera moves (`viewer/scenery.js:8`, `:161-170`), far-version swaps and evictions (`viewer/world.js`), teleport (`viewer/player.js:141`), measure edits.
- **Shadow map:** redrawn only on a draw after `shadowDirty` was set (`look.js` `update`): by the sun, the quality level, a restored WebGL context, culling that hid or showed something large, `invalidateShadows()` (scenery refresh, doors), or the shadow box moving. The box follows the focus only past a slack of 1/16 of its half-width (`viewer/shadow-math.js` `shadowMoves`) or when the map is redrawn anyway; the shadow camera is that much wider, so the area round the focus keeps its shadows. Walking or flying redraws it only when the focus leaves the slack; a visible walking avatar asks for a redraw when it moves (`viewer/player.js`).
- **Nothing draws forever on its own.** Water has no clock; the tour circles only while it holds at a stop; the film moves the camera only while a shot plays, and stops after 20 minutes and waits for input before it starts by itself again. While the camera moves, `govern` scales the drawing resolution down on a slow GPU and back up (`look.js:740-744`).

**In flight (lgn-cevista):** tree sway, an idle animation that will draw while the view is still. When it lands this section names the state that keeps the loop drawing and how it stops (hidden tab, reduced motion, quality).

### Tile loading

```mermaid
stateDiagram-v2
  [*] --> queued: manifest read
  queued --> loading: pump picks it
  loading --> ready: parsed, compiled (compileReady: ready, gone or 30 s), added
  loading --> error: fetch, stall or parse failed
  error --> queued: retry timer (wait doubles from 5 s to 5 min)
  loading --> queued: aborted (new load)
  ready --> queued: evicted (lite budget)
  ready --> [*]: light version dropped (its full version is in)
```

- **Run:** `world.load` (`viewer/world.js:351-392`). Each run takes a new `token` and `AbortController`; every async step checks the token and frees late results (`viewer/world.js:133`). The manifest is fetched with `no-cache` (`:355`); the lite profile loads the light version of each tile that has one (`tiles[].lite`: the skirt, `lite/skirt.glb`, and the campus ground, `lite/context.glb`) in its place (`:358`, `lightOf` `:394`).
- **Per tile:** `tile.state` is `'queued'`, `'loading'` (`:117`), `'ready'` (`:134`) or `'error'` (`:145`), and `'dropped'` for a light tile still loading when its full version came in (`:425`). An evicted tile goes back to `'queued'` (`:310`) and emits `tile:gone` (`:312`).
- **Scene states:** `scene:start` (`:369`) → first batch, the skirt (full or light) plus the 4 tiles nearest the walk's start (`begin`; the view's target when a shared link names one) in parallel (`viewer/world.js:16`, `:371-373`) → `scene:ready` (`:377`) → the far versions of the squares in view → stream the rest → `scene:complete` (`:389`) → far versions (`loadLods`, `:391`); Load everything sends it once more (`:416`). `scene:complete` means the stream ran out of tiles to take: a failed tile waiting for its retry is not in yet. If no first-batch tile loads, `load` throws and `app.load` emits `scene:error` (`:375`, `app.js:242`). `app.state.ready` and `app.state.complete` follow these events (`app.js:256-261`).
- **Renderer startup:** If WebGL renderer creation fails, the loading overlay stops and the error card gives a WebGL-specific message. Try again reloads the current URL. The viewer keeps the original exception in the console and does not start the scene without a renderer (`viewer/startup-error.js`). This is separate from losing a WebGL context after startup.
- **Loading overlay** (`#load`, `viewer/ui.js`): full screen from the first paint, with the OpenStreetMap, Microsoft and ODbL credits and a progress bar: the first batch's bytes (`progress.first`) fill the first quarter, the bytes of the tiles in view the rest. When no bytes arrive for 15 s (from page start, or since the last bytes) the text says so and that loading continues; the bar stays. After `scene:ready` the same 15 s of silence uncovers the view instead: the campus shows with what is in, and the rest keeps loading. Everything the overlay hides is `inert` while it is up. Nothing is drawn under it (`app.covered`, set on `scene:start`): the programs and buffers of the first view go to the GPU in one draw. On `scene:ready` (the first batch: the squares round the start and the ground) the view is applied, and the next `frame` uncovers it and asks for the draw on which the overlay lifts. Nothing else holds it. A square not in yet shows land, never the sky: a land-coloured floor (`world.js` `addFloor`, one plane, not a collider) lies 2 m under the lowest ground of the campus squares, goes lower when a square with lower ground lands, and is removed once every far version is in. The far versions of the squares in view load next (`loadLods` with `viewOnly`), before any other full square; then the full squares, the far versions out of view and the town. The bar's last three quarters still follow `world.viewState()` (every centred tile, interiors left out, with a square in the camera frustum, `tilesInView` in `viewer/schedule.js`, ready, with its far version in, or settled after `SETTLE_FAILS` failures; a square's shrub leaves count once the rest of their square is in), which the smoke test also reads. `far` moves the bar after success or failure, but only a successful tile attachment resets the no-data clock. The floor and the glow move by `transform` and `opacity` only, so the compositor runs them with no repaint while tiles load. Class `lift` fades it (0.45 s, 0.15 s with reduced motion) and a timer of the fade's length sets `hidden`. On `scene:error` it stays up with class `failed` (no motion, no bar) under the error card, whose Try again runs `app.load`; `scene:start` shows it again from the start.
- **Opening poster** (`html.poster`, `index.html`, `style.css`, `viewer/ui.js`): a first visit (no share link, not opened from the home screen, no `campus-welcome`) gets the class from an inline script in the head, before the first paint. The loading overlay then shows a still of the settled opening view (`poster-wide.webp`, or `poster-tall.webp` in portrait, at the site's root; rendered by `tools/viewer-test/poster.mjs` and placed by the site build, not committed; today's gradient shows if it is missing. `site.sh` fetches both from their own Release (`tools/web-export/poster.json`: the tag and each file's sha256; `poster_fetch.py`), and a failed fetch or a wrong hash leaves the poster out with a warning and the page unmarked. To renew it: render with `poster.mjs` from a built site of current main (it refuses a site whose `models/main/sources.json`, the committed tiles' hashes written by `site.sh`, differs from the tree's tiles), upload the two files and their SHA256SUMS as a new Release `poster-YYYYMMDD` not marked latest, and put the new tag and hashes in `poster.json`. The page asks for the poster only when the build marked it `data-poster`), with a small progress line at the top, and the welcome card over it from the first paint. At `scene:ready` the view jumps to `app.arrivalPose()`, the poster's pose. From `scene:ready` the visitor can walk, so the progress line hides (class `walkable`). The overlay then waits for the settled first view (`world.viewState().ready`, or data saver paused; the town round the campus, the tiles with no square, does not hold it: far and small, it pops in a few seconds after) and cross-fades into it over 1 s: the still and the live view are the same picture. Walk around campus tapped before `scene:ready` (before the scripts are in, an inline handler remembers it as `window.campusWalkAsked`) reads Getting ready… (`aria-busy`) and starts by itself at `scene:ready`. Tapped under the poster, the walker goes straight to eye level at the plaza (`app.walkIn({ glide: false })`), and the overlay lifts on the first frame of the walker. Look from above hides the card; the poster stays until the cross-fade. If `scene:ready` finds the guess wrong (a share link it could not read, a mode already chosen, the home screen, the welcome already seen), the class goes and the card hides.
- **Welcome** (`#welcome`, `viewer/ui.js`): on `scene:ready` with no share link, not opened from the home screen, and no `campus-welcome` in local storage, the view starts wider and higher than the arrival view (`app.arrivalPose`: Kasser Theater and Susan A. Cole Hall from the south-west; `settleFrom`); when the overlay lifts, the card shows alone (header, panel, map and labels hidden; the credit stays) and the camera eases into the arrival view over 9 s (at once with reduced motion). The card ends on Walk around campus (`app.walkIn`), Look from above (the settle goes on), Escape, a touch on the view (which also stops the settle), focus in the search box, a mode change or a tool or the tour taking the view (`view` with an owner, such as Measure); ending it stores `campus-welcome`, so it shows once. While it shows, the film does not start by itself. Opened from the home screen with no share link, the viewer goes straight to `app.walkIn`.
- **Spawn** (`app.spawn`, `app.walkIn`, `app.js`): `app.walkIn` glides down to eye level at the spawn, enters walk there and faces its landmark (`player.faceToward`). Back to start (`player.respawn`) uses the spawn too, then where loading began, then the middle of the campus. With no tile at the spawn (`?tiles=n`), `app.walkIn` enters walk at the centre of the view. The first walk on a device shows how to move in a toast, in the words of its controls (touch on a coarse pointer), once (`campus-walk-hint`).
- **Order and concurrency:** 3 download loops (`PARALLEL`, `viewer/world.js:17`; `pump`, `:314-320`). `nextTile` takes `'queued'` tiles only: urgent tiles first (`world.prioritize`), then `orderTiles` by distance to the focus and the view direction (`viewer/schedule.js:49`), centred tiles before the ones with no square (the town and the far houses round the campus, last; the skirt came in the first batch).
- **Data saver:** with `saveData` on, loading pauses after the first batch (`app.js:234`, `viewer/world.js:379-381`); only prioritized tiles load while paused. "Load the full campus" (in the info panel) calls `world.resume()` (`viewer/world.js:578`).
- **Far versions (LOD):** after `scene:complete`, `PARALLEL` (3) at a time, the tiles in view first and each part nearest first (`loadLods`, `loadFars`). Each one that arrives or fails sends `far`. A failed far version waits `farWait` (`:259`); the retry timer runs one more pass for the ones that came due. `updateLods` (`:274-291`) shows a tile's far version and hides its full meshes when the full tile is not in memory or is farther than `LOD_DIST[quality]` (`:211`: 260, 420, 650 m).
- **Profile:** `world.profile` is `'lite'` or `'full'` (`viewer/world.js:38`); `app.load` starts a run in lite on phones, on devices that report up to 4 GB of memory, on devices that report at most two logical processors but no memory estimate, or when the current WebGL context reports a known software renderer (`viewer/startup-profile.js`). The `lite` URL parameter overrides automatic selection. Lite defaults to Low; URL and saved quality choices still take priority. Lite also draws instanced trees past 60 m as their cards (`trees.setLite`; "Far tree cards"). The browser does not send hardware hints anywhere. Lite keeps the 9 centred tiles nearest the view in memory (`LITE_TILES`, `viewer/world.js:18`; `world.budget`) loads the light version of each tile that has one, and resizes every texture before its first upload to at most 1024 px on its longest side in a full tile and 512 px in a far version (`LITE_TEX`, `viewer/fit.js`), limits that stay after Load everything (a browser without `createImageBitmap`, or a failed resize, keeps the original); full keeps every tile, at full version, and a run that starts full keeps every texture pixel. Everything else that differs between the two reads `world.profile`: grass (`viewer/scenery.js:100`), trees set on the ground and far trees (`viewer/scenery.js:153`), the Load everything button and the stream line (`viewer/ui.js:41`, `:58`), and the idle sway rate and its low-battery stop (`app.js:277`).
- **Category textures** (`look.js` `catTex`): each starts as a 1x1 stand-in (mid-grey at half alpha, which the shader reads as no texture; a flat normal) and takes its file's image when it arrives. On lite, `scene:start` holds them (`holdTextures`): only `FIRST_CATS` (pavers, stone, mulch, plaster, concrete, brick: the start plaza) are asked for, and the rest wait in a list until `scene:ready` (`releaseTextures`), so the start square has the slow wire to itself. Full asks for every category as its first material compiles.

```mermaid
stateDiagram-v2
  [*] --> lite: world.load (lite device)
  [*] --> full: world.load (other devices)
  lite --> full: Load everything (world.loadAll)
```

- **Lite:** `scene:complete` and `__campus.loaded` report that the profile's selected tiles are in. Every 600 ms, `rebalance` evicts ready tiles outside the selection with two extra base tiles of slack, once the focus has moved 30 m and nothing is loading; when loading ends with tiles outside it (a flight away and back within 30 m while tiles loaded), `pump` trims them at once. `wanted()` (`viewer/world.js`) keeps the selected tiles, urgent tiles, and base or exterior tiles without a far version. A tile asked for by name (`prioritize`: a walk teleport, a flight, a shot's ground) stays urgent after it is in, and so stays in memory on top of the budget, until the focus moves 30 m, or until the asked tiles that are in number more than twice the budget (asks no one waits on any more, such as cancelled teleports); then the selection alone decides. An interior tile leaves memory with its last selected square.
- **Tile selection** counts centred base tiles in the first batch, the lite budget and `?tiles=N`. `nearestTiles` (`viewer/schedule.js`) includes each interior (`sw_in_<area>_t_*`) or exterior detail tile (`sw_<area>_t_*`) once if its manifest `squares` intersect the selection. The exporter derives these squares from geometry bounds. `squareDistance` uses them so `isLoaded` and `prioritize` find a detail tile from any square it reaches.
- **Lite to full:** `loadAll` (`viewer/world.js:400-418`) is the only transition. It sets `profile` to `'full'`, drops the budget, emits `profile` (`:403`), which sets `app.state.complete` false (`app.js:261`), and queues the full version of each light tile. Pressed while the first round still streams, it leaves the new tiles to that run, whose `scene:complete` then comes with every tile in; pressed after it, it waits for any running pump, pumps, and sends `scene:complete` again (`:416`). Either way grass, settled trees and far trees follow from that `scene:complete`. A light tile stays until its full version is `ready`, then `replaced` (`:420`) evicts it (or, still loading, marks it `'dropped'`, freed when it lands).
- **Shared files:** textures under `tex/` are loaded once per URL and sampler and counted per tile root (`createTextureShare`, `viewer/texshare.js:39`); freeing a tile skips shared textures. Geometry packs under `geo/` are buffer files that the loader fetches per tile.
- **Downloads and retries** (`viewer/fetching.js`): full tiles and far versions use one fetch, `fetchBytes`, and one retry rule. A download fails when no bytes arrive for 30 s (`STALL_MS`), on an HTTP error, or when the tile does not parse. A failed tile counts its fails (`tile.fails`, `tile.farFails`) and waits `retryWait(fails)`: 5 s, doubling to 5 min (`viewer/world.js:145-146`, `:259`). One timer serves both kinds (`retryLater`, `viewer/world.js:218-243`): it puts the full tiles that came due back to `'queued'` and pumps after `scene:complete` or during a data-saver pause; otherwise the load's own pump takes them. It also runs one far-version pass when a far version came due, unless one runs (that pass calls `retryLater` when it ends, as a pump does). `prioritize` marks every tile on the square that is not in yet, one that failed or is loading too, and it stays urgent through its failures until it is in and released as the Lite item above says. A tile that arrives after the trees were settled on `scene:complete` gets its own trees settled (`viewer/scenery.js`); each settle pass takes its tree groups when it starts, so passes that overlap do not lower a tree twice. Only the first failure of a tile shows a toast (`viewer/ui.js:66`). A tile that loads resets `fails` to 0. Retries go on for as long as the page is open; the lite budget still decides which queued tiles load.
- **Waiting for a spot:** `world.isLoaded(x, z)` (`viewer/world.js:581`) is true when every tile on that square is `'ready'` or has failed 3 times in a row (`SETTLE_FAILS`). The landing step, `player.teleport` and the film wait on it, so they wait for a failed tile's first retries (about 15 s) and then go ahead over the hole.

- **Source:** `manifest.json` is built with the site (pipeline: site build), not committed; a local checkout has none until `tools/web-export/site.sh` has run, and the viewer-test tools serve `_site/`.

### Far tree cards

`trees.js` draws every tree past the second middle version (in the lite profile, every instanced tree past 60 m, dithered from 55 to 65 m) as a card cut from the baked atlas (`viewer/treecards.json`, `treecards.webp`, `treecards-n.webp`; docs/VIEWER.md "Trees and shrubs").

- **Loading:** `createTrees` starts the load (`loadCards`, one promise for the page). Until it resolves the card mesh is hidden: a near tree past the swap distance draws its second middle version (or its full mesh before that version is built), and the stand-ins of tiles not in memory and the land-cover trees are not drawn; `addFar` keeps its list (`farPending`).
- **Lite swap:** each pick (`update`, at most every 250 ms) draws a near tree's mesh, its card or both by its distance (`liteDraw`), both over a band widened by how far the eye can go before the next pick at the speed it went since the last one (`eye`, `PICK_MS`); the shaders split the pixels every frame (`FADE`).
- **Ready:** the card materials are made, each tree group gets its species from its mesh names (others borrow one), the waiting far-tree list is built, and the trees update and redraw (`onChange`). Nothing leaves this state.
- **Failed:** a failed download or parse is logged and forgotten (`cardAssets` back to null), and the state is Loading again without a request. The next tile (`add`), stand-in list (`addPoints`) or far-tree list (`addFar`) starts a new load. No timer retries it.

### Offline cache

The service worker (`sw.js`) lets a second visit start from the device, offline or on weak campus wifi. The page registers it once, after the first `scene:ready`, so it never slows the first load (`viewer/offline.js`). `app.js` starts loading the campus when `startOffline` resolves (below).

```mermaid
stateDiagram-v2
  [*] --> none
  none --> installing: first scene:ready registers sw.js
  installing --> none: a shell file fails (all or nothing; tried again next visit)
  installing --> active: whole shell stored, old shell caches deleted, page claimed
  active --> waiting: a deploy changes the shell (new BUILD)
  waiting --> active: the next page start, before the campus loads; that page reloads once
  active --> none: a KILL deploy, or ?sw=0 on this device
```

- **Caches:** `shell-<BUILD>`: every served file outside `models/`, stored at install (site build step 1). `models`: model files the visitor loaded, each with its size (`x-bytes`). `models-meta`: the stored `manifest.json`, the page's budget and the use index.
- **Requests** (`fetch`): a page load gets `index.html` from the shell. Shell files come from the shell cache, else the network. `manifest.json` comes from the network if it answers well in 4 s, else the stored copy (an HTTP error counts as no answer; storing it is best effort). A manifest that differs from the stored one in more than its build time (`exported`) is a new export: the stored model files outside `tex/` and `geo/` go before the page gets it, so a tile never meets another export's shared files. Files under `models/main/tex/` and `geo/` have content-hash names: stored, never fetched again. Other model files keep their names across exports: a stored copy is answered at once and asked for again in the background with its ETag, so an unchanged file costs a 304 and a changed one is there on the next visit.
- **Budget:** the page sends its model budget at registration and on each `profile` event (`MODEL_BUDGET`: lite 60 MB, full 100 MB). After each store, the least recently used files go until the total fits; a file bigger than the whole budget is not stored, and any older copy of it goes. The use index is saved 2 s after a change and rebuilt from the cache if it falls behind.
- **First visit:** model files loaded before the worker controlled the page are listed from resource timing and sent to it (`seen`), at registration and once more when it takes control; it stores them from the browser's HTTP cache, with the manifest. If the two reports overlap, the worker shares one pending cache fill per model URL. It clears that entry when the fill finishes, including after a failure, so a later report can retry. This does not change how the worker adopts the manifest or refreshes named model files.
- **Updates:** the site build writes `BUILD` as a hash of the shell files, so a deploy of models only keeps the worker. A new shell installs beside the old one (the browser checks `sw.js` on each page load) and waits; the running page keeps a consistent old shell. At the next page start, `startOffline` finds it waiting and asks it to take over (`activate`, `skipWaiting`) before the campus starts loading: the old worker can hand over only with no requests in flight, which a loading page never allows. Chrome stops the old worker for the switch once the page has loaded, and a request that reaches it before the stop ends starts it again, so none does: the campus waits up to 3 s after the page's `load` (`TAKEOVER_MS`), and the files the browser asks for on its own (`manifest.webmanifest` and the icons, `BROWSER_FILES`; Chrome downloads an install icon just after load) go straight to the network by static routes set at install, never through the worker (offline, the browser shows its own stored copies or none). On the switch the page reloads once from the new shell. If the switch has not come by then, the campus loads on the old shell and the page reloads when the switch comes: Chrome makes it once the old worker has no requests in flight, and, when a page request started the old worker again while Chrome was stopping it, 5 minutes after it was asked. A worker replaced this way, or by the kill switch, stores nothing more, and neither does the kill switch itself: the `seen` and `budget` a page it took over sends again open no cache. Model files survive a shell update.
- **Kill switch:** a deploy with `KILL = true` installs a worker that takes over like any new version (at once when no page holds the old one busy, else at the next start), deletes every cache and unregisters; pages carry on from the network, and a page that registers it again gets the same until `KILL` is false. `?sw=0` does the same on one device: the page tells the worker that controls it to stop storing (`off`; it answers once the cache writes in flight are done), then unregisters it and deletes the caches.
- **Installed launch:** `manifest.webmanifest` opens full screen (`display: fullscreen`, then `standalone`); with no shared view in the link, an installed launch starts in the walk view at the campus centre (`viewer/ui.js`, `installed()`).
- **Check:** `tools/viewer-test/offline.mjs` on the built site: install criteria, offline reload after one visit, budget order, manifest error and change, update, conditional refresh, kill switch, `?sw=0`.

### Interiors and the glass rule

- **Data:** `app.rooms` from `viewer/rooms.json` through `parseRooms` (`app.js:245`, `viewer/rooms-math.js:16`), asked first on `scene:start` (`app.roomsReady`). `?interiors=0` or a failed fetch gives no volumes and no closed buildings. A closed building (`closed`: outline and door) has no volume, rooms or indoor graph; a walk that would start inside it starts at its door (see Entering walk). Its doors and glass are shut: a walker's step (`tryStep` in `viewer/player.js`) that would end within the walker's radius (0.3 m) of its outline, nearer than it began, is refused (`closedStops`, `viewer/rooms-math.js`), whatever the tile there holds, and `walk` slides along the outline as along a wall. A walker already inside one may walk out. With no `rooms.json` yet nothing is refused. `look.setInteriors(volumes)` (`app.js:247`, `look.js:902`) runs once per load.
- **Cull state:** in the cull pass (at most every 200 ms while moving, and on settle, `look.js:693`), `nearVolumes` finds the volumes within `INTERIOR_REACH` (40 m) of the camera (`look.js:696`, `viewer/rooms-math.js:6`, `:67`). Meshes whose centre lies in those volumes, grown by 1 m, skip the screen-size cull. The test uses the camera position, not the orbit target.
- **Glass rule:** the material copy is decided once per mesh in `setInteriors`, not per frame; the rest per pixel. Glass whose box reaches into a grown volume gets its own material copy (`look.js` `seeThrough`); per pixel, vertical glass inside the volume draws no fake rooms, and clear glazing (`isClearGlass`) is see-through from both sides with a Fresnel sky reflection and casts no shadow. Another model's dark glazing (`isDarkGlass`) is see-through too, darker, except in a rough volume while the camera is outside it (the shader tests `cameraPosition` against that volume): there it keeps its fake rooms, because a rough interior's shell lays its dark panes on its own wall. Instanced clear window units inside a volume use a 22 % opacity copy (`look.js:995-1006`). Shell and roof always draw; glass is never solid for collision (`viewer/world.js`).
- **Interior light:** each material reaching into a volume gets a copy with an even indirect light inside the outline; inside a `rough` volume, no sun, the sky falling off inward and half that light (docs/VIEWER.md "Interior light"). No light objects, no extra draw calls.
- **Glass and the walker:** `pushOut` (`viewer/world.js`) treats glass that is not instanced as a wall (instanced meshes, window glazing among them, have no collision) unless the contact point lies within 2 m of a volume (`throughGlass`, `inVolume`), read at each contact; with no volumes all glass is open. Rays, picks and ground lookups pass through glass.
- **Walk inside:** see "Entering walk". Room labels show in walk mode or with the camera inside a volume (`visibleRooms`, `viewer/rooms-math.js:91`).

### Labels and places

- **State** (`viewer/labels.js`): `visible` (localStorage `campus-labels`, `:35`, `:45`), `highlighted` (cleared after 6 s, `:17`, `:226`), and per label `hit`, `checks`, `found`, `nextTry`, `shown` (`:34`).
- **Anchor lookup** (`pump`, `:100-117`): a few ground lookups a frame on built collision only. A miss retries after a pause; a hit is confirmed several times before `found`. A new tile resets `nextTry` for labels not yet found (`:217`).
- **Layout** (`layout`, `:178`) runs on `camera` (`:249`) and on `frame` when something marked it dirty or a sight line, clear or blocked, is due for its recheck (`recheckAt`, `:260`). A label shows when it is in range (`inRange`, within `labelReach` of the mode: 1400 m in orbit and fly, 250 m in walk; places under 15 m in footprint radius, stations aside, within 250 m in any mode; lots within 200 m in orbit, 100 m in flight and never on foot, `viewer/labels-math.js`, `viewer/labels.js`), on screen, not a place name while the camera is inside a volume (unless highlighted), and it survives `declutter` (`viewer/labels-math.js:80`). Room labels also need a clear line of sight (`sightPass`); on foot, so do place names: a ray from the eye to the label point must not stop more than 5 m short of the place's footprint (`behind`, 8 rays a pass, checked again after 4 m, a change of eye height (a jump) or a new label point, and either result after 1.5 s, since collision near the walker is built while it stands and a small step can clear the edge of a wall).
- **Places:** `app.places` is set before the `places` event. Search ranks with `searchPlaces` (`viewer/places.js:85`); a query with a digit also searches rooms. Choosing a result or clicking a label calls `app.goToPlace`: prioritize the tiles, emit `place`, `flyTo` with `land`. Walking on a phone (`body.walking`, at most 700 px wide, `style.css`), the search box is a magnifier button while it does not have focus; focus (a tap) opens it over the whole top bar with its results under it, and losing focus folds it back to the magnifier. No script: the states are `:focus` and `:not(:focus)`.

### Time, sun and panels

- **Time:** `app.time = { date, preset }` (`app.js:43`). No clock runs: the time changes only through the time controls, "now", `[` and `]`, the film (its clock runs once a second while it plays and is put back when it stops) and share links. `app.setTime` emits `sun` and invalidates (`app.js:111-121`); the night sky, haze and lights follow the sun in `look.js`.
- **Sky light:** `scene.environment` is baked from the environment sky (`look.js` `bakeEnvironment`, which also reads the haze colours) when the sun moves more than 0.03 rad, when the moon brightens the night sky, and when the browser restores a lost WebGL context, which empties every render target. A lost context shows the out-of-memory message (`viewer/ui.js`); a restore hides it again.
- **Night lights:** two states, off and on, set by `setSun` from `night` (on above 0.02: the sun under the horizon, `look.js:458`). On, the night key light and the first `QUALITY.lamps` lamp lights (4, 6 or 8) are visible; off, all are hidden, so a crossing of dusk compiles the materials again (`look.js:279`, `:461-475`); the sun's shadow going off a minute later is another light set, another compile. The film compiles both ahead in parallel (`prewarm`). While on, `placePools` puts the lights on the lamps nearest the view: `update` passes the orbit target or the camera every drawn frame (`look.js:864`) and the lights move only when that point is 2 m from the last one they were placed for. A new or forgotten tile (`showLamps`, `look.js:450`), a new sun position (`look.js:281`) and a quality change (`look.js:825`) place them again at that same point. The skyline's aviation lights pulse on the sway clock (`setSway`, `look.js:427`), so they hold still whenever no frame is drawn.
- **Panels:** the panel, the info panel (`#info`) and the help dialog keep their open state in the DOM (`hidden`, `open`). The panel shows the mode switch, Overview, Tour, Labels, Map and Share; Top view, Measure, Film, Photo, Keys, Show notes at places (added by `viewer/finds.js`), sunlight and quality sit under More (`#more`, a `details` element, closed on each load). The info panel opens from the `i` button at the bottom right or `I`, and closes on its close button, Escape, a pointer down outside it, or the button again; it holds the credits, the position readout (`viewer/hud.js` puts it in `#info-position`), the drawing stats, a Detail row while there is a stream state to show (lite mode or the rest of the campus loading, with Load everything or Load the full campus), "Model updated" with the export date, and the notes on the model in a closed "Model details" section. The short credit beside the button (`#credit`) is hidden for the session on the first pointer down or wheel on the view, when the panel opens, or five seconds after the overlay lifts (the overlay carries the same credits until then). The film's idle start waits while the overlay waits for the view. In walk mode on a phone with the minimap on, the HUD is folded to the compass: a tap on it toggles `open` on `.hud` (the minimap); leaving walk mode, turning the minimap off or a wider screen clears it. The minimap's on state is in localStorage `campus-map` (`viewer/hud.js:88`); its pictures from above are rendered only when the view is idle (`tryMap`), and the map canvas is composed from them and the paths at most 20 times a second while the view moves (`drawMap`). Tools load after `scene:ready`; a tool that fails to load has its button disabled.

### Finds

`viewer/finds.js` loads once, after the first `scene:ready` (`app.js`); if `finds.json` fails to load or holds no valid find, it returns null and nothing is shown. It then checks once, because a walk started from a share link may already stand at a find. The walker is at one find or none (`here`), and the module checks on `camera` and `mode` events only. Outside walk mode, while the walker is not yet placed, or during a teleport, `here` is none. While `here` is none, the check is skipped until a fast walker (8 m/s) could reach the nearest find (`nextAt`).

```mermaid
stateDiagram-v2
  [*] --> away
  away --> at: walk mode, the walker within r of a find (plaque shown; found saved; bell or hawk)
  at --> away: walker past min(1.4 r, r + 12 m), a mode change, a teleport, or the film starts (plaque fades; hawk removed)
  at --> at: walker inside another find's r and past min(1.4 r, r + 12 m) of this one, or nearer that one by 0.15 radii (distance over radius)
```

The plaque shows on entering a find only when notes at places are on and that find's plaque was not closed during this visit (`plaqueShows`, `finds-math.js`); otherwise the find is still entered and saved and its moment still starts. Its close button (×, `aria-label` Close, 44 px) or Escape while it shows (not from a text field or with a dialog open, whose Escape is theirs) hides it and adds the find to `closed`, kept in memory only, so a reload shows it again. The switch "Show notes at places" (in the notebook and in More, one state) is on by default; off is saved as `off` in localStorage `campus-finds-notes` and hides a plaque showing now, on removes the key and shows the current find's plaque if it is not closed. The plaque takes no pointer events except its close button and Source link, so a touch on it still reaches the view, the walk sticks and Jump.

Found ids (`found`) only grow. They are kept in localStorage `campus-finds` as a JSON array; a failed read is an empty set, and ids no longer in the data are dropped on the next save. The notebook icon is hidden until `found` holds one id, then stays. Entering a find starts its moment (`finds-moments.js`); leaving ends it, fading its sound out and then stopping its sources and disconnecting its nodes. A moment's loop ticks every 250 ms and makes sound only while `app.sound.state` is `playing`, through its master gain. The hawk shape lives at most 60 s, or until the walker leaves; it does not start with reduced motion or on the lite profile. The station's moment shows the next train on the plaque, refreshed every 5 s, and plays one arrival per train that is due within a minute. The art in `finds-art.js` (the totem, the rocks per 160 m square) is added once each piece's ground can be read, checked again at each `tile` event, and stays. A piece stood while a tile under it had only settled after failing (`isLoaded` but not `isReady`) is built again on the real ground when that tile comes in; each piece is a collider (`world.addSolid`), taken out while it is rebuilt so its ground is not its own top. A hawk call already scheduled fades with its bus when the walker leaves.

### Ambient sound

`viewer/sound.js` has four states in `state`: `off`, `starting` (the AudioContext exists and the loops are loading), `playing` and `suspended` (silent, context suspended). The user's choice is `on`, kept in localStorage `campus-sound` (`:19`); it is off by default. `why()` (`:29`) names what silences the sound: a hidden tab, a low battery (`app.batteryLow`, the sway rule), the film started while the sound was not playing (`filmQuiet`, `:168`), or the browser interrupted the context (a phone call, another app's audio; `onContextState`, `:127`). `sync` (`:107`) moves between `playing` and `suspended` from those facts; it runs on `visibilitychange`, `cinema`, every context state change and once a second while the sound is on.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> starting: speaker button on, or a tap or key with the saved choice on (creates and resumes the AudioContext)
  starting --> off: a loop fails to load (toast; the choice goes back to off)
  starting --> playing: loops decoded and started, why() null (master fades in)
  starting --> suspended: loops decoded, why() names a reason
  playing --> suspended: tab hidden, low battery, browser interruption (master fades out, then the context suspends)
  suspended --> playing: every reason gone (context resumed; after an interruption, at the next tap or key)
  playing --> off: speaker button off
  suspended --> off: speaker button off
  starting --> off: speaker button off
```

The AudioContext is created only inside a user gesture (`start`, `:76`): the speaker button, or with the saved choice on, the next `pointerup`, `keydown` or `touchend` on the page (`:162`). The same gestures resume a context the browser interrupted. The loops load once (`loading`) and keep running while suspended; off and suspended fade the master gain to 0 and then suspend the context. The film never starts the sound: one that starts while the sound is off or starting keeps it silent until it stops; one that starts while it plays keeps it playing.

## Pipeline

```mermaid
stateDiagram-v2
  direction LR
  evidence --> paint: tools/evidence/fetch.py
  paint --> build: blender/scripted/paint.py
  build --> export: build.py writes sw .blend
  export --> pr: build_web.sh writes models/main
  pr --> review: CI green
  review --> merged: one review pass
  merged --> built: site workflow builds _site from main
  built --> live: deploy-pages publishes it
```

### Scripted build (`blender/scripted`)

- **Run steps:** `blender/scripted/README.md:26-37`: evidence per area, paint sheets, `build.py` in Blender, then `SCENE=sw bash tools/web-export/build_web.sh`.
- **Areas:** `layout.areas()` takes every folder with a `footprint.json` or an `interior.json`, or the ones named in `--areas` (`layout.py:32-40`). Areas build in name order, except that `build_after` puts an area after the ones it names; a loop stops the run (`layout.py:57-68`). A run that holds a claimant (an `own_tiles` area whose `supersede.claim` names other areas) and an area it claims stops before anything is built (`layout.check_claims`, `build.py:232`): with no `--areas`, every area is selected, so a full build stops while `streets` claims `normal`; build the claimant alone.
- **Per area:** `build_area` (`build.py:63`), or `build_groundless` for interior-only areas (`build.py:44`). Shared edges take their heights from one `SEAM` object for the whole run (`build.py:29`, `:141-143`), so the order decides which area sets them. Areas with `adopt.json` copy objects from a pinned release `.blend`, checked by sha256; a missing path or a mismatch stops the run (`adopt.py:190-200`).
- **Output:** `build.py` refuses a path inside the repo (`build.py:177`) and saves once, after every area built (`build.py:195`): a failure in any area leaves the output untouched. With `--preview`, preview renders run after the save (`build.py:197`), so a preview failure exits with an error over a saved file.

### Export (`tools/web-export/build_web.sh`)

On a host with no `/workspace`, run it through `tools/web-export/workspace.sh`, which maps a folder of yours there in a private mount namespace.

`set -u` with a `fail` step on each command (`build_web.sh:22-23`); a failed step exits 1. Every stage works on `models/.main.stage`, a copy of `models/main` made at the start (`:41`) on the same filesystem; the copy replaces `models/main` by rename only after the last check (`:178`). A failed run leaves `models/main` as it was; a run stopped between the two renames leaves it in `models/main.old`, and the next run puts it back first (`:39`). Stages:

1. **Gate** before every Blender start: no `.lock` from the hourly sessions, enough free memory (how many other Blenders run does not matter) (`gate`, `:53-62`). It only checks the session locks; it does not take them. Two runs that share a work folder or a checkout take turns: the second waits on a `flock` at the start (`:41-44`). It waits with no time limit and prints what it waits for each time that changes.
2. **Plan** (unless `SKIP_PLAN=1`): `plan_chunks.py` in Blender, then `make_chunks.py` (`:56-60`), then `plan_pins.py`, which moves the objects named in `plan_pins.json` to their tiles: the moves sessions made by hand on the export box, which a fresh plan would undo. An object goes to the 160 m tile that holds its centre. Objects with a custom `tile` property go into one tile for their group in the cell of the group's centre. Interior-only areas get `in_<area>` in `blender/scripted/build.py` and export as `sw_in_<area>_t_<x>_<y>`. The site-specific exterior builders in `building.EXTERIOR_MODELS` take elevations from their plans and scripts. A groundless area with only these parts needs no LiDAR grid. Each builder assigns its group with the `tile` property and exports as `sw_<group>_t_<x>_<y>`. Use `--areas <area>` for the build and `ONLY` with the matching tile name for the export. The main run writes `source.txt` for the north run (`:61`).
3. **Prune** (full build): delete staged and raw tiles that left the plan, with their labels and door lists (`:63-73`).
4. **Published colours:** `published_colours.mjs` reads the colour of every untextured material in the published tiles of this scene into `published_colours.json`, before any tile is replaced. In each export, `export_web.py` gives every stand-in RGB (an RGB node where the release strip removed an image) the value that makes its material export that colour; a file that still has its images has no stand-ins. When no stand-in value in 0..1 reaches it (a chain that multiplies the stand-in by something darker), the material exports the published colour itself as a flat factor, logged `WEB stand-in pinned` (#278).
5. **Export** each tile with `export_web.py` under the watchdog. Object and mesh custom properties are dropped before the glTF write, except `door` on objects named `DOOR_*` (entrance leaves from `building.door_leaves`), which goes out as node extras; each leaf's materials carry a `door_leaf` extra, so optimize's dedup and join keep every leaf a node of its own for the viewer (#119). Before the strip, `doors_index.py` turns the `DOOR_*` leaves and any `doorways` property (a JSON list a main-model doorway cut leaves on its wall) into one record per door (`at`, `facing`, `width`, `height`, `level`, `step_free`, `leaves`, `entrance`), written next to the raw tile; optimize copies the list to `doors/<tile>.json`, or removes that file when the tile has no doors. `doors_glb.py` writes the same list from a committed tile's `DOOR_*` node extras (leaves only).
   - **Materials** (`flatten`): every material becomes one Principled BSDF with flat colours, an allowed image or a leaf card's opacity image. A procedural opacity mask (a Principled Alpha not fed by an image, or the factor of a Mix Shader with a Transparent BSDF at the output) takes one of three branches. It is baked when it reads only the mesh UVs and their range is at most 16 UV units a side: Cycles bakes it on a plane laid over the UV range of the material's meshes (`uv_box`, `bake_mask`, logged `WEB baked`; a wider range is logged `WEB not baked`), and a texture transform lays the image back over that range (a bake that raises is logged `WEB bake failed`, counted as `bake_failed` in the `WEB materials` line, and the material takes the rules below, as if not baked, except that a Mix Shader mask keeps the visible shader's colour), and it exports as a cutout (MASK; the extra `cutout` when it is not foliage) or, when soft, as a `decal` with that image as its alpha. Otherwise a Principled Alpha mask that ends in a hard comparison stays solid (`cutout_mask`), and any other Principled Alpha mask exports see-through at 0.3 as a `decal` (logged `WEB decal`), except on foliage names and leaf cards with an opacity image, which stay as they are. A Mix Shader mask that is not baked keeps the shader `find_bsdf` reaches. Right before the glTF write every material is tagged and the depsgraph evaluated once more: the writer reads materials from the evaluated depsgraph, which a bake evaluates partway through the material loop. After the write the exporter reads the file back and stops (exit 1, so nothing is published) if any material lacks `cat`, the mark every flattened material carries.
   - **Paint tiles:** a material that reads world-XY paint tiles (image names matching `PAINT_RX`: `wsNNN_mask_tile_*`, `wsNNN_<place>_paint_tile_*`, `wsNNN_<place>_hatch_<colour>_tile*`) adds its prefix to the tile's `<tile>.glb.paint.json` sidecar, and a colour Mix whose factor a paint tile feeds flattens to its A input (`paint_mask` in `sock_col`): the surface keeps the colour under the paint, which the viewer draws from the paint layer.
6. **Per-tile processing** tints leaves, instances trees, optimizes and compacts. The optimizer leaves compression to `meshopt-float.mjs` on scripted tiles so shared ground edges keep the same float positions.
   **Paint** (main, only when the mask tiles in `montclair-state/data` exist; otherwise the published layers stay): `paint.py` reads the sidecars of the chunks in the plan and makes one RGBA layer per prefix from `data/<prefix>_mask_tiles.json` (2.5 cm/px; red = white, green = accessible blue; an object-form list adds yellow tiles, painted on last). A list whose white tile names a file of another prefix's list as replaced joins that prefix's layer, without the replaced file. It writes `paint_<prefix>.webp` and `paint.json` (`look.js` draws the first 8; more logs a warning).
7. **Tile scripts** (`tile_scripts.json`): after compacting, each script listed for a freshly exported tile runs on it, in list order, before supersede and the later passes. A listed script that is missing or exits non-zero fails the export, and nothing is published. Tiles this run does not export keep their published bytes, so their scripts do not run again.
8. **Land cover** (main, when its inputs exist), **supersede** (when any `sw_*.glb` exists, `:125`): cut other sources' ground under the scripted footprints, and apply each area's supersede volumes: a ring volume takes the other sources' triangles inside it out at any height, only above `above`, only at or below `below`, or only in the band between the two (a door through another model's wall), and far-field trees inside a ring go only when the volume has no `keep`, no `above` and no `below`; tiles cut under older rules stop the run (`supersede.mjs:463-468`). A claim is active once the claimant's own tiles are in the folder: then the claimed areas' ground and curbs (`SW_ground_`, `SW_curbs_` of any area but the claimant) are cut out of the `sw_` tiles inside the claimant's footprint too (`claim.mjs`, `supersede.mjs:67-71`), whether or not those areas are in this export. Each cut records its rule hash in the tile, so a second run changes nothing; a claimed `sw_` tile cut under another hash stops the run, and the only way back is to restore it from git as it was before the claim, then run again.
9. **Far field and filters** on the staged tiles: far cut, skirt (simplified, then re-heighted from the 1 m LiDAR where it is the only ground in the campus box: `skirt_ground.mjs`, once per exported skirt; `skirt_dem.py` makes the grid once, only when a skirt still needs it), zero-area triangles, instance filters, far trees.
10. **Labels:** `manifest.py` with `LABEL_TILES` writes `labels/<tile>.json` (`version`, `saved`) for each tile this run exported, and on a north run `hide.json` (the superseded-ground list) (`:175`).
11. **Floating pieces** (unless `FLOAT_CHECK=0`): `check_floating.mjs` reads the staged tiles and the skirt one file at a time. A node or GPU instance under 15 m across needs geometry of another node, in any tile, within 3 m around it that reaches to within 5 m of its bottom; support is the triangle surface sampled per 2 m cell, not only vertices. Any floating piece fails the run (one line each), so nothing is published. About 2 GB of memory. Then the 95 MB check.
12. **Grey roof tile:** `check_rooftile.mjs` reads the staged tiles and fails the export when a `rooftile` material has an untextured base colour with no hue (a noise-built colour flattens to 0.45 grey), except the courses the viewer draws grey on purpose.
13. **Swap:** the stage becomes `models/main` (`:178`).

Each committed tile is final and carries its own images and geometry, and its label file names the export that wrote it. Far versions, shared images and geometry, tree stand-ins, `manifest.json`, `viewer/rooms.json`, `viewer/doors.json` and `viewer/indoor.json` are not committed (`.gitignore`): the site build makes them (below).

### Site build (`tools/web-export/site.sh`, `.github/workflows/pages.yml`)

1. **Copy** the served files from git into `_site/` (everything but `blender/`, `tools/`, `tests/`, `docs/`, `notes/`, `tasks/` and the markdown files). `build_rooms.py` writes `viewer/rooms.json` from the interior plans and the tiles' object names. The tiles' `doors/<tile>.json` are merged into `viewer/doors.json`; the per-tile files stay. `build_indoor.py` writes `viewer/indoor.json` from the interior plans and the same door files. Then `sw.js` gets its shell list (every copied file outside `models/`, but the licences, the social card and markdown) and `BUILD`, a hash of those files (see "Offline cache").
2. **Embed** any shared images and geometry back into the tiles (none once tiles are committed whole).
3. **Rooms cut:** `rooms_cut.mjs` takes the other sources' ground (`blender/scripted/ground_patterns.json`) out of every tile inside each interior volume of the `viewer/rooms.json` built in step 1: the outline moved its `edge` inward, from 0.1 m under level 1 up to the top ceiling, cut exactly there. No ground shows through an interior's floor, and no committed tile changes.
4. **Walks joined** (#582): `join_walks.mjs` follows every walk of `viewer/paths.json` (not streets or stairs) across the near-horizontal paving of all tiles and compares its cross-section every 0.25 m (`walks.mjs`). A stretch between two good cross-sections is rebuilt when it has no paving, only two rims, less than the walk's width, sides that jump, or a step, and two sources meet there. A side that jumps within the scripted ground's own walk is tapered too. A route that ends on the side of another walk, and the ways round the corners of a junction with no paving on it, are followed as well. Everything paved inside the new strip is cut out of every tile, with the beds and lawn caps on it, and one ruled surface goes into the walk's own primitive, in its material and with its brick edge.
   - A strip is at most 12 m long. It never crosses a road, a stair, a wall or a drop of more than 0.6 m, and never climbs more than 1 in 10: the log lists those stretches by reason.
   - A band of the old OSM walks too thin to walk on, or a small piece of them alone in the ground, goes, with the curb along it. Joint lines that lie on no slab of their own tile go.
   - Each place has one owner: a paving triangle goes when other paving covers all of it. Flush paving gives way in this order: old OSM walks, the scripted terrain paving, then of two builds the one that lies lower over most of what they share. Decks and built roads stay whole.
5. **Paving on top:** `pave_ground.mjs` reads the near-horizontal paving of every tile (`pave.mjs` `kind`: a material `cat` of asphalt, concrete, pavers, brick or stone, but not curbs, steps, sills, footings, walls, terrain or the context's `MID_` far layer). It runs the pass below twice. First the scripted builds' terrain paving (`pave.sinksAsTerrain`: the paving primitives of a `SW_ground_` mesh, graded on the LiDAR, but not its asphalt, since lot paving is only raised, AGENTS.md rule 6) is the moving ground and the other sources' paving the surface: it goes under that paving like terrain, up to 2 m, with no island exception (a primitive of it lying on another source's paving is that paving drawn twice), #241. Then, with the paving read again at its new heights, tile by tile, it moves the soft ground (grass, mulch, gravel and turf, or ground-named meshes with a ground material; not ballast, and not a built part whose material names concrete, a curb, a wall or the like) that stands from 0.5 cm to 30 cm over that paving, from any tile, to 3 cm under it. Terrain (a mesh named as LiDAR ground, terrain, DTM, skirt, apron, patch, fill, feather, stitch or under-patch, or a scripted build's `SW_ground_` mesh, and not mulch) has no designed height, so it goes under paving it stands up to 2 m over (`pave.reach`); a bed keeps the 30 cm limit:
   - A triangle that is the top soft ground over paving anywhere inside it is split edge by edge, down to 0.5 m in at most 8 rounds, with every attribute interpolated. Its neighbours split on the same edges, so the mesh stays closed, and its vertices over the paving go under it.
   - Then the soft ground is cut exactly at the paving's outline (`pave_cut.mjs`, #269). The outline is the edges that one paving triangle uses, merged by position across meshes and tiles, less the edges with other paving beside them or higher paving just inside them (a sliver of a lower level that runs out past a plaza's edge). Its corners are merged by plan position, so paving stacked at one place gives one run. A soft triangle that the outline crosses, where any of it over the paving goes under (a corner, a crossing or an outline corner inside it), gets new vertices where the outline crosses its edges, at the outline's corners inside it and where two runs cross (two pavings that overlap in plan), and is split along the outline's runs. A run that ends inside the triangle goes on to its nearest corner. Its neighbours split on the same edges, so the mesh stays closed. A triangle whose runs branch or loop is first split at its edges' middles, down to 5 cm in at most 4 rounds; one still not plain is split only at its edges. A vertex on the outline takes the paving's height there. So the part over the paving goes wholly under it and the rest keeps its heights, then the feather below applies.
  - Terrain that went under is feathered (`pave.settle`): a vertex of the same primitive off the paving, or more than 0.5 cm under a paving top it did not go to (a deck or frame over the ground beside a sunk walk; ground flush with the paving stays), within 3 m (`FEATHER`) of vertices that went under, comes down until it stands at most 0.5 (`SLOPE`) times its plan distance over each of them, so the ground rises from the paving's edge as a 1 in 2 bank. Beside terrain that went 0.3 m (`DROP`) or more under, terrain triangles in that band that would come down and show are split to 0.5 m too (`pave.inBand`). Nothing goes up, terrain with no vertex gone under within 3 m stays, and beds and lawns are not feathered.
   - A soft primitive named as an island, median, planter or tree pit, or with 90% or more of its vertices over paving, was laid on the paving on purpose and stays.
   - Vertices within 0.5 cm of the paving (one ground mesh's own seam) stay at its edges; 0.15 m or more inside them, ground less than 3 cm under it goes to 3 cm, so the two do not flicker.
   - Paving other than the terrain paving never moves, and no committed tile changes. The log names each kept primitive.
6. **Ground edges:** `ground_edges.mjs` finds every open edge of soft ground (`edges.mjs`: an edge one triangle uses, a mesh's soft primitives taken together so a material seam is not one). It skips triangles steeper than about 70° and primitives whose triangles mostly stand up (plant cards). It reads the ground beside each edge 5 cm out, from every tile's soft ground, paving and water. Where that ground is more than 2 cm lower, or there is none, the edge gets a face down from it: 10 cm past the lower ground, or 1 m. The face is in the mesh's own material, faces away from it, and its normals point out. A step where one source's cut ground stands over another's then reads as a bank, not a dark line (#244). Tile seams and flush neighbours get none, and no committed tile changes. An accessor keeps its quantised type unless a lowered point falls outside its range.
7. **Buried ground:** `buried.mjs` drops each soft or scripted ground triangle that paving of its own tile hides whole, 0.3 m past its edges too. The context and skirt tiles keep all of theirs.
   - Steps 3 to 7 read every tile, so any tile change runs them all again. Their result is kept as `.lodcache/ground-<key>.tar`, keyed by the tiles, the rooms, the ground patterns, the tools and the pinned packages. A viewer-only change takes it from there. One is kept.
8. **Far versions** run through `lod.mjs` for each `t_` tile, one process per CPU, and are cached in `.lodcache/` by tile hash, settings, scripts and pinned packages (`actions/cache` keeps it between runs). Scripted tiles keep the borders of ground primitives during simplification and use `meshopt-float.mjs` for compression. The cache key includes that script. Then drop zero-area triangles.
9. **Far ground:** `skirt_lite.mjs` writes the lite profile's skirt (`lite/skirt.glb`) and `terrain_lite.mjs` its campus ground (`lite/context.glb`: the LiDAR terrain thinned by distance from `viewer/paths.json` and the context's paving; the build stops if it finds no terrain node or no path); `ground_far.mjs` then adds yard trees where the canopy map has canopy and the far trees leave the ground bare (a second run adds none), never on the campus tiles' pitches, structures, water, paving or ground nor on the land cover's paved ground or water (`yard_clear.mjs`; it prints the places refused per kind, and stops the build if a yard tree in the written list stands on one), and stands the far houses and far trees on the lower of the two skirts.
10. **Leaves apart:** `leaves.mjs` moves each tile's shrub leaf cards (instanced batches of at least 1000) into `leaves_<tile>.glb`. The manifest marks those files `late`: they ride with their square but stay out of the first batch, and load once the rest of their square is in, so a phone can walk in before the hedges fill in.
11. **Instance filters again:** `inst_filter.mjs` stores every tile's instance transforms through meshopt's filters (every vertex within 1 mm). The steps above write tiles through gltf-transform, which stores them as plain floats; it runs before the share step, which works on the bytes as they will be served.
12. **Share** images (`share_tex`) and geometry (`share_geo`), add tree stand-ins (`tree_points`), write `manifest.json` (`manifest.py`: each source's label composed from its tiles' label files), then drop `labels/` and `hide.json` from `_site/`.
13. **Check** no file is over 95 MB.

A run takes about 2 minutes on a4000 from an empty cache, and the paving step about 80 s more (Legion); with the cache, only changed tiles rebuild their far versions. A tile PR touches only its tiles and their label files, so two tile PRs on different tiles do not collide.

### Manifest (`models/main/manifest.json`, built)

Written into `_site/` by `tools/web-export/manifest.py` in the site build, never committed: `tiles[]` (`file`, `bytes`, `center` for `t_` tiles, `lod`, `lite`, `lite_bytes`, `tex`), `paint`, `source_saved`, `source_version`, `sources`, `landcover`, `far_trees`, `hide`, `exported`, `tex` (shared file sizes), `total_bytes`. Read by `viewer/world.js` (tiles, hide, tex, lod, lite), `app.js` (paint, landcover), `viewer/scenery.js` (landcover, far_trees) and `viewer/ui.js:46-50` (source snapshot line). `sources` gives each source (by file prefix: none main, `n_` north, `sw_` sw) the newest `saved` of its tiles and a `version` of the version most of its tiles carry, then the tiles from other versions ("ws251b; t_-1_0, t_-3_-2 from ws277b"). `hide` comes from `hide.json`, else empty.

### Screenshots (`tools/viewer-test/shots.mjs`)

```mermaid
stateDiagram-v2
  direction LR
  serving --> waiting: site.sh builds _site (unless it came from this tree) and the --base worktree (unless the published site is that commit), under locks of their own; local servers start
  waiting --> locked: flock on /tmp/campus-shots
  locked --> shooting: progress.json read (--resume) or started; shots-run.mjs starts one Chrome in its own process group
  shooting --> shooting: per pose, a ground pose's tile asked for and its ground read once that tile is in, camera placed, settled (WebGL context not lost, tiles under the view's focus in, 1.5 s with no download), two frames, picture written at once, pose recorded in progress.json
  shooting --> failed: a ground pose with nothing to stand on (no ground, or no tile of the page there), or another error that is not a renderer crash
  shooting --> shooting: --resume, a pose progress.json records as done: skipped, its pictures kept
  shooting --> relaunched: the page's renderer died while loading or shooting a pose
  relaunched --> shooting: fresh page (fresh renderer), the pose once more; relaunch logged and counted
  relaunched --> shooting: died again on that pose: no picture, a fatal problem; the next pose gets a fresh page
  shooting --> done: compare sheets written and recorded, Chrome closed in finally, lock holder ended
  done --> failed: a pose without its picture (or a comparison without its before picture), or a fatal problem (this run's or, on --resume, one progress.json kept)
  serving --> killed: time limit or signal
  waiting --> killed: time limit or signal
  locked --> killed: time limit or signal
  shooting --> killed: time limit, a step with no progress for --stall minutes (15), or signal, SIGKILL to the shots-run and Chrome groups
```

- **One browser per machine:** `browserLock` in `shots.mjs` starts `flock -x /tmp/campus-shots` as a child that holds the lock until it ends; a second run waits. The kernel releases it when the holder dies, so no stale lock exists. Site builds run before it. `flock` on the working tree's folder, to the end of the run, keeps another run from rebuilding the site being shot; `flock` on `~/.cache/campus-shots` lets one before build run at a time.
- **Steps:** `shots-run.mjs` sends what it is doing (opening the page, loading tiles with the count and bytes in, settling a view, taking a picture). The stall timer restarts when the step text or the bytes loaded change, and leaves out a strip's waits between frames, and the stall and time-limit messages name the step.
- **Sites:** `_site/.shots-tree` holds the hash of the working tree `_site` was built from; any `site.sh` run removes it. The before site is the published one when the newest successful `github-pages` deployment (`gh api`) is the `--base` commit and the site answers.
- **Kill:** every child (`site.sh`, `npm ci`, `shots-run.mjs`, the lock holder) starts `detached`, so each is a group `killAll` can SIGKILL; Chrome's pid comes back over IPC and its group is killed too. `killAll` waits until those groups are gone, then kills the lock holders last, so a waiting run starts only after this run's browser has ended. `shots-run.mjs` exits when its IPC channel closes, so a supervisor killed with SIGKILL does not leave a browser behind.
- **Root:** Chrome's sandbox stays on, so as root `shots-run.mjs` runs as `--user` (default `shooter`) from a copy of the two scripts in a temporary folder that user can read, with a `TMPDIR` of its own, inside its own memory scope (`systemd-run --scope`, `MemoryMax` one third of the machine's memory or `SHOTS_MEMORY`, no swap), so the one Chrome is not charged to the calling worker's memory cap; pictures come back over IPC and the supervisor writes them.
- **Progress:** each picture is written when it is taken. A finished pose (its pictures, a strip's sheet) and each compare sheet is recorded in `<out>/progress.json` (`run`: a hash of the poses, options, working tree (commit, changes, new files; when the after build comes from it) and before commit; `total`; `done`; `problems`: fatal problems; `updated`), written to a temporary file and renamed. `progress.json` is read and written only under the lock. `--resume` refuses a `progress.json` whose `run` differs, skips what `done` records (a page group with every pose done is not loaded) and fails if `problems` is not empty; without `--resume` a run starts a new `progress.json`.
- **GPU (the default on WSL with Windows interop; `--software` turns it off):** without `--gpu`, a GPU browser that cannot start (one trial launch before the run) falls back to software; with `--gpu`, the run fails. From WSL on Legion or a4000, `shots-run.mjs` runs under Windows `node.exe` and drives the Windows Chrome (else Edge) on the GPU through Direct3D 11, sandbox on; the job and the messages travel on its stdin and stdout (WSL's NAT network lets Windows reach the WSL server, not the reverse). On Linux with a GPU render node (`/dev/dri/renderD*`) and no Windows interop, `--gpu` (named, never the default) starts `shots-run.mjs` over IPC as on the software path and launches the local Chrome through ANGLE on Vulkan, sandbox on. Windows programs start through the WSL session socket in `WSL_INTEROP`; when that socket is closed (a detached `jawn-ops fleet run --detach --wsl-held` job inherits the socket of the session that started it), the run uses the first open socket under `/run/WSL`, or fails naming the fix. Each page reports its WebGL renderer once its tiles are in; a software renderer fails the run. A time limit or a signal runs `taskkill /F /T` on that `node.exe` before the lock is released. A pose with `frametime` is timed after it settles (still frames, `look.update` and `look.render` waited for with a one-pixel `readPixels`, within a `seconds` budget); results go to `frametime.json` as they arrive and into `progress.json` (`frametime`).
- **Done means pictures:** after `shots-run.mjs` ends (`close`, so the IPC channel is drained), `shots.mjs` checks that every pose wrote its picture (`<name>.png`, `<name>-strip.png` or `<name>.compare.png`) and fails the run, naming the missing ones, if not.

### Review, merge and deploy

```mermaid
stateDiagram-v2
  direction LR
  branch --> pr_open: jawn-ops pr create (ready)
  pr_open --> affected: classify the exact PR diff
  affected --> ci_green: selected checks pass and confirmed skips report success
  ci_green --> reviewed: one independent review pass
  reviewed --> review_ready: real bugs fixed, the rest listed in the PR body
  review_ready --> merged: coordinator merges
  merged --> main_push: merge updates main
  main_push --> main_checks: checks runs on the pushed revision
  manual_checks --> main_checks: dispatch checks on main
  main_checks --> pages_build: all four required jobs pass
  main_checks --> deploy_blocked: a required job fails
  pages_build --> live: Pages publishes the built artifact
  site_dispatch --> standalone_build: dispatch site directly
  ci_green --> pr_open: a required check fails, push a fix
```

- **Checks.** The [checks workflow](../.github/workflows/ci.yml) reports `lint`, `viewer`, `viewer-smoke` and `repo-guard` on every PR and main push. On a confirmed docs-only PR, `viewer` checks local references and offline links and `repo-guard` still runs. GitHub records skipped lint as successful, and `viewer-smoke` accepts the skipped parts for that docs-only diff. Blender session archive and generated tile or label changes can skip JavaScript syntax and HTML validation. Viewer unit tests still check the tile set, and the three browser smoke parts still build the site and run on headless Chrome. Main pushes and workflow changes run all checks. An unavailable or unrecognized comparison also runs all checks. The `site` workflow builds the whole site on every PR. Blender smoke and CodeQL also run.
- **Review:** one independent review pass per PR, by a model from a different provider than the author. Real bugs found in that pass are fixed in the same PR; other findings are listed in the PR body. No second verify round. Codex connector threads are handled per AGENTS.md rule 12.
- **Merge:** a PR is ready for merge when CI is green and the one review is done, at a named head SHA. The coordinator merges.
- **Deploy:** A push to `main` runs the `checks` workflow. Its `pages` job calls `site` with deployment enabled after `lint`, `viewer`, `viewer-smoke` and `repo-guard` pass on that revision. The called workflow builds `_site/`, uploads the artifact and publishes it with `actions/deploy-pages`. A revision goes live when Pages publishes the artifact. A failed prerequisite blocks deployment, and a run in progress on `main` finishes. A newer push waits behind it and replaces a run that is still waiting.
- **Manual run:** Dispatch `checks` on `main` to run the same prerequisites and publish after they pass. Dispatch `site` directly to build the site without publishing.

### Daily model release

The `.blend` models are GitHub Releases, one a day, tagged `model-YYYYMMDD` (`README.md:40`). The hourly modelling sessions (Void, a Codex runtime outside the fleet; lgn-cemain stands in this week) own the main and north `.blend` and the release. The release steps are in the session runbooks (latest: `blender/montclair-state/scripts/ws278/RUNBOOK.md` and `strip278.sh`; Void's last: ws268): memory gate, strip imagery, check that no libraries or unpacked images remain, size check, sha256, then a manual `gh release create` with the file and `SHA256SUMS.txt`. A main file rebuilt from a release has no ortho images: the strip gave each such material a stand-in RGB. The export sets those stand-ins from the published tiles' colours (Export, stage 4), so a re-exported tile keeps the published colours; a material that is new since the last publish keeps its stand-in. The repo holds no automation for it; a routine after the evening session is open in `docs/ROADMAP.md:83`. The export checks the hourly sessions' lock files before each Blender start (`build_web.sh:30`, `:36-39`) but never creates them, so a session that starts after the check runs beside the export.

## Implicit, duplicated and contradictory state

Each line: what decides a state without naming it, where, and the issue.

| Kind | Where | What | Issue |
|---|---|---|---|
| Implicit | `build_web.sh:125` | Whether supersede runs depends on `sw_*.glb` existing | none: the sw tiles always exist while scripted areas do |
| Implicit | `viewer/permalink.js:81`, `viewer/ui.js:197-199` | A link without `l` turns labels off and stores that | none: by design (`encodeView` writes `l=1` only when on) |
| Implicit | `viewer/ui.js:71-72` | The "tap again" confirmation is a DOM attribute and a 4 s timer | none: page-only, no other reader |
