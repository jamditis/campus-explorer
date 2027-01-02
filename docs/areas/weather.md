# Time, light and weather

## Time, sun and panels

- **Focus** (`viaKeys`, `viewer/ui.js`; the class `by-tab` on `html`): two states, pointer and Tab. Tab, or a key other than a movement key on a button of the menu, turns Tab on; a pointer press, or a movement key on foot or in flight while a button, a link, a checkbox or a slider (only W, A, S and D there) has the focus, turns pointer on. With pointer on, a control gives the focus back to the view after a click, after a choice from a list and when a dialog closes, so Space jumps and presses nothing. With Tab on, a control keeps the focus and shows its ring (`--ring`, `style.css`). A text field always shows its frame. The view, a dialog, the welcome card and the loading text never have a ring. A press that a screen reader makes has no pointer before it, and leaves the focus where it is. The buttons of a card in the hand keep the focus in both states.
- **Time:** `app.time = { date, preset, live }`, in one of three states. `live`: the time it is in Montclair now, a step a minute (`viewer/clock.js`, on `frame`); the campus opens so. Chosen: a moment that stands still, from the bar for sun and weather, `[` and `]` or a share link. `preset`: the default afternoon (See it by day on the welcome card, or opening with `?live=0`). Now goes back to `live`. In the film each row stands at its own light, a time lapse steps it every frame (`step`), and the time is put back when the film stops (`app.putTime`: `live` is then the time it is, not the time it was). `app.setTime` emits `sun` and invalidates; the night sky, haze and lights follow the sun in `look.js`, and the hands of the tower clocks follow `app.time` (`viewer/clocks.js`, also when their tile arrives).
- **Sky light:** `scene.environment` is baked from the environment sky (`look.js` `bakeEnvironment`, which also reads the haze colours) when the sun moves more than 0.03 rad (0.012 rad while it stands between 13 degrees under the horizon and 3 over it), when the moon brightens the night sky, while the weather changes (in steps of a third of the cover, of the white ground or of the cloud's own light, `skyOf`, at most every 0.9 s, once at the end of the change and once half a second after the ground, or an eye that climbs through the fog, has come to rest), and when the browser restores a lost WebGL context, which empties every render target. While a film shot runs a time lapse (`setLapse`, set behind the still, over with the next shot or the film) a bake reads no haze: its colours were read at 25 moments before the shot, and every frame mixes between two of them. A lost context shows the out-of-memory message (`viewer/ui.js`); a restore hides it again.
- **Night lights:** two states, off and on, set by `setSun` from `night` (on above 0.02: the sun under the horizon). The lights of the scene are the same in both (one key light, one sky light), so nothing compiles at dusk: the key light turns from the sun to the light of the night while its strength is 0 (`keyDirection`, `viewer/weather-math.js`), and the lamps' light is a map whose strength is 0 by day (`LAMPS`, `look.js`). While on, `placePools` paints the map again (`paintLampMap`) when the point looked at has moved an eighth of it, when the eye rises or sinks past the height that doubles its width, and when a tile brings or takes lamps (`showLamps`, at most twice a second); `update` passes the orbit target or the camera every drawn frame, and only a move of 2 m is looked at. The same call hands the nearest lamps to the falling rain and snow. The skyline (`viewer/skyline.js`) comes on with the town's windows (`skyline.light`, from the sun 2 degrees up); its red lights pulse on the sway clock (`setSway`), so they hold still whenever no frame is drawn.
- **Evening under clouds** (`lightLamps`, `look.js`): the lamps and the lit windows go by `duskAt(weather, sun)` (`viewer/weather-math.js`), so they follow from the sun and from each weather change, and no state of their own is kept.
- **Light of the shop windows** (`shops`, `mapLights`, `look.js`): each shop is open or closed by its dice and the share of lit rooms (`shines`, `viewer/shine-math.js`; `litShare` in steps of 1/40). The lamp map is painted again when that step changes, when a tile with shops comes in and when one leaves memory.
- **Obstruction lamps** (the red lamps of the TV tower: `viewer/beacons.js`, `flashing`, `flashAt` and `beaconsUp` in `viewer/lamp-math.js`): off, steady or flashing. How far they are on follows from the sun and the weather shown (`applyLight`, `look.js`), so it changes with either; the clock runs on `frame`.
- **Traffic lights** (`viewer/signals.js`): off or steady, with the obstruction lamps (`beaconsUp`). Which lenses there are follows from the squares that are shown (`visit`, `viewer/props.js`); no light changes from red to green.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> flashing: the campus lamps come on, or by day rain, storm, snow or fog
  off --> steady: the same, while they rest
  flashing --> off: day, in clear, cloudy or overcast weather
  flashing --> steady: reduced motion, a low battery, the weather's clock held for a still, or 2 minutes after the last input or move of the view (45 s on lite; not in the film or the tour)
  steady --> flashing: none of these any more
  steady --> off: day, in clear, cloudy or overcast weather
```

  In `flashing` the top and the middle lamps go on and off together every 2 s (`FLASH_S`) in 8 steps; the others burn. Each step asks for one frame (`app.redraw`) when a flashing lamp is inside the camera's view, whether or not a building hides it; otherwise for none, and the next frame drawn for another reason shows the step of that moment. When a slow GPU turns the frame down it is asked for again on the next tick. In `steady` and `off` nothing is asked for: `steady` takes one frame to light the flashing lamps in full.
- **Info and help:** the info panel (`#info`) and the help dialog keep their open state in the DOM (`hidden`, `open`). The info panel opens from "About this map" in the menu or `I`, and closes on its close button, Escape or a pointer down outside it; it holds the credits, the position readout (`viewer/hud.js` puts it in `#info-position`), the drawing stats, "Model updated" with the export date, and the estimates and privacy in a closed "Notes" section. The short credit (`#credit`) is hidden for the session on the first pointer down or wheel on the view, when the info panel opens, or five seconds after the overlay lifts (the overlay carries the same credits until then); the menu always holds one. The film's idle start waits while the overlay waits for the view. The small map shows in every mode while it is on; the Map button and the map's × are its only switches, and its on state is in localStorage `campus-map`. On foot and in flight a finger that drags 10 px from the map goes on as a touch on the view (`viewer/hud.js`), so the stick or the look starts there; a tap moves the walker. Tools load after `scene:ready`; a tool that fails to load has its button disabled.

## The bar for sun and weather

`#sky` (`viewer/sky-bar.js`; pure part `viewer/sky-bar-math.js`) holds no state of the light: it reads `app.time`, `app.weather`, `app.weatherNow` and `app.season` after each of their events, so it shows what the scene shows, whoever set it.

```mermaid
stateDiagram-v2
  [*] --> closed: each load, a link with a time or a weather too
  closed --> open: Weather in the menu (on a phone the menu closes)
  open --> drawer: the weather or the season button
  drawer --> open: the same button again (the other button changes the drawer)
  open --> closed: X, Escape, the menu's button when it hides the menu, Weather again, Back on an Android phone
  drawer --> closed: the same
```

Nothing else opens it. Closing changes nothing about the light. A film, a trip, a card in the hand and the hidden interface cover it with the rest of the page. Back works where the browser has `CloseWatcher` (Chrome on Android): the address is replaced and never pushed (`writeHash`), so the history has no step to go back to, and Safari on iPhone has no such event.

What the controls show (`lightShown`):

| The scene | Now | Season | Weather |
|---|---|---|---|
| The clock's time, the actual weather, trees by the date | on | that of today's date | the one reported |
| A chosen time or a chosen weather, or the default afternoon | off | that of the date shown | the one shown |
| Summer trees (a link with `s=1`, `?season=0`) | off | Summer | the one shown |
| Snow, or its bare trees after it, on a day with leaves (25 April to 17 November) or over summer trees | as above | Winter | the one shown |
| Snow on a day of bare trees | as above | that of the date | Snow |

What they do:

| Control | Time | Trees | Weather |
|---|---|---|---|
| Now | the clock's, and on with it | by the date | the actual one, and on with it |
| The slider, `[` and `]`, the exact time | chosen; the date stays | stay | stays |
| A season that does not show yet | that season's day (`SEASON_DAY`), same hour | by the date | stays; snow goes at once, ground and all, unless the season is winter, and the weather is then a chosen one |
| The season that shows already | stays | stay | stays (Winter that snow made, and Summer of a link with `s=1`: as the row above) |
| The exact date | that day, same hour | by the date | as for a season |
| A weather, `U` | stays | stay; snow takes the leaves | chosen |

While the slider is dragged the sun moves with `step` (the shadows and the sky light follow four times a second, the sound waits); letting go sets the same time once more in full.

## Weather

`app.weather` (`viewer/weather.js`) has two clocks: the change from one weather to the next (`changing`, 6 s unless asked otherwise) and the ground (`state.wet`, `state.white`), which outlives it. The actual weather (`by: 'live'`), the user and a link (`by: 'link'`) set it. The film sets the weathers of its rows (`by: 'film'`) and gives back what was there when it stops (`keep`: with its change and its ground), unless the user has set one since.

The campus opens following the actual weather (`viewer/weather-now.js`, `app.weatherNow`), unless the link holds a weather or the page has `?live=0`:

```mermaid
stateDiagram-v2
  [*] --> asking: the campus loads (follow)
  asking --> shown: a report under 3 hours old (cut while the loading screen is up, else a change of 6 s)
  asking --> none: no answer in 8 s, or no such report (clear sky, said in the weather drawer of the bar)
  shown --> asking: 10 minutes, with the page in front (the report stands meanwhile)
  none --> asking: 10 minutes, with the page in front
  shown --> chosen: any weather set by someone else (nobody is asked any more)
  none --> chosen: any weather set by someone else
  asking --> chosen: any weather set by someone else (a late answer is kept, not shown)
  chosen --> shown: Now, or the film stops, with a report under 10 minutes old
  chosen --> none: Now, or the film stops, under 10 minutes after a question that brought no report (clear sky at once)
  chosen --> asking: Now, or the film stops, over 10 minutes after the last question
```

```mermaid
stateDiagram-v2
  [*] --> clear
  clear --> changing: set(name)
  changing --> changing: set(another), from where it is, with no jump
  changing --> steady: the seconds are over (one last bake of the sky light)
  clear --> steady: set(name, seconds 0), or reduced motion
  steady --> changing: set(another)
  steady --> resting: 2 minutes without input (45 s on lite), the film and the tour excepted
  resting --> steady: any input
  steady --> aftermath: clear or cloudy after rain or snow
  aftermath --> clear: the ground is dry (90 s after rain; snow lies 60 s, melts 60 s, dries 72 s; one last bake of the sky light)
```

The leaves (`state.bare`, 0 to 1) follow the snow on the ground, but no faster than 4 s for all of them, and stay on until the bare trees have grown; a cut (`seconds: 0`) or a held clock takes them at once.

`hold(t)` stops both clocks at any point (stills) and `step(dt)` moves both by hand (films made frame by frame); `hold(null)` lets them run. A clear, dry campus asks for no frame.
