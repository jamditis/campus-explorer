# Signs

## Words on signs

The models have raised letters. The site build makes them flat, and the viewer draws them from one sheet for the campus and Bloomfield.

- **Fit** (`tools/web-export/sign_fit.mjs`, `boards.mjs`): every word lies on its board with a margin, or the site build stops (see "Site build" in [build.md](build.md)). For Bloomfield the town build checks the same (`tools/town/boards.py`).
- **Flat** (`tools/web-export/flat_words.mjs`), after the fit, in four calls:
  - `sheet` reads the letters on boards in the campus tiles and the town's squares and draws their shapes on one sheet; the result is kept as `.lodcache/words-<key>.tar`, keyed by the tiles and squares, the code of the tool, the pinned packages and the marks of the words that stay raised.
  - `town` puts two triangles in place of each letter in the squares.
  - `campus` does the same in the tiles after the detail levels (step 12), which are made from the raised letters.
  - `done` checks after the share step (17) that the sheet lies where the files of both places look for it, and stops the build when it does not.
- **In the viewer** (`viewer/words.js`): none, asked for, or in. The first file with words, of the campus or of Bloomfield, asks for the sheet and joins the scene when it is there, so no board stands without its words. The sheet stays for the whole page and is shared by both places. When its first try fails, files with words join the scene without them, and the sheet is asked for again until it is there (`bringOr`, `viewer/fetching.js`). When it comes, the words of all files show.

## Signs that name a place

- **Campus**: `blender/scripted/campussigns/signs.json` has one row for each sign: its foot, the way it looks, its words. Build and export as in `blender/scripted/README.md`, with `SW_AREAS=campussigns`.
- **Bloomfield, corners**: the rows that begin with `names` in `tools/town/bloomfield/signs.json`, and every STOP sign. The model is `sign_street_name` (brown, October 2024) or `sign_street_name_green` in Glen Ridge; the line between both is `LINE` in `armnames.py`. The names come from `tools/kit/words.py`; run it after a change to `streets.json`.
- **Bloomfield, signal arms**: `NAMES` in `tools/town/bloomfield/armnames.py`, and `ARMS` in `sixpoints.py` for Six Points. A junction is in the list only when somebody saw its blade.
- **The college**: `plate` and `sign` in `tools/town/bloomfield/signs.py`.
