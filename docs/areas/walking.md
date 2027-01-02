# Walking

## Walking

**Entering walk** (`app.setMode`, `faceOpen`, `app.js`): from a wide orbit view (camera more than 200 m from the orbit centre, `WIDE_M`) with no `at`, no view owner, a spawn and no chosen place at the orbit centre, `setMode` hands over to `app.walkIn`, so the arrival view and the overview start at the spawn, not at a far wall. Otherwise the spot is the `at` argument, else a pick at the screen centre (from orbit), else the orbit target or the camera. A spot inside a closed building (`closed` in `rooms.json`, from `blender/scripted/closed.json`) becomes that building's door (a walk to a given `at` first waits for `rooms.json`, `app.roomsReady`, before any state changes), and the walker faces the wall that holds the door once standing (`closedDoor`, `viewer/rooms-math.js`). `player.teleport` (`viewer/player.js:127-146`) waits until the tiles there are in, builds collision and stands on the surface at or below the storey under the camera (`walkStartY`, `viewer/rooms-math.js:118`). It resolves `true` (standing), `false` (nothing to stand on) or `null` (a newer teleport or a mode change cancelled it). Once the tiles are in, the landing rule below may give another spot: for a walk with no `at` always, for a given `at` when a walker cannot stand there (`landing.stands`: no ground near that height, or shut in by walls, such as a link into a building without rooms). On `false`, `respawn` tries seven spots around the spawn (`app.spawn`), then around `app.home`, then around the middle of the campus, and faces the spawn's landmark when it lands there (`viewer/player.js`, `respawn`). After a drop with no `at` that stands (`true`), a wall within 4 m ahead at eye height (`NOSE_M`) turns the walker, level, toward the clearest of 16 directions (`faceOpen`, rays to 40 m on built collision). `app.walkIn` enters walk at the spawn (see Tile loading, The start and Spawn). Falling more than 60 m under the campus also respawns (`viewer/player.js:97`).

**A platform's edge** (`offPlatform`, `viewer/player.js`): a step, or a jump from the ground, that would take a walker down onto a track bed, a tie or a rail (by the name of the mesh or its material) from ground that is none of them is refused, so nobody gets from a station platform onto the line.

**The walking character** (`viewer/avatar.js`, `app.wear` in `app.js`): third person's body.

- **State:** `app.walker` (the chosen id, in `localStorage` as `campus-walker`), `body` (null until the first file is in), `asked` (a token: only the newest choice comes in), and in each frame `pace`, `phase`, `air`, `landing`, `heading`, `still`.
- **Events in:** `mode` with walk loads the chosen one (in first person under the loading cover 1.5 s after the first picture); the figures in the menu and V call `app.wear(id)`; `player.place` calls `step` each frame in third person, and with `dt` 0 after a teleport, a change of view or `faceToward`, which sets the character down facing the way of the view.
- **Screech** (`viewer/screech.js`) adds two moments, both over the standing pose: `stop` (1.15 s, when they slow below 1.2 m/s within 0.8 s after more than 4 m/s) and `fidget` (3.4 s, 15 to 20 s after they came to rest, by one timer that each frame of movement clears). Going or leaving the ground ends either; `reset` (set down elsewhere, another character) ends both and the timer. With reduced motion neither starts; on a hidden page or in first person the timer starts anew. They rest only when moments, blink, mouth and eye have ended.
- **A file that fails** leaves the one that is there (or nobody) and is asked for again with the next walk or choice.

```mermaid
stateDiagram-v2
  [*] --> resting
  resting --> going: the walker covers ground
  going --> resting: stopped, and the pace, the turn, the lean and the feet have settled
  going --> air: off the ground for more than 0.06 s
  resting --> air: jump
  resting --> fidget: Screech, after 15 to 20 s
  fidget --> resting: 3.4 s
  fidget --> going: the walker covers ground
  going --> wobble: Screech, stopped from a run
  wobble --> resting: 1.15 s
  wobble --> going: the walker covers ground
  air --> landing: on the ground again after more than 0.3 s
  air --> glide: jump pressed again
  glide --> air: jump pressed again, a wall or the end of the model
  glide --> landing: on the ground
  air --> going: on the ground again sooner
  landing --> going: moving, 0.45 s
  landing --> resting: standing, 0.85 s
```

