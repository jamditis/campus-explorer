# Trailer

A film of the campus, shot frame by frame in the project's own viewer (headless Chromium, software WebGL). Two cuts from
one plan: wide (75 seconds, 1920 x 804) and tall (30 seconds, 1080 x 1920, its own cameras). Frames and films are
renders: they go only to the folder you name, never into the repository. The finished music lies in
[`tools/films/grand/`](../films/README.md), beside the three other films, which use this folder's page helpers.

```sh
tools/web-export/site.sh      # the viewer with its built models in _site/
# 1. a small preview first: every 10th frame, a third of the size
node tools/teaser/capture.mjs /tmp/trailer-small --cut wide --site _site --profile lite --scale 0.3334 --step 10
python3 tools/teaser/finish.py /tmp/trailer-small --cut wide --sheet
# 2. the real thing (hours); run the same line again after a stop and it carries on
node tools/teaser/capture.mjs /tmp/trailer --cut wide --site _site --profile lite --jpeg 0.97
node tools/teaser/capture.mjs /tmp/trailer --cut tall --site _site --profile lite --jpeg 0.97
# 3. grade, words, encode, with the finished mix (made by tools/teaser/sound)
python3 tools/teaser/finish.py /tmp/trailer --cut wide --audio tools/films/grand/wide.m4a --sheet
```

The capture needs Playwright with Chromium as the viewer's tests do (`PLAYWRIGHT_PATH`, `CHROME_PATH`, not as root);
`finish.py` needs numpy, scipy, Pillow, ffmpeg and the Inter Display fonts.

The end title shows the university's crest, unchanged, on a white square as in the viewer. The capture takes it from the
site it films (`viewer/crest.svg`) and writes `crest.png` next to the frames; for a site without one, give `finish.py` the
picture with `--crest`.

| File | What it does |
|---|---|
| `storyboard.mjs` | The plan, as data: the clock (72 beats a minute, a bar is 80 frames), each shot's camera, light, season, weather, train, lightning and grade, the words, and the score's hit points |
| `path.mjs` | Pure maths: everything a frame is made of, from its number (tested in `tests/teaser.test.mjs`) |
| `page.mjs` | In the page: sets a shot up, takes one frame's state, waits until nothing is on its way, draws once |
| `stage.mjs` | Opens the viewer for the capture; also tests a camera path against walls and trees |
| `capture.mjs` | Films a cut: resumable, in parts, at any scale, every N-th frame |
| `finish.py` | The grade of each shot, the words, fades, the encode, a contact sheet |
| `sound/` | The score and the mix ([its README](sound/README.md)) |

## A frame is a function of its number

No frame knows the one before it or the time on the wall. The page's own loop still loads tiles and trees, but draws
nothing; the capture gives it one state after another and draws each once.

- **Camera**: a spline walked by its length. Shots that share a `move` (the four seasons; the land by day and night) are
  one camera, cut in the light only.
- **Light and season**: the sun, the clock hands and the trees follow the date of the shot. `time2` makes a time lapse; the sky's
  light is then baked for each frame, or the shade flickers.
- **Weather**: `weather.set` with an `amount`, `after: 'snow'` for snow on the ground under a clear sky. Drops, flakes, clouds
  and the swaying trees run on the frame's own clock (`from`, `rate`).
- **Rain and points of light**: drops, flakes, stars and the far lamps have a size in pixels, so in a large picture they get lost.
  The plan says how many times larger they are drawn at the cut's full size: `fall` for a whole cut, `dots` for a shot; a preview
  takes its share, never less than the viewer's own size. A shot with a `glow` (the night) draws stars and lamps as points of light:
  a bright core, `glow` times as strong, and a soft fall to nothing, where a plain large dot is a disc with an edge.
- **Lightning**: `flash` at a second of the shot; the storm's own strikes are off, so the thunder has one place.
- **Trains**: `train.second` is a second of the day in the viewer's timetable (weekday), `rate` its speed. Train 211 stops
  at the campus at 24540; two trains pass each other south of the station at 58650.
