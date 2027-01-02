# Viewer architecture

The contract that the viewer's modules follow, and where each part is described. Read this and the file of the
part you change before you change `app.js`, `look.js` or anything in `viewer/`. A module that uses `app` or
`world` also needs [app.md](viewer/app.md) or [world.md](viewer/world.md). What each file does is in
[viewer/README.md](../viewer/README.md).

## Rules

- No build step. Plain ES modules. Libraries are vendored in `vendor/` and resolved by the import map in `index.html`. No CDN, no bundler, no npm dependency at run time.
- One campus, one scene. The viewer loads every tile listed in `models/main/manifest.json` into a single world. There is no scene switch. The export merges the source `.blend` files (see "One campus" in [campus.md](viewer/campus.md)). The owner's exception ([PR #741](https://github.com/jamditis/campus-explorer/pull/741)) is Bloomfield, with the university's campus there: the same scene, squares of `models/bloomfield/` fetched only when the visitor goes there, Montclair's groups hidden until the way back.
- `models/` is generated. The viewer reads it and never changes it.
- Modules in `viewer/` that do pure maths or data work must not import `three`, so `node --test` can run them without a browser.
- Anything the viewer infers instead of reading from the model or from a cited source is marked as such in the interface, in plain words a visitor understands ("approximate", "read off a plan, may be a little off"); the word UNVERIFIED itself stays in object names, data notes and PR text, never on screen.
- Interface text is sentence case, plain words.

## Coordinates

| Frame | Axes | Notes |
|---|---|---|
| Blender (model) | +X east, +Y grid north, +Z up, metres | `(E - E0, N - N0) * 1200/3937` from EPSG:6527 (NAD83(2011) / New Jersey, US survey feet). Origin `E0 = 575880`, `N0 = 738340` ftUS. Z is NAVD88 metres. |
| three.js (viewer) | +X east, +Y up, **-Z grid north** | glTF export maps Blender `(x, y, z)` to `(x, z, -y)`. |

Every tile uses the same origin, whichever Blender file it came from. Grid north is about 0.2° east of true north on campus; `viewer/geo.js` has the exact value. Compass bearings in the interface are degrees clockwise from true north.

## Parts

Code and documents cite a section by its name, for example docs/VIEWER.md "Trees and shrubs". Find the name here. Some names are a
heading, and some are a label or the first words of a paragraph in that file.

- [app.md](viewer/app.md): "The `app` object", "Events", "Drawing on demand", "View owner", "Styles", "Words on the screen"
- [world.md](viewer/world.md): "`world`", "The first picture", "Tiles near the visitor", "On the way", "To the graphics chip", "One draw for many parts", "Flight limit"
- [campus.md](viewer/campus.md): "One campus", "Shared images", "Shared geometry", "Detail levels"
- [far-field.md](viewer/far-field.md): "Far field", "The town's lakes", "The town: houses and trees round the campus", "Far view: tree canopy and land cover", "Haze"
- [skyline.md](viewer/skyline.md): "Skyline", "The plain before the city"
- [export-steps.md](viewer/export-steps.md): "Far-field steps of the export"
- [plants.md](viewer/plants.md): "Leaf light", "Tree sway", "Trees and shrubs"
- [water-and-flags.md](viewer/water-and-flags.md): "Water", "Flags"
- [light.md](viewer/light.md): "Daylight against the photographs", "Night sky", "Tower clocks", "Light after dark"
- [weather.md](viewer/weather.md): "The campus as it is now", "Weather"
- [film.md](viewer/film.md): "Film"
- [trains.md](viewer/trains.md): "Trains"
- [bloomfield.md](viewer/bloomfield.md): "Bloomfield", "Small rooms", "Cards", "What is saved", "Street kit"
- [sound.md](viewer/sound.md): "Ambient sound", "The mix"
- [walking.md](viewer/walking.md): "Moving to a place", "Small map", "Walking character", "Follow me", "Finds"
- [directions.md](viewer/directions.md): "Path network", "Walking directions", "Navigation HUD", "Directions to a room"
- [interiors.md](viewer/interiors.md): "Interiors", "Interior light"
- [testing.md](viewer/testing.md): "Testing"

## Review checklist

Before you open a viewer PR:

- [ ] `node --test` passes and new pure logic has a test
- [ ] A new download goes through `bring` (`viewer/fetching.js`), or the visitor's next use asks for it again and it has its line in `tests/bring.test.mjs`
- [ ] The viewer opens locally with no console errors (CI checks this before a merge, and every mode and tool after a release)
- [ ] Before/after screenshots of the same views for any visual change
- [ ] No new network host (`api.weather.gov` for the actual weather is an approved exception, and `campus-explorer-live-trains.jamditis.workers.dev`, the trains' relay, is another), no build step, nothing hand-edited in `models/` or `vendor/`
- [ ] No explainer text ("Words on the screen"): a new control or readout shows its name or value only. What is inferred is named in the info box's notes, and is UNVERIFIED in object names and this PR
- [ ] A change to culling or glass is shot from outside and inside a building with an interior (entrance glass at 30 m, eye height in its atrium), with draw calls and triangles with and without `?interiors=0`
- [ ] A change to look.js, trees.js or the weather is shot in clear weather too, where it must not differ (`poses/weather.json`)
- [ ] A change to the time, to how tiles load or to the export is looked at on the tower clocks: at a chosen time the hands of each dial are right, near and from afar, and there is one pair
- [ ] A change to the film, or to ground, buildings or trees that a film shot shows, is looked at in the film's strips (`poses/film.json`)
- [ ] Works with keyboard only, and at 360 px width
- [ ] The part's file in `docs/viewer/`, `viewer/README.md`, `README.md` and `docs/ROADMAP.md` match the code
