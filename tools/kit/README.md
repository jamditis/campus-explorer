# The street kit

Small models of what stands along a street, one file for every place: `models/kit/street.glb` with the table `viewer/kit.json`. The
viewer draws each kind many times at once (`viewer/props.js`), so a place's own files hold only which prop stands where.

| File | What it does |
|---|---|
| `kinds/*.py` | The props, one function each: `furniture.py` (lamps, benches, bins, hydrant, planters, shelter, tree grate, cafe table), `poles.py` (wooden poles, traffic signals, tall lamps), `signs.py` (signs, pay station, mailbox, covers), `cars.py`, `planting.py` (bushes, hedge, fences, carts, pots), `campus.py` (the lamps of the campus that its model lacks) |
| `shape.py` | The forms they are made of (box, tube, lathe, loft, plate, ball) and the materials |
| `words.py` | The words that differ from one prop to the next (street names, license plates that are made up), all on one sheet: `models/kit/words.webp` with the table `viewer/words.json`. A prop leaves room for them with `Shape.words(slot, ...)` |
| `build.py` | All props at three levels of detail into one raw file; stops when a prop has more triangles than it allows itself |
| `hands.py` | The hands that hold a card (`models/walkers/hand-*.glb`), one for each walking character, each from one distance field: `python3 tools/kit/hands.py RAW`, then `node tools/web-export/hands_pack.mjs RAW models/walkers`; `--look OUT.png` draws them for the work on the shapes |
| `fonts.py` | The two fonts of the cards (`models/kit/fonts/`, `viewer/card-type.json`), cut to the letters that the cards use |
| `cards/` | The pictures of the cards that are renders: a scene for each (`morris_canal.py`), and `render.mjs`, which takes the picture in the viewer's own light |
| `look.py` | A sheet of pictures of some props without a browser |

## Add a prop

1. Look at photographs of the real thing and model it. Name the photographs in `CREDITS.md`.
2. Write a function in `kinds/` under `@prop(name, most=(near, middle, far), solid=box or None, reach=metres)`. x is the way it faces,
   y its left, z up, in metres, with the ground at 0. Lamp glass has the material `lens` or `globe`; it shines after dark by itself.
3. Look at it at all three levels, then build and pack:

```sh
python tools/kit/look.py /tmp/look.png bench bin_town
python tools/kit/build.py /tmp/kit.glb
node tools/web-export/kit_pack.mjs /tmp/kit.glb models/kit/street.glb viewer/kit.json
```

   After a new street or a change of the letters: `python tools/kit/words.py models/kit/words.webp viewer/words.json`.

4. Give it a place: a rule in `tools/town/props.py`, called in the place's `streetscape.py`. `Props.put` refuses a spot in a wall, a
   trunk or another prop. Build the place again ([README](../town/README.md)).

The sizes are UNVERIFIED unless `CREDITS.md` or a prop's own comment names a source.
