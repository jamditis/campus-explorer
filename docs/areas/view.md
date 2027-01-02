# Camera modes and who drives the view

## Camera modes

Three navigation modes exclude each other: orbit, fly, walk. Walk has two views: first and third person.

- **State:** `app.state.mode` and `app.state.view` (`app.js:40`). `app.setMode` (`app.js:188-215`) keeps the copies in step: `controls.enabled`, the input module's own mode (`setEnabled` and `setMode`, `viewer/input.js`), `camera.near`, the visibility of the walking character, and `document.body.dataset.mode` for the page (`viewer/ui.js:84`). The field of view eases to `FOV[mode]` (`app.js:35`) each frame.
- **Events in:** buttons and keys 1, 2, 3 (`viewer/controls.js`); V and the figures switch the walk view and the character (`app.setView`, `app.wear`); any eased move (`cam.flyTo` forces orbit, `viewer/camera.js:26`); a room search result (`goToRoom`, `app.js:174-182`, flies and then enters walk); the start's Montclair (`app.walkIn`, `app.js`: glides to the spawn, then enters walk); `app.load` forces orbit (`app.js:225`); a share link (below).
- **Event out:** `mode { mode, view }` (`app.js:203`).
- **Mouse in fly and walk** (`viewer/input.js`): free, or held by the page (`locked`). A click on the view asks the browser for the mouse. While the mouse is free, a drag with the primary button turns the view; a press that moves more than `CLICK_PX` is a drag, and the click that ends it neither takes the mouse nor picks a card. A refusal counts for one request: Chrome refuses with a `SecurityError` for a moment after Escape. The click stays wanted while the browser counts it as the visitor's act (`navigator.userActivation.isActive`), and each move of the mouse over the view asks again until then. Another press, a key that does not steer, blur or a change of mode takes the wish back. Escape, a card, the search, the route panel and a trip free the mouse.
- **Touch buttons** (Jump, or Up and Down, and the stick; `refreshTouchUi`, `viewer/input.js`): they show in walk and fly while touch is the last way of steering (`kind`). A touch on the view brings them, also one in orbit for the walk that follows. A key that steers, a press of the mouse on the view, the taken mouse when it moves, or a gamepad hides them. The events that a browser sends after a touch do not count as a mouse.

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

**Leaving for orbit** (`app.js:192-196`): the orbit target goes where the view points (a ray on built collision, else 60 m ahead), so the view does not jump.

**Eased moves and landing** (`viewer/camera.js`): one move at a time, from `flyTo` (`viewer/camera.js:29`) to arrival, and with `land: true` (moves to a place) on through the landing step: wait until the tiles under the target and the camera are in (`world.isLoaded`), build collision there, then apply `landPose` (`landing`, `viewer/camera.js:48`). `seq` names the current move through both steps (`viewer/camera.js:11`). `stop` bumps it and ends the eased step, so any of these ends the move at whatever step it is in: pointer, wheel and touch on the canvas (through the view owner, `app.view.input`, `app.js:98`), a newer `flyTo`, a change of view owner, `cam.cancel` (`app.cancelFly`, and `app.setMode` on every mode change, `app.js:187`). `app.flyTo` reports the move to the view owner and emits `fly { by }` first (`app.js:85-89`). The move resolves `true` when it has arrived (and landed) and `false` when it was stopped, so a caller that awaits it (the tour) goes on only after the landing.

