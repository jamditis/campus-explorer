# Film, trailer and other films

## The film

**Film.** `phase` names the state: `off`, `starting` (a walker still landing has no place to come back to yet, and in Bloomfield the record of its shots still loads; when that fails, the film is `off` again and says so), `joining` (a frozen frame on screen while the next shot loads; nothing is drawn behind it, `app.covered`) and `playing` (`onFrame` puts the camera on the shot's pose every frame). `row` is what plays: its shot, light, weather, train and floodlights (`planPlay`, `viewer/film-plan.js`). The idle start runs beside it: a one-second check starts the film when `phase` is `off`, the start is armed, `idleSeconds` have passed since the last input and `idleBlock` (`viewer/cinema-math.js`) finds nothing going on. Input re-arms it and restarts the wait. Camera moves no event reports (a gamepad, the tour) restart the wait but do not arm it, so the restore after the play limit, which moves the camera, cannot start it again. `?film=<programme>` leaves the address and starts the film once the first view is drawn (`viewer/ui.js`). In Bloomfield the button, the key and the link start it, and the idle check does nothing.

```mermaid
stateDiagram-v2
  [*] --> off
  off --> starting: N, button, ?film=, or idle 30 s with idleBlock null (takes the view)
  starting --> off: input, another owner, a move, a mode switch, not ready
  starting --> joining: walker landed; saved pose, mode, lens, time, weather; orbit; the view of the user goes on until the first shot is ready, 12 s at most, then a frozen frame
  joining --> joining: tiles not in, or no shot of the row is ready (skipped, next row)
  joining --> playing: light, weather, train, floodlights, shadow box and lens set; new tiles compiled; two frames drawn; frozen frame fades out
  playing --> joining: shot ends (next row; after the last, the next programme)
  joining --> off: input, hidden tab, another owner, a move, a mode switch
  playing --> off: input, hidden tab, another owner, a move, a mode switch, or the programme's end past 20 minutes
```

- **Programme** (`nextProgramme`): the first of a film suits the user's weather, when one needs that weather. Else any that can play comes, at random, those shown longest ago more often, never the last one again. A programme with `months` plays in those months only, or in any while the page shows its default or the present time.
- **Plan** (`planPlay`): the rows of a film are drawn when it starts, and those of the next one while the last shot plays. The first shot is near the place where the user was; the next films of the same run have no such place. A programme's acts go one way through the day; inside an act each shot is drawn from those that fit its hour and weather, by what is new to this visitor, another kind, another place. `seen` holds the library's shots that played (200 at most) and `played` the programmes (16): both are read from `localStorage` (`campus-film`) as the page opens and written as each shot starts, so what a stop leaves out stays new.
- **Before its row** (`getReady`, while the shot before it plays): the tiles of the next shot come, and one that is made while the film runs is checked; where none of its shots can play, the row after it is made ready. As long as that takes, the shot that plays gets slower toward its end (`paceOn`, `viewer/cinema-math.js`): its last 6 s take up to 18. A made shot (none on a phone) that is not ready by then is waited for and checked behind the frozen frame: the shot after it has nothing loaded yet.
- **Per row** (`show`): freeze the frame, put the camera at the shot's start, ask for its tiles until they are in or 8 s pass (`tilesOf`; also all that the shot sees from its start to its end, `world.foreseen`; with every tile asked for, the big views wait for `scene:complete`; who waits in vain shows what stands, and the next shot waits 2 s at most; one that was got ready waits 0.3 s, once its subject is in and a level stands for the rest; a shot of one place whose tiles are not in is skipped). What the next shot sees comes while this one plays, also over the end of a programme (`expect`). A shot made while the film runs builds the collision its checks use (`world.warm`, 6 ms in a task), looks up the heights and runs the checks (`settle`, `clear`), then tries its alternates (not when its tiles did not come: they show the same place). Then set light, weather, train, shadow box and lens in one task (`stage`), compile in parallel if tiles came since the last compile (`compileNew`; the first join compiles the campus), wait for two drawn frames, start the shot clock and fade the frozen frame out. A window that changes its size meanwhile (a phone that is turned) keeps the frozen frame, cut to the new shape.
- **Someone in the picture** (`fly`, `viewer/flier.js`): their body comes with the tiles of the shot; without it the shot is skipped. They fly on with the seconds of the shot, and go when the next one is set up or the film stops. A film that starts from a glide (event `glide`) takes `evening` and has that shot first (`wings`).
- **While it plays** (`onFrame`): the pose; the time of a time lapse, every frame (`step`); the row's second weather, once, `turn[0]` seconds in. The trains run on with the frame's own time.
- **On stop:** it releases the view and gives back the lens, the shadow box, the floodlights (off), the city's grain, the trains' clock, orbit's polar limit, the time (`app.putTime`: a moment the user chose, the default light, or the clock's, which is then the time it is) and the weather (`keep`), unless the user has just chosen another; a campus that followed the actual weather asks for it again. When it ended by itself or by input it also gives back the pose and mode it started from: fly looks from the old camera, walk stands where the walker stood. A mode key during the film stops it first (any key does), then switches from the restored view. Last of all it takes back what it had the world foresee (`world.foresee()`), so what loads from there on is round the user, not round the last picture of the film.

