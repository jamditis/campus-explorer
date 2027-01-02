# Follow me, directions and navigation

## Follow me

**Follow me** (`viewer/follow.js`): in walk mode the phone's GPS and compass drive the walker.

- **State:** `course` (the course check, new on each start) and `correction` (degrees taken off the compass), `active`, `starting` (the iOS motion prompt is open), `placing` (the first teleport is waiting for tiles), `placed`, `shown` (the place, campus or Bloomfield, whose view shows where the user is, or null), `gen` (a token that every start and stop bumps), `trip` (a token of the offered trip, which a tap on the offer or the button bumps; the stop with which each trip begins leaves it), the compass's `offset` (iOS, reset on start), the last fix's `altitude` (NAVD88, `navd88`) and `altAccuracy`, and `player.guide` (`{ x, z, look, y }`, `viewer/player.js`; `y` is the level chosen by altitude, or null).
- **Events in:** the button (start or stop); `player:walks` (the visitor's own keys, touch stick or gamepad move the walker: it stops, and they walk on from there; a drag to look does not); geolocation fixes (`watchPosition`); orientation events; `mode` (leaving walk stops it); `fly` (a move to a place clears `shown` when not active and in that place); the offer (`offer`: shown while a fix of 80 m or better lies in the place that is not on screen, `otherPlace` in `viewer/follow-math.js`; its tap stops Follow me, makes the trip to the fix, puts the walker down there by the rule of the first fix, `putDown`, before the place shows, sets `shown` and starts it again, also where a cancelled or failed trip leaves the visitor on foot).
- **Effects:** while `player.guide` is set, `player.step` glides toward it with no collision, its height from the walkable ground ahead (`groundAhead` in `viewer/ground-math.js`: never a tree's branches or a roof over it); the compass (`orientHeading`: the view of the back and the screen's top edge, the iOS offset learned on the portrait view) plus declination, less the course check's `correction`, sets `player.yaw` and `player.pitch` each frame. The course check (`createCourseCheck` in `viewer/follow-math.js`, #271) reads each fix's GPS course, speed and accuracy with the compass's heading: a steady leg (walking at 0.9 m/s or more, accuracy 20 m or better, course and compass-to-course gap each within 15 degrees for 8 s and 6 fixes) is judged as it grows. Two legs within 5 minutes whose courses differ by 45 degrees or more and whose gaps agree within 10 degrees set the target to their mean gap, or back to 0 when that mean is within 8 degrees of zero; a change drops every leg so far, the open one too, so only two new legs after a turn change it again; any other leg changes nothing, so a look aside on one leg never sets or clears it. Known limit (UNVERIFIED until real readings): a phone held at the same angle to the path on both legs sets a false correction of that angle. `correction` eases toward the target over 15 s; the readout does not show it, because it is a guess. While `app.follow.private` (`active`, or `shown` is the place on screen), `viewer/ui.js` writes no view into the address bar. With `?sensors=1` (`viewer/sensorlog.js`), each start clears and each orientation event (at most ten a second) and fix adds a row of raw values (alpha, beta, gamma, `webkitCompassHeading` and its accuracy, the heading the view eases toward; the fix in model metres with the GPS course and speed); a "Sensor log on" button, shown whenever the flag is on, saves them through the share sheet or as a download, as a JSON file; the page itself sends nothing.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> starting: tap (iOS asks for motion access)
  starting --> off: tap, a step of the visitor's own (player:walks), or walk mode left (gen changed)
  starting --> waiting: prompt answered, still in walk
  off --> waiting: tap (no prompt)
  waiting --> placing: first fix in the place that is shown, accuracy 80 m or better
  waiting --> waiting: fix outside it or weak (says how far, or where / waits)
  waiting --> going: tap on the offer of the other place
  following --> going: tap on the offer of the other place
  going --> starting: the visitor stands at their own spot there (putDown), or the trip was cancelled or failed
  going --> off: tap, or walk mode left
  placing --> following: on a building with no interior or shut in (landing.aim), the walk before it, unless the spot is on a public way under a platform's roof or a bridge (landing.passes: it stays) or a walk within 8 m that passes under the roof there is nearer (walkNear), or a good altitude picks the top surface (a deck); then the level nearest a good altitude (pickLevel), else standY inside an interior, else the lowest walkable surface there with 2 m of free height
  following --> following: fix (guide.x, guide.z; guide.y the level at the walker's own point nearest the floor under a good altitude, else null: the walker's own level)
  placing --> off: tap, a step of the visitor's own or walk mode left (cancelMove of its own teleport)
  following --> off: tap, a step of the visitor's own or walk mode left
  waiting --> off: tap, a step of the visitor's own, walk mode left, or location refused
```

A late answer never starts anything: each await is followed by a `gen` check, in an offered trip by a `trip` check.

## Walking directions and navigation

**Walking directions** (`viewer/route.js`, `viewer/route-math.js`, `viewer/indoor-math.js`): `viewer/route.js` is the one owner of where the visitor wants to go (`wish`). "Directions" in the menu picks a place or a room and routes from the walker (`player.guide` when follow me is on, else `player.position`) along `viewer/paths.json` to the place's entrances (where `tools/places/known_doors.json` lists a door the model has, such as Cole Hall's north gable doors, `build_paths.py` adds the path point nearest it, within 15 m, as a mapped entrance beside the usual ones; routes end at the door, and a step-free route that cannot reach it ends at the others; walks under a building that the map does not tag as a passage come from `tools/places/known_walks.json`, and so do the walks that lead to a door the map leaves out, and the paths of the map that are gone (`closed`). Each is joined at both ends to a path point within 2 m, or to a new point set there on the nearest path; the last end of a walk marked `free_end` may stand alone, at its door. No other entrance is guessed at the points of such a walk, nor at those of a known stair (`steps`). `build_paths.py` stops with an error when any other end has no path within 2 m), never up an edge the way `viewer/paths-blocked.json` shuts it (the walker cannot follow it on the model, or it crosses planting, shut by hand as `planting`; a missing list blocks nothing; a place with no other way keeps the route over it); to a room, on through `viewer/indoor.json` to the room.

- **State:** for each place shown (the campus, Bloomfield) `graph` (the parsed path map, fetched on first use; `unblocked`: without the list of shut edges) and `loading` (its promise, dropped on failure so the next try fetches again), `indoor` and `indoorLoading` (the indoor graphs, fetched the first time a room is picked, the same way), `current` (the route on the screen, `{ route, place, stepFree, again }`, or null), `ask` (a token bumped by each request and by `hide`) and `wish` (`{ name, spot, map, stepFree, from, place, back }` or null). `map` is the place of the wish (null: the campus), `from` the spot where the walk began, `back` where the walker stood when the wish began to wait; once Follow me has run in the page, neither is kept, because either can be where the visitor is.
- **The wish** ends only by End or Clear (`clear`), a new destination (`go`) or arrival (`arrived`). Everything else makes it wait: another mode (orbit, fly, a tour's flight) and the other place (`away`) take the line and the banner off the screen (`wait`). In walk mode in its own place, and with no trip under way, it draws the way again from where the walker stands (`resume`). A place that has no such name any more ends it with a toast.
- **While it waits** on screen in its own place, out of walk mode, with no trip, tour or film, the banner is a card with "Way to" and the name, **Walk on** and × (`waiting` in the `way` event). **Walk on** goes back to `back`, else to `from`, else walks in at the start (`walkOn`). The walk button from above does the same where `back` is set. A tour that the visitor closes returns them to their walk; a tour that runs to its end leaves the view of the whole campus and the card.
- **Events in:** a picked place or room (`go`); End and Clear; `mode`, `away`, `travel`, `places`, `view`; a link with a way (`restore`). A request that was dropped while a map loaded stops at its `ask` check.
- **Starts:** from a station platform or beside the tracks, the route starts on a path of the walker's side: a path point on the other side of a railway at the walker's level (`tracksBar`, the routes of `viewer/trains.js`) is a start only when no path on this side leads there. Beside a railway with its first path more than 10 m off, the line begins at the walker. A step-free way that starts where only stairs lead on says **Starts with stairs**.
- **A room:** a walker inside the room's building (`volumeAt` in `rooms.json`, at the walker's feet) starts at the node of the room they stand in (`roomHere`) when the plan draws a door into it (a doorless room's node lies outside its walls) and the nearest node is not in that room too (the node of a hall can lie far behind the walker), else the nearest indoor node on their floor; anyone else gets the outdoor route to the entrance whose indoor walk to the room, added to the walk there, is shortest, counting only entrances cut into the model while the building has one. With no cut entrance the route ends at the entrance and the card tells the walk inside (`indoor.cut` false). A building with no indoor graph gets the route to the building (`buildingOnly`): a toast, a card note and an arrival message say it ends at the building.
- **Events out:** `route { route, place, stepFree, again }` (`route` along the walked line, `asWalked`) or `route null`; `again`: a new way for the same walk, asked by the navigation display when the walker left the old one. `way { name, waiting, ended }`: the wish or its standing changed.

```mermaid
stateDiagram-v2
  [*] --> none
  none --> loading: place picked or link with a way
  loading --> routed: map in, walk mode, route found
  loading --> noroute: no route (the card says so, and no wish is left)
  routed --> routed: another place picked
  routed --> waiting: walk mode left, or the other place
  loading --> waiting: walk mode left, or the other place
  waiting --> loading: walk mode in the place of the wish (Walk on, a tour closed, a trip back)
  waiting --> none: End
  routed --> none: End or arrival
  noroute --> none: Clear
```

**Navigation display** (`viewer/nav.js`, `viewer/nav-math.js`): follows the `route` event.

- **State:** `nav` (`{ line, turns, place, stepFree, s, seg, along, indoor, events, wall }` or null; `wall` is where along the line a wall across an outdoor route's last stretch stops the walker, null for none, undefined until looked for; `events` are the route's go-in and floor changes, each with `s` and `done`), `arrived`, `offSince` (when the walker first went off the route), `holdUntil` (no new route is looked for before this time, after none was found), `told` (the step a screen reader was last told), and `notes` (Stairs or else Steep, Step-free or how far the way goes, for the banner's last line). The banner says all of the route; the card of `viewer/route.js` comes out only to say that there is no route.
- **Each frame in walk mode:** progress along the route (`progress`, searched only up to 40 m past `s`, and on a room route only on the walker's floor), the walked part of the ribbon hidden (draw range), the arrow and the marker (`viewer/nav-marker.js`) updated, the words five times a second. More than 5 m off the way, and not with follow me, a later part of the route within 4 m counts as progress (`rejoin`), not past a floor change still to do. Within 2.5 m of the next stair or lift landing, on its floor, the walker rides it: `player.teleport` to the landing on the next floor, and out of a lift they face the way ahead. When that move succeeds, the ride is done and `s` moves past the hop; a cancelled or failed move leaves the ride to do.

```mermaid
stateDiagram-v2
  [*] --> idle
  idle --> guiding: route event with a route
  guiding --> guiding: next turn passed, went in / new route
  guiding --> riding: within 2.5 m of a stair or lift landing on its floor
  riding --> guiding: teleport to the next floor's landing done (ride done) or cancelled (ride still to do)
  guiding --> rerouting: more than 10 m off the route for 0.8 s (with follow me 20 m plus the GPS accuracy, for 3 s), not while a teleport places the walker
  rerouting --> guiding: route.go from here
  rerouting --> guiding: no route from here (the old one stays, the next look 5 s later)
  guiding --> arrived: within 10 m of the entrance (outdoors, `arrival` in `nav-math.js`, once: a mapped entrance is faced, "Entrance nearby"; a guessed one, or none, turns the walker to the building, with no note; with Follow me on, no turn; the note gives no direction or distance, so it stays true as the visitor moves), or 3 m of the room on its floor with no ride left
  guiding --> arrived: within 10 m of the last open point before a wall across the route, more than 10 m short of the entrance (looked for once within 40 m of the end, with every tile on the way in)
  arrived --> guiding: new route
  guiding --> idle: route null (End, or the wish waits)
  arrived --> idle: route null, or 12 s later
```
