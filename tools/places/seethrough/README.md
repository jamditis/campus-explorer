# See-through finder

Finds places where a walker sees through the world: missing ground, faces turned the wrong way and walls that do not meet. It reads the live page and changes nothing. No test runs it.

1. `python3 -I points.py` writes the spots where a walker stands, from the walking graphs of both places.
2. `bash run-find.sh bloomfield` (or `montclair`) looks from 600 spots for each browser slot and writes `found/`. A piece that has its file is skipped. Set `SITE` to read another copy of the site.
3. `python3 -I report.py 40` joins the pieces into `all.json`, `top.json` and `list.md`.

It needs `playwright-core` and Chrome (`CHROME_PATH`). The Chrome arguments in `page.mjs` are for Linux with a Vulkan card.

The list holds many sights that are meant: open doorways, porches, arcades and fences. Look at each one before you call it a fault. On January 2 the eye stood below the ground in some campus sights, where the model is closed from above.

`report.py` leaves out sights in Bloomfield up to 2 m above the ground, except round the stations, because `tools/town/gaps.py` looks there.

This folder is on a branch for sharing and is not linted. Do not merge it as it is. `walk-jan-02.json` holds the same rows with the eye and the spot of each sight. `walk-jan-02.md` is the list of the walk of January 2, both places: 9,541 spots in Bloomfield and 5,650 on the campus, on the live page of that morning. The ids begin with b or m for the place.