**The glide** (`viewer/wings-math.js`, `spread`, `fold` and `walk` in `viewer/player.js`): `wings.on` from a press of jump in the air, in third person with a character loaded, until `fold`.

- **Fold:** another press, a step that gets less than 0.35 of its way (a wall), no ground below (the end of the model), the ground, first person, a teleport, `stop` or follow me. Each sends `glide` `{ on: false }` once.
- **`wings.used`** holds from the first opening until the ground (`landed`): the opening beat comes once, and a fall after a glide does not drift off the model.
- **The pose** (`viewer/avatar.js`): `soar` eases to 1 in about 0.3 s as the wings open and back as they close; `flare` to 1 while a glider sinks and is less than 0.7 m over the ground; `wingbeat` counts the beats.
- **The view:** `hands` counts 1 s from the visitor's last turn of the view; at 0 `yaw` eases to the glider's heading. Never with reduced motion.

**In flight** (mode `fly`, `soars` in `viewer/player.js`) the character of third person flies 5.2 m ahead of the camera on open wings. It keeps its pose from 3 s after the last movement, so that a still view draws nothing. A flight stays 1.6 m over the land, and its character too (`holdOverGround`, `app.js`); buildings and roofs do not stop it.

**The camera of third person** (`place` in `viewer/player.js`): `sideFree` tells whether the seat over the shoulder is clear; when it is not, the seat moves behind the head (`side` eases to 0), and `open` is the share of the way back that is clear: smaller within about 0.2 s, larger over about a second, and its pace never jumps. While the walker moves, `soon` is the share that will be clear in 0.3 s, asked for 20 times a second, and `open` eases down to it before the wall is there. It looks again when the walker or the view moves, and four times a second at rest.