**Share links** (`viewer/permalink.js`, `viewer/ui.js`, `app.openView`): the hash holds the place (`p=bloomfield`; absent: the campus), mode, camera, target, time, weather (`w`), labels and summer trees (`s=1`; absent: as this visitor has them; `?season=` goes over it). Its time and its trees are set before the campus loads (`applyDay`), so that the first trees are those of its day; the whole of it is applied on `scene:ready`, except its pose and mode when the user already left orbit or a tool owns the view (a phone user who tapped Walk and then My location while the campus loaded keeps that; its time, weather and labels still apply, and the overview jump is skipped the same way), and on `hashchange` (a link put in the address, Back, Forward); a fly or walk link sets the pose and then calls `setMode` (`app.goToView`). `app.openView` goes to the link's place first when another is shown (`app.toBloomfield({ at, stand })`, `app.toMontclair(undefined, stand, at)`; `stand` puts the visitor at the view): the visitor arrives at the link's view, under the cover. After a train a view from above (`orbit`, `fly`) is not where its doors open: the visitor arrives on the platform, and the eye rises from there to the view. A page that opens with such a link has no train and opens on the view. A link with `m=orbit` or `m=fly` and no spot shows all of its place from above. It waits for a trip under way, and of several links the last counts. A page opened with a link to Bloomfield loads nothing of the campus but its list of files; it loads the campus and shows the overview when the town does not come, and the way back ends at the station as for everyone. The hash is written 700 ms after the last camera, sun, weather, mode or labels change, in both places, and after a trip (`travel`), not during one. While Follow me's position shows, or a film or the ride's cutscene plays, there is no view to link, and the address holds the place and the way alone, if there is one. K and Share write it at once, copy it and say "Link copied". A link just put in the address ends a write that waits, and until its `hashchange` event has come nothing is written over it (`held`: the address as the page last wrote or read it). The walk view (first or third) is not in the link. While a way is wished for (`viewer/route.js`), the hash also holds it (`to`, `at`, `f`, `sf`; [the keys](../viewer/directions.md#links-to-a-way)), and a link with a way draws it (`app.route.restore`), from its start unless the tab itself was reloaded. At the opening view with no way (`app.arrivalPose`, in the time and weather the campus opens with) the address holds no view, so a reload opens with the choice; Share writes it in the link all the same. Time and weather are in the link only when someone chose them (`lightFor`); a link without them opens as it is in Montclair then (`lightIn`).

**Button names** (`viewer/tips.js`, started by `app.js` after `createUI`): an icon button (a picture, or one or two symbols for text such as the map's ×, and about as wide as it is tall, `iconOnly` `:18`) gets its name as a `title` the first time a mouse is over it. On touch, `pointerdown` on one starts a 450 ms hold (`HOLD_MS`, `:39`); a move of 10 px, the finger lifting or a cancel ends it with no bubble. A hold that lasts shows the name in a bubble under the button, or over it where the screen ends first, and the holding finger's next click on that button is swallowed, so the tap that ends the hold does not press it (`:52`); another finger's click goes through and leaves the swallow waiting. Only the finger that started the hold moves it: another finger's down, move, up or cancel leaves it alone, while a mouse or pen `pointerdown` ends it, so its own click goes through. After the hold, the next `pointerdown`, the holding finger's cancel or a key press clears the swallow, so a hold that sent no click never eats a later tap.

## View owner: tour, film, follow me

One module at a time drives the view: `app.view.owner` (`viewer/view-owner.js`, `app.js:95`) is null (the user), `'tour'`, `'film'`, `'follow'` or `'ride'`. Each registers once with `app.view.define(name, { stop, mode, userDriven })`: how it ends when another takes the view, and the navigation mode it runs in (`'orbit'` for tour, film and ride; `'walk'` for follow me). No module stops another by name: the exclusion is this one state.

- **take(name, reason)** (`viewer/view-owner.js:25`): sets the owner, stops any eased move and its landing (`cam.cancel`), then calls the old owner's `stop(reason, next)`. While that stop runs, the moves and mode switches it makes are its own and do not take the view from the new owner (`handing`). Emits `view { owner, previous, reason }`.
- **release(name)** (`:42`): the owner ends by itself; the view goes back to the user. A no-op for a module that does not own the view.
- **moved(by)** (`:50`): every `app.flyTo` and `app.cancelFly` reports who asked (`app.js:86`, `:100`). A move the owner did not ask for (search, a label, the map, a share link, the overview) gives the view to the user, except from follow me (`userDriven`); a move to a place still ends follow me, because it switches to orbit.
- **input()** (`:56`): pointer, wheel and touch on the canvas (`app.js:98`). Any move and landing stop; the user takes the view, except from follow me (`userDriven`: the user drags to look while it runs). The film, ended by input, gives back the user's pose, mode, lens, time, weather and trains.
- **mode(next)** (`:62`): `app.setMode` reports first (`app.js:186`). A switch to a mode the owner does not run in gives the view to the user.

```mermaid
stateDiagram-v2
  [*] --> user
  user --> tour: G / button / ?tour (take)
  user --> film: N / button / idle 30 s (take)
  user --> follow: My location in the menu (take)
  tour --> film: take (the tour stops)
  film --> tour: take (the film stops, keeps the view)
  tour --> follow: take
  follow --> film: take
  tour --> user: release (input, Esc, last stop) / a move by another / a mode switch
  film --> user: release (input, stop, limit) / a move by another / a mode switch
  follow --> user: release (tap, a step of the visitor's own) / a move by another / leaving walk mode
```

Every owner can take the view from every other; the diagram shows a few of the pairs.

| Owner | Takes the view | Ends by itself (release) | Ended by `take` |
|---|---|---|---|
| Tour (`viewer/tour.js`) | `start`, then orbit | Esc or a movement key (`onKey`); input on the view (`app.view.input`); an interrupted flight; a change of place (`away`); after the last stop, at the overview of the same place (`finish`) | stops where it is |
| Film (`viewer/cinema.js`) | `start`, before it waits for a walker to land | any pointer press, wheel, touch or key but N; a pointer move past 12 px after 2 s; a gamepad (`onFrame`); N or the button; a hidden tab; the end of a programme past the 20 minute limit (`run`). It gives back the pose, mode, lens, time, weather and trains | input: gives back all of it; another owner, a move or a mode switch: all but the pose and mode, the view stays with the new owner (`keepView`) |
| Follow me (`viewer/follow.js`) | `start` (`:114`), in walk mode | the button (`stop`, `:133`); a movement key, the touch stick or a gamepad's stick (`player:walks`) | stops following; the user dragging to look leaves it running (`:159`) |

The buttons and keys only start or stop their own tool (`viewer/ui.js:238`). The route and its guidance draw the walking directions and do not move the camera; they belong to walk mode (`viewer/route.js` clears on leaving it). The film's idle start waits while anyone owns the view (`idleBlock`, facts from `viewer/ui.js:271`).
