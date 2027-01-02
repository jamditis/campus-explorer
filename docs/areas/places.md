# Labels, places and finds

## Labels and places

- **State** (`viewer/labels.js`): `visible` (localStorage `campus-labels`, `:35`, `:45`), `highlighted` (cleared after 6 s, `:17`, `:226`), and per label `hit`, `checks`, `found`, `nextTry`, `shown` (`:34`).
- **Anchor lookup** (`pump`, `:100-117`): a few ground lookups a frame on built collision only. A miss retries after a pause; a hit is confirmed several times before `found`. A new tile resets `nextTry` for labels not yet found (`:217`).
- **Layout** (`layout`, `:178`) runs on `camera` (`:249`) and on `frame` when something marked it dirty or a sight line, clear or blocked, is due for its recheck (`recheckAt`, `:260`). A label shows when it is in range (`inRange`, within `labelReach` of the mode: 1400 m in orbit and fly, and in orbit 1.6 times the eye's distance to what it looks at where that is more, 250 m in walk; places under 15 m in footprint radius, stations aside, within 250 m in any mode; lots within 200 m in orbit, 100 m in flight and never on foot, `viewer/labels-math.js`, `viewer/labels.js`), on screen, not a place name while the camera is inside a volume (unless highlighted), and it survives `declutter` (never under the small map). On foot, within 30 m of the footprint, the highlighted name (of the place just picked) stays in the view for its 6 s when its own place is outside it or under the interface (`heldIn`, `.lbl-held`: without its stem) (`viewer/labels-math.js:80`). Room labels also need a clear line of sight (`sightPass`); on foot, so do place names: a ray from the eye to the label point must not stop more than 5 m short of the place's footprint (`behind`, 8 rays a pass, checked again after 4 m, a change of eye height (a jump) or a new label point, and either result after 1.5 s, since collision near the walker is built while it stands and a small step can clear the edge of a wall).
- **A pick** (`app.pickPlace`, `app.js`): on foot the way there; from above or in flight the view flies to it, and a second pick of the same place, while the view is still on it, sets the visitor down before it (`app.standBefore`).
- **Places:** `app.places` is set before the `places` event. The search box and the directions' picker ask one finder (`app.finder`, `viewer/finder.js`). It looks through the names of both places (`searchPlaces`, `viewer/places.js`: also OpenStreetMap's other names, those in `ALSO`, the words in `KINDS`; rooms when the query has a digit) and through `viewer/search.json`: addresses, streets, corners ("Broad and Park") and shops (`findAny`, `viewer/find.js`). That file and `viewer/bloomfield.json` load with the first focus of either box (`load`: idle, loading, there; after a failure idle again, and the names already here are still found). Nothing typed is sent or stored. A house number that is not on the map gives the three nearest on that street; a query that finds nothing says so in one line, on screen and to a screen reader, with up to three close names (`nearPlaces`). Enter alone chooses none of these guesses. The text empties when the place changes (`away`), and each place offers the way to the other. A result of the other place takes the visitor there first (`app.goToFound`: `toBloomfield` or `toMontclair` with `stand`). What `search.json` gave is looked at from its street; on foot, or with its Walk button, the visitor stands before it on the sidewalk, facing it (`app.standBefore`, `viewer/landing.js` `before`); follow me and directions that run end there. A room of the campus found in Bloomfield opens in the room (`goToRoom`). Choosing a named place or clicking a label calls `app.goToPlace`: prioritize the tiles, emit `place`, `flyTo` with `land`. On foot, or with a result's Walk button, it is `app.walkTo`: directions, in the place that is shown. Walking on a phone (`body.walking`, at most 700 px wide, `style.css`), the search box is a magnifier button while it does not have focus; focus (a tap) opens it over the whole top bar with its results under it, and losing focus folds it back to the magnifier. No script: the states are `:focus` and `:not(:focus)`.
- **Front doors:** a building that is chosen, on the campus or in Bloomfield, and has a known front (an entrance with `out` in `viewer/paths.json` or `viewer/paths-bloomfield.json`) puts the walker a few metres before it, looking at it (`viewer/landing.js` `doorway`). The fronts come from `tools/places/known_doors.json` and `known_doors_bloomfield.json`, one for each building. A row with `front_only` moves the walker and no route: it marks the entrance of its building that lies nearest. Where a tree hides the door from the usual spots, `from` gives the spot. A campus building with no front in the lists is reached by the way to its entrance (`approach`). A town place with no outline of its own, or too wide for a sidewalk spot, has `stand` in `viewer/bloomfield.json` (`tools/town/bloomfield/names.py` `STAND`): the walker stands there, facing its middle.