**The landing rule** (`viewer/landing.js`, `spot`; its pure part in `viewer/landing-math.js`): one rule for every way to arrive on foot: a press on the small map (`go`), a search (`app.standBefore`), a view from above (`app.setMode`), follow me (`aim`) and a link that a walker cannot stand in. In this order:
  1. A place that someone chose (a press on the map and a phone's position are none). One from the search that stands on a street (`foot`, `viewer/search.json`): on the sidewalk before it (`before`), when more than a wall is seen from there. A building that someone chose with a known front: before it (`doorway`, docs/areas/places.md); else, on the campus, 8 m before its entrance, facing the door (`approach`, `viewer/route-math.js`). Who comes off a train for a building (`app.arriveAt`, `arrival`) stands 7 to 18 m from that door, in the open and with it in sight (`backFrom`), where there is such a spot, and not under the arcade before it.
  2. A room one can go into, a parking deck's top (`isDeck` on `world.topAt`) and a bridge: right there. The small map and follow me first ask `standY` (`viewer/rooms-math.js`): in a building with an interior the walker's own height when it already stands in that building, else its ground floor; on a stair or lift core there the top.
  3. Open ground: right there, unless it is shut in (`shutIn`: steps of 1 m over walkable ground lead nowhere 25 m away).
  4. A building without rooms, or a spot that is shut in: the nearest spot on a walking path before it (`walksNear`, within 45 m, on the paths of the place that is shown; no stairs, no crossing; from a street's middle on to its edge), with no other building between where there is such a spot (`first`), not under an awning or a porch, looking at the building where 6.5 m lie between, else along its front (`glance`, up to 72 degrees to a side and 5 m along it, and past its end only where nothing else is free; before an address 3.3 m are enough), so that the picture on a phone holds more than a wall. The search goes in pieces of 10 ms (`inPieces`), so that the page draws and hears the visitor meanwhile; the walker is moved when it is done. A spot with a wall within 3.5 m (`SEE_M`) in every such direction is passed over. So is ground more than 2 m over the floor of the place that someone chose (`storey`): a station in a cutting is looked at from its platform, not from the street over it.
  5. With no such path: the nearest open ground that is not shut in, within 60 m, then a path within 90 m, then the nearest open ground at all.

  When a square of Bloomfield comes in under a walker (`app.settle`), the walker stays where `landing.stands` holds, a porch or a platform too, and else goes where the rule says.

  The paths of the campus (`viewer/paths.json`) or Bloomfield (`viewer/paths-bloomfield.json`) are fetched with the first walk (`app.route.loadGraph`), one file of 51 KB (`bring`: at most 4 s of waiting); the move waits for them as for its tiles (`busy`, and a newer move or a change of place ends it), and goes on without them when they do not come. The tiles of a far spot are not in when it is pressed, so `player.teleport` takes the rule (`outside`) and asks it once they are. A roof is known by `roofed`: a walkable surface more than `ROOFED_M`, 2.5 m, over the lowest, or a top surface of a roof's material, such as a porch's (`world.groundsAt`, which counts the land of Bloomfield below its buildings). The small map's marker shows where the walker stands, not the spot that was pressed. The lowest surface is not a safe default: under Sprague Library it is a void 2.9 m below the ground floor, and in a building with no interior it is inside a closed shell.

**Unstick** (`viewer/unstick-math.js`, fed by `walk` in `viewer/player.js`): nobody is held by the model. A step refused at a closed building's outline counts as blocked, like a wall. While grounded the walker keeps the spots where they stood, 1 m apart (the newest 24). A teleport clears them.

- **Wedged:** who pushes 2 s within 0.25 m goes back to the newest kept spot on this level, 1.5 m or more away.
- **In a pocket:** who has pushed for 4 s within 3 m, or is wedged with no such spot, has the ways out looked at (`createWays`): steps of the walker's own kind, 2 ms of them in a frame, doors that open for a walker counted as open. They come 6 m away, and nothing happens; or they end before that, and the walker goes to the newest kept spot outside, on any level; with none, to open ground within 12 m (`goesOn`: not in a closed building, not on the track, and under a roof or a bridge only on a public way); with none, to the start.

**Out of a prop** (`createBoxes` in `viewer/props-math.js`, `outOfProp` in `viewer/player.js`): no walker stands in the box of a parked car, a hedge or another solid prop of a town. A step that would end in one is refused, and so is a step in the air that would pass under a roof the feet are not over. A walker who is in one all the same (a link or a trip put them there, or the square came in round them) goes to the nearest free ground at the next frame: on the same level, with no wall there, and no wall or other prop on the way. With no such ground within 6 m, they stand on the prop. Event `player:unstuck`. Who is in a trunk leaves it in the same way; with no free ground round it they stay, and the unstick rules above hold.
```mermaid
stateDiagram-v2
  [*] --> free
  free --> pushing: grounded, the move stick or keys held
  pushing --> free: moved more than 0.25 m from where the push began (the push starts again from there), or let go, or in the air
  pushing --> back: 2 s pushing within 0.25 m
  back --> free: set on the newest kept spot 1.5 m or more away and within 1 m of its height, and emits player:unstuck
  pushing --> looking: 2 s pushing within 0.25 m and no such spot, or 4 s of pushing within 3 m
  looking --> free: a way leads 6 m off
  looking --> out: no way does, and the walker is still there
  out --> free: set on a kept spot outside the pocket, on open ground near by, or at the start, and emits player:unstuck
```

**In flight (#119 and PR #140, a4k-ceopt; door leaves from the export, a4k-cebldg):** entrance doors that open for the walker in walk mode.
