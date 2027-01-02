# The four films

Four short films of the campus, each in a style of its own, all shot picture by picture in the project's own viewer.
This folder and [`tools/teaser/`](../teaser/README.md) hold everything that is needed to make them again: plans, tools,
music, fonts, rules and what is still open. Start here when you take the work over.

| Film | Size, length | Plan | Tools | Music |
|---|---|---|---|---|
| Slow to grand, wide | 1920 x 804, 1840 pictures, 76.7 s | `../teaser/storyboard.mjs` | `../teaser/` | `grand/wide.m4a` |
| Slow to grand, tall | 1080 x 1920, 720 pictures, 30 s | `../teaser/storyboard.mjs` | `../teaser/` | `grand/tall.m4a` |
| Old travel film | 1440 x 1080, 1536 pictures, 64 s | `travel/plan.py`, `travel/shots.json` | `travel/` | `travel/score/travel.m4a` |
| Old travel film, tall | 1080 x 1920, 1536 pictures, 64 s | the same files: `cuts.tall` | `travel/` with `CUT=tall` | the same |
| Loud, tall | 1080 x 1920, 880 pictures, 36.7 s | `loud/plan.py`, `loud/shots.json`: `cuts.tall` | `loud/` | `loud/score/loud.m4a` |
| Loud, wide | 1920 x 1080, 880 pictures, 36.7 s | the same files: `cuts.wide` | `loud/` | the same |
| Night drive | 1920 x 804, 1216 pictures, 50.7 s | `night/shots.json` | `night/` | `night/score/night.m4a` |
| Night drive, tall | 1080 x 1920, 1216 pictures, 50.7 s | `night/shots_tall.json` | `night/`, with `NIGHT_CUT=tall` | `night/score/night.m4a` |

A tall film is the version for phones: a film of its own with the same music, not a crop. All run at 24 pictures a second. The
idea, the arc and the shot list of each film are in its `treatment.md`.
What is fixed is in [`decisions.md`](decisions.md): read it before you change anything.

## What is not here

- **Films, frames, stills and contact sheets.** They are renders, and the repository keeps none (`AGENTS.md`, hard
  rule 9). The maintainer has the approved small cuts and their sheets; ask for them when you must compare. Without them,
  film a small cut first: the same plan gives the same film.
- **The raw recordings** behind the music (some 600 MB). `CREDITS.md` of each score names every source with its page,
  commit or record number and its licence, so they can be fetched again. You need them only to change the music.

## What you need

- The built viewer with its models: `tools/web-export/site.sh` makes `_site/` (about 40 minutes), or take the artifact
  `site-<head>-<tree>` of a run of the `next` workflow on GitHub. Serve the folder with any static web server. The film tools and the site
  must come from the same commit.
- Node with Playwright and Chromium, Python with numpy, scipy, Pillow and OpenCV (`opencv-python-headless`, for the
  travel film), ffmpeg, and for "slow to grand" the package `fonts-inter`.
- 16 GB of memory, about 3 GB of free disk for one film. A graphics card is not needed; pictures are then drawn in
  software, and a film takes hours.

| Variable | Default | What it is |
|---|---|---|
| `FILMS_WORK` | `/tmp/films` | Raw pictures, finished frames, segments, and the lock that lets one browser film at a time |
| `FILMS_SITE` | `http://localhost:8080/` | The address of the viewer |
| `PLAYWRIGHT_PATH`, `CHROME_PATH` | `/opt/node-tools/node_modules`, the newest Chromium in `/opt/pw-browsers` | The browser |
| `FILMS_USER` | `ubuntu` | As root, Chromium's sandbox does not start: node then runs as this user, who must be able to read the checkout |

`machine.py` holds these (the variables in the text below stand for the default when they are not set). Every step skips what is on disk, so the same command goes on after a stop.
The folders of raw pictures of "Loud" and "Night drive" carry a stamp of the plan and of `DRAWN` in `machine.py`: raise that number when a
program draws the same plan differently. The travel film's folders have no stamp: after such a change film with `--again`.

## Order of work for one film

1. **Camera check, small.** Film the first, middle and last picture of every shot at a third of the size and look at each
   one. The model grows: a new wall, tree or lamp can stand in a camera or hide the subject. A camera then moves by the
   least that gives the approved picture back, and the move is written into the plan with its reason.