## Trailer (`tools/teaser/`)

```mermaid
stateDiagram-v2
  direction LR
  planning --> stopped: a shot's frames on disk were made from something else (its stamp differs) and there is no --again
  planning --> waiting: old frames of changed shots removed (--again), stamps and the plan <cut>.json written
  waiting --> opening: --need MB of memory free
  opening --> staging: the viewer has loaded, its own loop draws nothing
  staging --> filming: light, weather, tiles, trees, grass and shadows of the shot stand
  filming --> filming: one frame, written under a temporary name and renamed
  filming --> staging: the next frame belongs to another shot
  filming --> waiting: less than --spare MB free, or --fresh frames since the browser opened: browser closed
  opening --> waiting: the page failed
  staging --> waiting: the page failed
  filming --> waiting: the page failed or died; the frame is filmed again
  waiting --> failed: four failures in a row
  filming --> filmed: every frame of this part is on disk
  filmed --> finished: finish.py grades, sets the words, encodes with the mix
```

- **Capture (`capture.mjs`, `stage.mjs`, `page.mjs`):** the plan is `storyboard.mjs`; `path.mjs` turns a frame's number into camera, light, weather, trains and clock, so no frame needs the one before it. A frame on disk is skipped, so the same command carries on after a stop, and `--part 1/2` and `2/2` share a cut. `--check` films nothing: it tests each camera path against walls and trees.
- **Stamp of a shot:** `<cut>-shots.json` holds one hash a shot of the models' manifest, size, quality, profile, the shot's first and last frame in the film (its files are named by them) and the state of every tenth frame (`madeOf`). A shot whose frames carry another stamp is never mixed with new ones: the run stops with code 2, or removes and films them with `--again`.
- **Finish (`finish.py`):** each picture stays until the next one of its shot or the cut (`holds`), so a preview filmed with `--step` is as long as the film. A missing frame is named and the last picture before it stands in. The crest comes from `OUT/crest.png`, which the capture takes from the filmed site; without it the end title fails.
- **Sound (`sound/`):** `score.py` plays `score.json` from recorded instruments, `mix.py` adds the sounds of `cues.json` and masters: limiter, then loudness, repeated until both are met. It writes `<cut>.wav`, `<cut>.m4a` and `<cut>-sound.json`; `<cut>.json` is the capture's plan.

## The other films (`tools/films/`)

```mermaid
stateDiagram-v2
  direction LR
  planned --> waiting: film.py or film.sh asks for pictures that are not on disk
  waiting --> filming: the lock in FILMS_WORK is free and 5 GB of memory
  filming --> filming: one picture, written under a temporary name and renamed
  filming --> waiting: another film waits for the lock, the browser has grown or stopped answering: browser closed
  filming --> filmed: every picture of the plan is on disk
  filmed --> finished: finish.py makes one segment a shot (travel, loud) or one frame a picture (night)
  finished --> joined: finish.py join copies the music in
  joined --> checked: length, cuts against hits, flashes
```

- **Plan:** `travel/plan.py` and `loud/plan.py` write their `shots.json`; night's `shots.json` is the plan itself. A picture is a function of its number and the plan.
- **Raw pictures** lie in `FILMS_WORK/<film>/`. Loud and night put a stamp of the camera and the light into the folder's name, so pictures of an old plan never mix with new ones; the stamp does not know the model, so delete them when the site is newer. Travel skips a picture by its shot and number: `--again` films it anew.
- **Shared with the trailer:** `tools/teaser/page.mjs`, `stage.mjs` and `path.mjs`. `machine.py` starts node as an ordinary user, niced.