- **Shadows** cover the box of the shot (`shadow`) and stand still in it, so they are sharp and do not crawl. They are drawn
  once, from the shot's first frame, with every tree of the box standing; the viewer alone lets only trees in view cast one.
  Shots whose light or train moves draw them at each frame.
- **Buildings in full**: the `lite` profile keeps the tiles nearest one point and lighter levels of the rest, each within half a
  pixel of the full tiles. That point stands still for a shot (`high` in a shot from above, else what the camera looks at).
- **Grass** is sown once for a whole shot from a hash of the place.
- **Motion blur**: a shot with a `shutter` is the mean of `n` pictures while the shutter is open, so it takes `n` times as
  long. Only `rails` has one: the train and the ground beside it pass at 40 to 90 pixels a frame.

In snow the sleepers would cut the lower edge of a near rail into teeth. `drift()` in `page.mjs` lays a smooth ridge of snow against
a rail; its width is UNVERIFIED. It needs the middle line of the rail and is called by the code that draws the rails again.

Two faults of the model that every shot from above or by the railway would show are covered in the page while filming
(`page.mjs`): the far land ends too early in the north-east, so a disc of the same ground lies under all of it; and the
overhead wires and the rails, whose stored places snap to 8 cm, are drawn again: thin even wires, rails on a smooth line.

The end title comes when the camera has lifted enough for every line to stand in the sky; `tests/teaser.test.mjs` holds
the words and the horizon apart.

`capture.mjs --check` tests every camera path: no surface within 0.6 m, no tree within 3 m of the lens.

Frames filmed again in a new browser that starts in the middle of a shot are the same to the eye, not to the byte: of eleven
compared at a third of the size, at most 0.15 % of the pixels moved by more than 12 of 255 levels. What can still differ is a
single tree that stands just where the viewer changes it from a mesh to a card.

## Time and memory

Measured on 24 December 2026 on four cores without a graphics card, 16 GB, never with the machine to itself, so the
wall times are high. The load is the machine's own figure (`uptime`), with the other work on it.

| Cut, full size, `lite` | Wall time a frame | Whole cut |
|---|---|---|
| wide, 1840 frames | near the ground 7 s with a load of 5, 8 to 12 s with a load of 8 to 10; the land from above (480 frames) 9 to 11 s and 15 to 17 s; `rails` (80 frames, motion blur) about 40 s | about 4.5 h at best, 6 to 7 h on a busy machine |
| tall, 720 frames | 12 to 25 s with a load of 10 to 12; not measured on a quiet machine | about 2 h at best, 3 to 4 h on a busy machine |

A shot takes 2 to 50 s to set up, and its first frame up to 45 s; the viewer loads in 40 to 110 s.

| Profile | Memory of the browser at full size | What differs |
|---|---|---|
| `lite` | 4.6 GB wide, 4.4 GB tall at the most | the tiles near the view in full, the others in their detail levels; smaller paint sheets |
| `full` | 7.5 GB, growing to 8.5 GB in five minutes | every tile in full |

Rain and snow are equally thick on both. When the memory runs out the system kills a browser, and not always the one that
asked for more: use `lite` on a machine that does other work. A page that dies is opened again and the capture goes on.
The capture also looks at the free memory itself: it waits with a browser until `--need` MB are free (5500 on `lite`), and
closes it and waits when less than `--spare` MB are left (1500).

A run stops and says so when a shot, its place in the film, the size of rain and lamps, the site's models or the picture's size has changed since its frames were filmed, so old and new
frames never mix; `--again` films those shots anew.

Two processes share a cut with `--part 1/2` and `--part 2/2` (4 GB each more on `lite`; two on `full` do not fit in
16 GB). One browser uses little more than one core's worth of drawing at a time, so two should help on a quiet machine;
that gain was not measured.

A raw frame is about 3 MB as PNG (5.5 GB for the wide cut) and 0.4 to 0.9 MB with `--jpeg 0.97` (about 1.3 GB).

Nothing here changes the viewer: the capture reaches it only through `window.__campus` (`app.js`).