## Finds

`viewer/finds.js` loads once, after the first `scene:ready` (`app.js`); if `finds.json` fails to load, it returns null. It then checks once, because a walk started from a share link may already stand at a place. The walker is at one place or none (`here`), and the module checks on `camera` and `mode` events only. Outside walk mode, while the walker is not yet placed, or during a teleport, `here` is none. While `here` is none, the check is skipped until a fast walker (8 m/s) could reach the nearest place (`nextAt`).

```mermaid
stateDiagram-v2
  [*] --> away
  away --> at: walk mode, the walker within r of a place (its moment starts)
  at --> away: walker past min(1.4 r, r + 12 m), a mode change, a teleport, or the film starts (the moment ends)
  at --> at: walker inside another place's r and past min(1.4 r, r + 12 m) of this one, or nearer that one by 0.15 radii (distance over radius)
```

Nothing is shown and nothing is kept on the device. Meeting a place starts its moment (`finds-moments.js`); leaving ends it, fading its sound out and then stopping its sources and disconnecting its nodes. A moment's loop ticks every 250 ms and makes sound only while `app.sound.state` is `playing`, through its `output`. The hawk shape lives at most 60 s, or until the walker leaves; it does not start with reduced motion or on the lite profile; a hawk call that sounds fades with its bus when the walker leaves. The art in `finds-art.js` (the totem, the rocks per 160 m square) is added once each piece's ground can be read, checked again at each `tile` event, and stays. A piece stood while a tile under it had only settled after failing (`isLoaded` but not `isReady`) is built again on the real ground when that tile comes in; each piece is a collider (`world.addSolid`), taken out while it is rebuilt so its ground is not its own top.

## Surprises

`viewer/surprises.js` starts after the finds and holds one row for each surprise (`SPOTS`: the town, the spot and a radius). It asks for the file of a surprise once, when the camera comes within that radius. No control and no text goes with them.

- **The rocks that stare** (`viewer/rock-eyes.js`, Montclair). One painted rock in each cluster has Screech's eye: `starers` takes the largest of the rocks that lie within 25 m of one another, never rock 247, which shows the coats of a photograph. Within 40 m the eye slides round the rock after the walker and looks at their head (at the camera in orbit and in flight). Within 18 m it blinks each 3 to 8 s, not with reduced motion and not while the page rests. The eyes are a joke; that students paint the rocks is true (`facts.json` `painted-rocks`).
- **The starlings of the Green** (`viewer/green-birds.js`, `birds-math.js`, Bloomfield). By day 15 of them feed on the lawn.

```mermaid
stateDiagram-v2
  [*] --> gone
  gone --> feed: day, the Green's ground is in, the camera within 150 m
  feed --> hop: a walker within 9.7 m, or 14.2 m when faster than 3.5 m/s
  hop --> feed: 4.2 s later, on another part of the lawn
  feed --> ball: Hawk or Hawkette on open wings within 48 m (event `glide`)
  ball --> feed: 40 s later, 15 come back to the lawn
  feed --> gone: night, the camera farther away, or the way back to Montclair
```

In `ball`, 185 more birds come out of the nearest crowns. `openSky` puts the ball before the visitor, 21 m off in the open; before a tree it hangs nearer and is smaller, so that the leaves do not hide it. A bird watcher in Bloomfield counted 15 starlings in 1903 and 200 the next March, on a farm (`facts.json` `starlings-fifteen`); that they feed on the Green is UNVERIFIED. They are drawn 1.7 times their real size, or nobody sees them across the lawn. With reduced motion they stand on another part of the lawn at once, without the flight.

## Arrival in Bloomfield

The visitor arrives on the west platform of Bloomfield station, south of the station house, and looks north along the platform with the station house on the right. `PLATFORM` in `tools/town/bloomfield/own.py` makes the spot, and `platform` in `viewer/bloomfield.json` holds it.

## Model date

In Bloomfield the info panel shows `modelDate` of `viewer/bloomfield.json`, which the town build writes. `viewer/away.js` sets it on the way in and clears it on the way out.
