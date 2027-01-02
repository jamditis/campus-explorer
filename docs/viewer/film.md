# Film mode

## Film

`viewer/cinema.js` (Film, key N) is an idle screensaver: a slow camera over the campus, the city behind it and the railway,
in the light of a real sunset or sunrise and in its own weather. It starts from the Film button or N, from a link with
`?film=<programme>`, and by itself after 30 seconds with no input (`IDLE_SECONDS`). Any pointer press or move, key, touch or
wheel stops it and gives back the pose, the navigation mode (fly looks from the old camera; walk stands where the walker
stood), the lens, the time, the weather and the trains. A pointer move counts past 12 px, and not in the first 2 s after a
start (the hand leaving the button). The film is a view owner (see "View owner"): starting it stops the tour or
follow me; the tour or follow me starting, a move another module asks for, or a mode switch stops it where the view
then is, giving back all but the pose and the mode.

**Shots are data.** `SHOTS` in `viewer/film-shots.js` holds the film's own 69 shots in Montclair, each chosen from renders: keys for the
camera and for the point it looks at, its seconds, its lens in degrees (or `hold`, a dolly zoom: the subject keeps its size
while the city grows behind it), its light in minutes from sunrise or sunset, and what else it needs. The file's head
explains every field. `shotPose` (`viewer/shot-math.js`) turns a shot and a time into a pose: centripetal splines walked by
their length, an eased speed that never falls to nothing under a cross-fade, no roll. The teaser (`tools/teaser/path.mjs`)
uses the same splines. A shot with `fly` has someone in it (`viewer/flier.js`): the character that the visitor walks as flies along its keys on open wings, and the
camera looks at them from one side and comes round behind them (`chase`). Each place has one such shot, `wings` and `townwings`, in clear evening light. A film draws it like any other, and a film that
starts while the visitor is on open wings is an `evening` and begins with it. When the file of the character does not come, the shot is skipped. A lens is given for a 16:9 screen; `lensFor` gives a narrower screen part of the lost width back.

**One film, a record for each place.** All that differs between Montclair and Bloomfield stands in one record (`MONTCLAIR` in `viewer/film-shots.js`, `BLOOMFIELD` in `viewer/film-bloomfield.js`): the
shots, the programmes, the middle that a film does not stay in, the train (its stop, and what the caption says of it), which places of the map a shot may be made about, and whether there are rooms. The planner and the
player read it and hold no name of a place. Another place needs a record and a row in `PLACES` (`viewer/cinema.js`). `trains.weekday()` gives the trains of an ordinary weekday of the place that is shown.

**In Bloomfield** the film has 16 shots: the town and the church tower with New York behind them, one train in two shots, streets, the Green, details. Its subjects are public places and streets. The map marks a hall where students live as
a building of the college, like one with classrooms, so a shot is made only about a place whose name says what it is (`PUBLIC`: church, library, school). Its programmes are `evening`, `front` and `winter`. Each of the 16 can come in `evening`, on a phone too. A film shows 8 to 12 of them. After rain or snow the
mist hides the plain before New York, so the four shots with the city stay out of `front` and `winter`. The film starts there
from the menu, the key or a link, `?film=evening#p=bloomfield`. It does not start by itself after 30 seconds. Its file comes when a film starts there.

**A screen reader** hears that the film plays and that any key stops it, the name of each shot, and that the film has stopped (`viewer/ui.js`). The focus then goes back to the control that had it.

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
if it needs particular ones (`air`). Then write its name into `tools/viewer-test/poses/film.json` (`film-bloomfield.json` for the town), look at its pictures, and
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

**Shots made from the campus data.** Some shots are made while the film runs (`made` in `viewer/film-plan.js`), so new buildings
and interiors in the data get shots with no code change. None goes to a building that the film has shown, nor to the plants and
yards that serve the campus (`subjects`):

- a move round a building, quad or field of `viewer/places.json` (`moveFor`): round it, up and away from it, or down to it. In Montclair none is made about a building where
  people live (`about`). The other two are its alternates, should something stand in the way;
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

**Waiting** (`getReady`, `hold`, `lead` in `viewer/cinema.js`). A film waits in a moving picture, not in a still one. While a shot plays, all that the next one needs gets ready: its tiles, and for a shot that is made while the film runs its collision and its
checks. If that takes longer than the shot, the camera gets slower in the last 6 s, which then take up to 18 (`paceOn`). Before the first shot the view of the user goes on and turns a little, 12 s at most.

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
picture shows. Beyond the ring the detail levels stand. A lens under `NARROW` is left out there, but not a dolly zoom and not a shot with `phone` (New York from Bloomfield): it brings near what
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
ready, the tab visible, no view owner (tour, follow me), no route or guidance, no search or place picker in use,
no dialog, the phone sheet closed, and no low battery. `?idle=N` sets the wait in seconds (0: off); automated
browsers (`navigator.webdriver`: the screenshot and smoke scripts) get 0 unless the URL says. When the film stops by
itself the idle start waits for real input before it fires again, so an unattended tab does not draw
forever. A hidden tab stops it.
