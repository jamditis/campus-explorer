# Frame loop

## Frame loop

`createTicker` (`viewer/pace.js`) calls `run` in `app.js` in each animation frame that is due. Each run emits `frame`, steps the orbit controls or the player, clamps the view to the flight limit, holds the orbit camera over the ground (below) and eases the field of view. It draws only when one of these holds:

- **changed:** the picture has moved by more than 0.05 pixel since the last one (`cameraChanged`; `pictureShift` in `viewer/glide-math.js` measures it at the middle and the corners), or the lens has changed. A slow drift adds up until it shows. In the film and with `?capture` a fiftieth of that counts: light and trains go on in those frames. Emits `camera`.
- **settle:** once after each movement, 250 ms after its last step: one full-resolution frame with fresh culling. With `?capture` at the first still frame.
- **dirty:** a countdown set to at least 2 by `app.invalidate()` (`app.js:54-57`, `app.js:64`); each draw takes one off. `app.redraw()` (a moving train, the weather, a tower's flashing lamps) sets it to 1, without the forced cull.

```mermaid
stateDiagram-v2
  idle --> moving: camera changed
  moving --> moving: camera changed (draw)
  moving --> settle: still for 250 ms
  settle --> idle: one sharp draw
  idle --> dirty: invalidate()
  dirty --> idle: two draws
  idle --> lazy: invalidate(true) on a slow GPU
  lazy --> dirty: lazyAt reached, or any draw
  idle --> asleep: still for 15 s
  asleep --> idle: input, invalidate(), redraw(), a flight
```

- **Over the ground** (`holdOverGround`, `floorPose` in `viewer/pose-math.js`): in orbit, unless the film or the ride holds the view, the camera stays 1.5 m or more over the ground under it and the target does not go under it, whether a drag, a pan, a zoom, a mode change, a move or a link put them there. The ground is told by the land's sheets (`landIn` in `viewer/ground-math.js`): on the campus every walkable surface but what was built (`BUILT`: the scripted builds except their ground, the far houses and the props' solid boxes, by their names) and bark; in a town only its ground meshes (`TOWN_LAND`), so a roof, a floor or the foot of a wall is not taken for it, and a deck or a bridge 3 m or more over the camera does not count. Where a spot has no land surface, a town takes its lowest surface (the net of land heights is among them); elsewhere a surface more than 3 m over the camera is a roof and moves nothing. Where the full tiles are not in, the last detail level tells (`roughGroundAt`); when it stands more than 3 m over the camera, the lowest of it there and 30 m to four sides counts, so a building does not pass for the land. A camera too low tilts up round the target at its own distance; only a wall of ground higher than that distance lifts it straight up. It looks again only when the pose has moved, or a tile or a level came or went, or the place changed.
- **Rate:** an even share of the screen's refreshes, in every mode. The refresh is measured from the gaps between animation frames all the time, because a phone changes it by itself. `ratesOf`: 60, 30 on a 60 Hz screen; 60, 40, 30 at 120 Hz; 72, 48, 36, 29 at 144 Hz; 90, 45, 30 at 90 Hz (60 pictures on 90 refreshes would stand 11 and 22 ms in turn). The first is the rule, the others are for a device that cannot hold it. Whether a frame is due goes by its time, not by a count.
- **Glide:** what a drag passes on in one frame depends on the frame's time (`glideShare`), so it runs out in the same way at every rate. It ends when the picture moves by less than 4 pixels a second (`GLIDE_END`). A flight ends under 0.05 m/s and a walk under 0.01 m/s, with nothing pushed (`viewer/player.js`).
- **Sleep:** 15 s after the last movement and the last tile the loop runs about 15 times a second instead of in every frame, until something asks. It cannot stop altogether: trains, clouds, lamps, the clock's sun, the live weather, the walking directions and a gamepad on foot look at the clock or the device in `frame`, and the labels look for their roofs there, a few in each run (this is what the 15 s are for). It does not sleep while the film, the tour or follow me has the view, the view is covered or `?capture` is set, nor while something asks for two pictures a second or more.
- **Lazy redraw:** `invalidate(true)` is for what came with a tile and can wait a moment: the tile, a detail level that changes what is drawn (`viewer/world.js`, `viewer/levels.js`), a surface's picture, the maps of the lamps' light and of what lies under a roof (`look.js` `onChange(true)`). It draws one picture, not two, and puts it off to `lazyAt` when the smoothed frame time is over the slow threshold (`SLOW_FRAME_MS`): on a slow device pictures and loading share one processor. Any draw clears it.
- **Idle:** `app.isIdle()` is true 400 ms after the last camera change (`app.js:60`). Collision warm-up waits for it.
- **Small map** (`viewer/hud.js`, `viewer/map-draw.js`): for each place none, on its way, ready or failed. The first drawing of a map that shows asks for `map-draw.js` and the place's lines (`mapOf`); until they are in, the circle has the ground's colour and the arrow. A file that failed is asked for again after 10 s, with the next change of the view. The map is drawn again at most every 30 ms while the view moves, and when the sun, the places, the place or the route change; a map that does not show draws nothing. A walker's street and building are looked up again every 2 m.
- **In place of the world:** while `app.instead` is set (`viewer/card-held.js`), the loop calls it where it would draw the world. Everything else of the loop goes on.
- **Who calls `invalidate`:** texture arrival and interior setup (`look.js`), sun and time (`app.js:120`), resize (`app.js:128`), mode and view (`app.js:203`, `app.js:218`), what the scenery changes without a camera move (`viewer/scenery.js`: trees that go over to their cards, grass tufts laid, detail levels changed), evictions (`viewer/world.js`), teleport (`viewer/player.js:141`), the weather (a choice, `hold`, `step`, and when what falls has loaded: `viewer/weather.js`).
- **Shadow map:** redrawn only on a draw after `shadowDirty` was set (`look.js` `update`): by the sun (in the film's time lapse four times a second, `LAPSE_MS`), the weather (its key light turns overhead or back, the trees lose or regain their leaves), the quality level, a restored WebGL context, `app.refreshView()`, `invalidateShadows()` (doors, trains, a visible walking avatar, trees that have grown), a tile or a detail level that came into the box or left it (`mapChanged()`, then `standing` compares what is in the scene with what was), the rooms of a building that one enters, or the shadow box moving. `shadowLate` is set by what changes the map a little: culling that hid or showed something larger than 1.5 m, a tree that goes over between meshes and card (`throwsLater`), one detail level in the place of another or of the full tiles (`mapChanged(true)`), something new directly in the scene; it turns into `shadowDirty` when the view rests (`atRest`, `viewer/shadow-math.js`: the picture that a stop draws counts), or 4 s after the last map (`LATE_MS`). Neither a turn nor time alone redraws it.
- **Shadow box** (`viewer/shadow-math.js` `shadowBox`): round the orbit target, the walker, or in flight the ground ahead (`look.setShadowGround`, from a ray down four times a second in `viewer/scenery.js`; null in the other modes). It stays while the view is within its slack (1/16 of its half-width in orbit, 1/8 on foot, 1/4 in flight), else it moves by whole points of the map to a place ahead on the way; it changes size in steps of 1.25, and shrinks only when it is more than a step too large. In a time lapse it stands as the last map was drawn.
- **Nothing draws forever on its own.** One rule says when the weather, the red lamps, the glint of a card and the machine in a room rest (`atRest` in `viewer/pace.js`, asked as `app.rests()`): with reduced motion, with a low battery, and 2 minutes after the last input or move of the view (45 s on lite), the film and the tour excepted. Water asks for frames while its waves are seen, as the flags do (see "Water"); a train asks for frames only while it is in view and moves (see "Trains"); weather that moves asks for them until that rule says rest, a drying or melting ground for 2 a second until it is done (see "Weather"); the clock's sun asks for one a minute; a tower's red lamps ask for one at each step of a flash, 4 a second, while a flashing one is on the screen, until that rule says rest (see "Obstruction lamps"); the tour circles only while it holds at a stop; the film moves the camera only while a shot plays, stops at the end of its programme once 20 minutes have gone, and waits for input before it starts by itself again.

**Governor** (`createGovernor` in `viewer/pace.js`, pure): which step of the resolution (1, 0.85, 0.7, 0.5; the last only at the slowest rate) and which rate a moving picture gets. It judges 30 frames at a time, or what a second brings, by the share that came later than their target; frames with a new tile in them, and the first two after a change, do not count. A quarter of them late, twice in a row, is too much for a rate, half of them at once. Fewer, but more than one of twenty over 120 frames, are hitches: the loop's own work brings some (the trees and shadows follow the view four times a second). One lower step of the resolution is tried for them (`ease`) and stays when it takes half of them away; the rate never goes down for them.

```mermaid
stateDiagram-v2
  watch --> trial: too many late frames, a lower resolution
  trial --> watch: it holds, and stays
  trial --> trial: not enough yet, the next lower step
  trial --> watch: no step made the frames an eighth shorter, full resolution again and a slower rate
  watch --> ease: hitches, one lower step
  ease --> watch: half of them went and the step stays, or back and none of this for 30 s
  watch --> probe: 5 s that held, one step sharper or one rate faster (10 s)
  probe --> watch: it holds, or back to what held
```

- **No swinging:** each probe that fails doubles the wait for the next, up to 40 s of movement (80 s for a rate); 20 s without trouble put it back to 5 s, and so does another mode. A resolution that did not help is not tried for 30 s of movement, then 60, up to 5 minutes. A new quality level starts anew, and so does the end of loading: frames between arriving tiles say little about the device.
- **Over 80 pictures a second** (a 90 Hz phone) the rate gives way before the resolution.
- **The drawing surface** is made anew (`look.js` `applyScale`) 200 ms into a movement and at its settle frame, and only while the step is under 1. A shorter touch, and the glide after it, keep the full resolution. A still picture always has it. `app.look.render()` without a share draws at full resolution at once (the film's still, a photo, the tests).

**Tree sway:** `look.swaying` is true in a storm and while the film plays (`weather-math.js` `treeWind`), never under reduced motion. In a storm the loop then redraws a still view 14 times a second (8 on lite) until 2 minutes after the last input, a hidden tab, a stopped weather or a low battery (`app.swayIdle`). In all other weather the trees ask for nothing.

**Flags:** a flag that is seen to wave (`viewer/flags.js` `rate`: in the view, 8 pixels or longer, nothing solid before it) asks a still view for 8, 15 or 24 pictures a second in any weather, and stops with the trees' sway; on lite 45 s after the last input. Reduced motion: none, the flags stand in the mean wind. The wind (`weather.js` `wind`) goes from one weather's to the next with the change (`blow`, `puff`, `veer`); a new report of the airport is such a change, of 6 s.

**Water:** two states of its waves (`viewer/water.js`): level until the worker has made the square of waves, then moving on the sway clock with the wind of the weather. The direction of the waves changes when the wind has turned more than 0.6 radians. Water in the view, with a metre of it 2 pixels or wider and no building before it, asks a still view for 24 pictures a second (15 on lite) until 2 minutes after the last input (45 s on lite). Reduced motion: none, the waves stand.

## Faults

The events of the page (`app.on`, `app.emit`, `viewer/events.js`) run each listener by itself. What a listener throws goes to the console, once for each listener and message. The listeners after it run, and the picture is drawn.