2. **Film** in the final size (below). Rain and snow are widened with the picture (`thicken` in `tools/teaser/page.mjs`): drops have a least
   width in pixels, and at three times the approved size the rain had only half its contrast (7.0 against 12.9).
   Stars and the lamps of the city have a size in pixels too (a shot's `dots`; with a `glow` they are points of light). Look at the feet of near trees on a bank and at
   shaded walls in a time lapse in one strip before a whole shot is filmed: both had faults that no small cut showed.
3. **Finish**: look, words, end card; then join with the music, which is copied, never encoded again.
4. **Check** with the film's own check (length, cuts against hits, flashes), then watch it: a sheet of one picture every
   half second, the picture before and after each cut, strips of the moving shots. No black, frozen, torn or half-loaded
   picture. At most three flashes a second.
5. **Hand over** a master (crf 16 to 18) and a lighter file of at most 24 MB: H.264, yuv420p, AAC, faststart. The lighter
   file is not a version for phones: that is a vertical film with cameras, cards and words of its own (`decisions.md`).
   In it, nothing important stands in the top 14 % and the bottom 20 % of the picture, where the apps lay their buttons.
   Publish the film's `CREDITS.md` text with it: the piano and the rooms are CC BY and must be named.

### Slow to grand

[`tools/teaser/README.md`](../teaser/README.md) has the steps. The mix is `--audio tools/films/grand/wide.m4a` or
`tall.m4a`. `capture.mjs --check` tests every camera against walls and trees: run it first, for both cuts.

### Old travel film

```sh
cd tools/films/travel
python3 plan.py                                           # only after a change: writes shots.json
node cut/cams.mjs shots.json cut/cams.json                # and the cameras that finish.py reads
bash cut/film.sh "${FILMS_WORK:-/tmp/films}/travel/raw" 1440 1080   # --only a,b  --every 24  --again
python3 cut/finish.py --size 1440x1080                    # one segment a shot (--shots a,b)
python3 cut/finish.py --size 1440x1080 --join travel.mp4 --crf 16
python3 cut/check.py travel.mp4
```

The projector shows 18 pictures a second, so 1152 are filmed at most. `hill`, `diner` and `new_york` are cut from a few large
stills ("plates"): one tripod point has no parallax.

The vertical film has the same music, cuts, stops and words, and its own cameras (in `plan.py`), painted cards
(`cards_tall.py`) and light leak. With `CUT=tall` in the environment the same programs make it:

```sh
cd tools/films/travel
export CUT=tall
python3 plan.py                                           # only after a change: writes both cuts
node cut/cams.mjs shots.json cut/cams_tall.json tall
bash cut/film.sh "${FILMS_WORK:-/tmp/films}/travel_tall/raw" 1080 1920
python3 cut/finish.py --size 1080x1920
python3 cut/finish.py --size 1080x1920 --join travel_tall.mp4 --crf 16
python3 cut/check.py travel_tall.mp4 tall
python3 cards_tall.py cards.jpg                           # a sheet of the cards, with marks at the edges of the free field
```

### Loud

```sh
cd tools/films/loud
python3 plan.py                                           # only after a change: writes shots.json
python3 cut/film.py film --cut tall --w 1080 --still 1080 # wide: --cut wide --w 1920 --still 2560
python3 cut/finish.py shots --cut tall --w 1080 --still 1080
python3 cut/finish.py join --cut tall --w 1080 --out loud_tall.mp4 --crf 16
python3 cut/check.py loud_tall.mp4                        # for the wide cut: … loud_wide.mp4 wide
```

507 raw pictures a cut. `flash.py` measures the flashes; run it on every new cut. `--still` is the width of the raw pictures that
stand still: the wide cut turns and enlarges them, so they are filmed larger. The wide cut has the tall cut's places and lenses
of its own; the circles of its match cuts follow from the tall cut's by a rule (`on_wide` in `plan.py`).

### Night drive

```sh
cd tools/films/night
python3 cut/film.py film --w 1920 --only avenue           # colour and depth; without --only: all shots
python3 cut/finish.py grade --w 1920 --only avenue
python3 cut/finish.py join --w 1920 --out night.mp4 --crf 17
python3 cut/sync.py night.mp4                             # hits of the score against the cuts
```

A raw picture with its depth is large: film and grade a few shots at a time, look at the finished frames, then delete the raw
ones in `$FILMS_WORK/night/1920/raw/<shot>-…`. `film.py … --done FOLDER` then leaves out the pictures that are finished in
that folder (`$FILMS_WORK/night/1920/fin`). Every picture is filmed for the final size; `finish.py --halves` makes every
second one from its neighbours for a quick cut.

`NIGHT_CUT=tall` before these commands makes the vertical cut, with `--w 1080` (1080 x 1920). It is a film of its own on the same
music: `night/plan_tall.py` writes its shots (`shots_tall.json`), `night/cards_tall.py` draws its end card, `night/cuts.py` holds
the numbers in which the two cuts differ. Its pictures lie in `$FILMS_WORK/night_tall/`.

### Time

Measured on four cores without a graphics card, with other work on the machine.

| Film | A picture | The whole film |
|---|---|---|
| Slow to grand | 7 to 17 s wide, 12 to 25 s tall | 6 to 7 h wide, 3 to 4 h tall |
| Night drive | 14 s to film, 5 s to grade | about 6 h |
| Loud | 2 to 21 s to film | 481 pictures in 79 min tall, 439 in 48 min wide |
| Travel | 4 to 9 s to film, 0.3 to 1 s a frame to grade | 411 pictures in 54 min tall |

## The parts

| File | What it does |
|---|---|
| `machine.py` | Work folder, site, lock, the browser's program and user, the crest as a picture |
| `crest.mjs` | Draws `viewer/crest.svg` larger, unaltered |
| `../teaser/page.mjs`, `stage.mjs`, `path.mjs` | Shared by all four films: set a shot up in the viewer, wait for its tiles, draw one picture from its state |
| `travel/gouache.py`, `cards.py`, `cards_tall.py` | The painted title cards, made of shapes by the program; the posters of the vertical film |
| `travel/look.py`, `film.py` | The faded print: colour, grain, weave, dust; one finished frame from its number |
| `travel/cut/` | `film.mjs` films, `state.mjs` turns a picture's number into camera, light and train, `frames.py` cuts pans and zooms from plates, `finish.py` finishes and joins, `check.py` and `motion.py` measure |
| `loud/look.py` | Grades, the words that jump, the red panels, the join into the crest, the end card |
| `loud/cut/`, `loud/flash.py` | `film.py` runs the browser (`film.mjs`, `state.mjs`), `finish.py`, `check.py`; the flash test |
| `night/cuts.py`, `plan_tall.py`, `cards_tall.py` | The vertical cut: the numbers in which it differs, its shots, its end card |
| `night/look.py`, `cards.py` | Wet road, drops that work as lenses, wiper, tungsten glow, grade; the end card in the sky |
| `night/cut/` | `film.py` films colour and depth, `between.py` makes a picture between two, `finish.py`, `sync.py`, `flick.py` |
| `*/score/` | The score as a program, its settings, the finished music, the measurements and `CREDITS.md` |

A picture is a function of its number alone: camera, light, weather, trains and grain never read the clock on the wall. So a
film can stop and go on, and two runs give the same film.

## Open

- **Finished.** On 25 December 2026 all eight films are made at full size; the maintainer has them. They show the model as it was
  between pull requests #696 and #700, and one film can hold shots of two states. A new run films every shot from the model of
  today, so look at each shot again before it stands beside an old one.
- **The snow at the rails** is new since the wide "Slow to grand": there the rails show small teeth at full size.
- **Loud**, for the maintainer's eye: "Red Hawks" covers much of the rise over the campus; "State" in bar 13 is harder to read
  than "Montclair"; the "60" of "About 60 buildings" was not checked against a source again (UNVERIFIED).
- **Model faults that show in the films** and are covered or accepted: the Kasser arches are visibly many-sided near by, the
  overhead wires and the rails snap to 8 cm (`../teaser/page.mjs` draws them again), the far land ends too near in the north-east (a disc of
  ground lies under it while filming).

## Licences

The films' own music, drawings and code are part of this repository. Recordings: see each `CREDITS.md`. Fonts, each with its
licence text beside it (SIL Open Font License 1.1): Overpass and Overpass Mono (night), Boogaloo (travel), Anybody and
Archivo (loud). The crest and the name of the university belong to Montclair State University.
