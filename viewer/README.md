# Viewer file index

Find the file that does a thing, then read the comment at its head: how it works stands there, and not here.
The module contract and the review checklist are in [docs/VIEWER.md](../docs/VIEWER.md), each flow in [docs/areas/](../docs/areas/).

- Paths are from `viewer/`, unless they start with another folder or stand under "The page".
- `X-math.js` holds the pure part of `X.js`, tested in `tests/`. It has an entry of its own only where the name does not say what it is for. `X-glsl.js` holds its shader text.
- A new file gets an entry of one line in its area: what one looks for, and no account of how it works. This file stays under 15 KB.

## The page

| File | Find here |
|---|---|
| `index.html`, `style.css`, `styles/` | The static page and its styles: one sheet for each area, in the order of `style.css` |
| `app.js` | Entry: renderer, the shared `app` object, frame loop, modes, sun |
| `look.js` | Sky, sun, shadows, lamps, culling, quality levels |
| `sw.js`, `offline.js` | Offline cache; a page that opens is the newest release |
| `areas.js` | The parts that start after the campus, one row each |
| `events.js` | `app.on`, `app.emit` |
| `pace.js`, `glide-math.js` | How often and how sharp the loop draws; how a drag runs out |
| `startup-profile.js`, `startup-error.js` | Full or light profile; the error when the renderer cannot start |
| `permalink.js`, `geo.js`, `sun.js` | State in the link; coordinates; place of the sun |

## Loading

| File | Find here |
|---|---|
| `world.js` | Streams the campus's tiles; collision and ray casts |
| `schedule.js`, `near-math.js` | Order of the tiles; which are in memory in full, and the cap |
| `levels.js`, `level-math.js`, `square-math.js`, `land-levels.js` | Detail levels of the campus's squares, and of the ground round them |
| `fetching.js`, `hold.js`, `ahead.js` | Downloads and retries; what waits for the first view; what both places need, during the choice |
| `early-math.js`, `compile.js`, `first-draw.js`, `wet-ground.js` | Shaders: asked for from the head of a file, compiled, drawn once under the cover, built anew for water and snow |
| `upload.js`, `loan.js` | Sends a tile to the graphics chip in steps; points that leave a phone's page meanwhile |
| `pictures.js`, `texshare.js`, `bitmap.js`, `fit.js`, `blocks.js`, `canvas-texture.js` | Pictures: let go after the upload, shared, decoded, size limits, compressed ground paint of phones, small ones from a canvas |
| `aside.js`, `aside-worker.js`, `aside-jobs.js`, `aside-steps.js` | Long jobs in workers; a new job is a row in `aside-jobs.js` |
| `points-math.js` | What a job counts in a town square from plain numbers |

## Drawing

| File | Find here |
|---|---|
| `parts.js`, `slots.js` | One draw for the plain meshes of all tiles; room in the shared buffers |
| `still.js`, `solids-math.js`, `drop.js` | Tiles that no picture walks; solids by ground cell; heights without a collision tree |
| `again.js`, `draw-count.js` | Normals for the soft corner shadows on High; triangles of a whole frame |
| `shadow-math.js`, `haze-math.js`, `land-math.js` | Shadow box; color over distance; whether a mesh is large enough to draw |
| `surfaces.js`, `cat.js`, `tone.js` | The kinds of surface, one row each; repairs of the export's materials and tones |
| `ground-look.js`, `walk-math.js`, `mix-math.js`, `wear-math.js` | Ground and every surface with a picture; joints of walks and kerbs; asphalt and paint; wear of lawns, streets and roofs |
| `glass-look.js`, `house-windows.js`, `house-math.js` | Window glass and the rooms drawn in it; windows of far houses |
| `cladding-math.js`, `pavers-math.js`, `ribs-math.js`, `roof-math.js`, `terrazzo-math.js`, `relief-math.js` | Pictures drawn in code: boards and shingles, pavers, ribbed concrete, clay tiles, polished floors, and their relief |
| `library-math.js` | The pictures of the library: books and carpet |
| `triplanar-math.js`, `noise-math.js` | Sides from which a shader reads a picture; the one random number of all shader noise (a sine shows as lines on some phones) |
| `words.js` | Words on signs in both places, from one sheet of letter shapes |

## Light, sky and weather

| File | Find here |
|---|---|
| `lamp-math.js`, `lamp-glsl.js`, `window-math.js`, `shine-math.js` | The lamps and their map of light; which rooms are lit; shop windows on the pavement |
| `signals.js`, `beacons.js` | Traffic lights after dark; red lamps of the TV tower |
| `sky.js`, `stars.json` | Stars and the moon |
| `clock.js`, `weather-now.js` | The sun of the clock; weather from the National Weather Service (`?live=0`: neither) |
| `weather.js`, `weather-math.js`, `weather-glsl.js` | The seven kinds of weather as numbers, and what the ground keeps |
| `precip.js`, `weather-sound.js` | Rain, snow and splashes; rain and thunder to hear |
| `season-math.js`, `winter-props.js` | Trees and lawns by the day (`?season=0`: summer); what winter takes from the street |
| `water.js`, `flags.js`, `clocks.js` | Water surfaces; flags in the wind; hands of the tower clocks |

## Trees, plants and far land

| File | Find here |
|---|---|
| `scenery.js` | Which tree stands where, land cover, grass near the camera |
| `trees-find.js`, `trees-math.js`, `treelod-math.js`, `pick-math.js`, `tree-chart-math.js` | Trees as records from a tile; where mesh and card change over; which ones a view needs |
| `growntrees.js`, `tree-grow-math.js`, `crown-math.js`, `leaves.js`, `leaf-math.js` | Trees grown in a worker: wood, leaves, light, sway |
| `treecards.js`, `treecards-math.js` | The cards of far trees |
| `fallen-leaves.js` | Single leaves on the ground under the nearest trees in fall |
| `trunks-math.js` | Trunks that stop a walker |
| `shrubs.js`, `plants.js`, `plant-math.js`, `tuft-math.js`, `street-math.js` | Shrubs near the eye; bed plants; grass tufts, and the streets where none stand |
| `horizon.js`, `farview-math.js` | The far country that both places share; its maps and colors |
| `skyline.js` | New York and the plain before it |

## Walking and the view

| File | Find here |
|---|---|
| `player.js`, `unstick-math.js`, `ground-math.js` | Fly and walk, collision; out of a pocket of the model; walkable ground |
| `landing.js` | Where a walker is put down, for every way to get there |
| `wings-math.js`, `flight-math.js` | The glide of each character; the soft limit round the campus |
| `flier.js` | The character that flies through a shot of the film |
| `avatar.js`, `screech.js`, `footing-math.js` | The character of third person; what only Screech does; shadow and patch under the feet |
| `input.js`, `stick-hint.js` | Keys, mouse, touch, gamepad; the hint of the move stick |
| `stroll.js` | A tap on foot walks there, on a phone; the statues that tell their name |
| `doors.js` | Entrance doors that open for a walker |
| `follow.js`, `sensorlog.js` | Follow me by GPS and compass (the position never leaves the device); `?sensors=1` keeps the raw values |
| `camera.js`, `pose-math.js`, `view-owner.js` | Camera moves; where a move to a place ends; the one owner of the view |

## Menu, map, search and directions

| File | Find here |
|---|---|
| `controls.js`, `menu.js`, `ui.js` | The list of controls; the menu; what each control does, start card, share link. A new control is a row and its function in `ui.js` |
| `sky-bar.js`, `out.js`, `tips.js` | Bar for time, season and weather; what comes out on the view while it is on; names of icon buttons |
| `hud.js`, `labels.js` | Compass, scale bar, frame of the small map; place labels |
| `map-draw.js`, `map-math.js`, `card-patch.js`, `patch-math.js` | The small map; its warm patch near a card |
| `finder.js`, `find.js`, `places.js` | The one search of both places; nothing typed leaves the page |
| `route.js`, `route-math.js`, `indoor-math.js`, `rooms-math.js` | Path graph and routes, also indoors; rooms and floors |
| `nav.js`, `nav-math.js`, `nav-marker.js`, `walk-line.js` | Ribbon, arrow, turns and arrival; the marker at the end; the smooth line |

## Bloomfield, trains and the ride

| File | Find here |
|---|---|
| `away.js` | Another place in the campus's scene, and the way back |
| `bloomfield.js`, `town-squares.js`, `far-lists.js` | The town; which squares are in and which comes next; lighter lists for far meshes |
| `props.js` | The street kit (lamps, benches, signs, cars, poles) where a square's `propList` says |
| `campus-props.json` | The campus's parked cars, signal masts and bicycle racks (`tools/places/build_campus_props.py`) |
| `trains.js`, `train-model.js`, `train-paint.js`, `town-trains.js` | NJ Transit's trains by the schedule, in both places (`?trainclock=`, `?train=now`) |
| `service.js`, `live-trains.js` | Which trains stop on a date; how late they are |
| `ride.js`, `ride-film.js`, `ride-story.js` | The hidden ride: boarding, the film of a trip, the lines at its end |
| `ride-loop.js`, `ride-start.js`, `ride-host.js`, `ride-worker.js`, `ride-run.js` | The train over the loading screen, drawn in a worker |

## Film, tour, sound and things to find

| File | Find here |
|---|---|
| `cinema.js`, `film-shots.js`, `film-bloomfield.js`, `film-plan.js`, `shot-math.js` | The film: player, shots of each place (a new one is an entry in `SHOTS`), planner, camera moves |
| `tour.js`, `tour-view.js` | The guided tour; where it looks at a stop from |
| `sound.js`, `sound-levels.js`, `sound-bed.js`, `sound-life.js`, `sound-walk.js`, `sound-room.js` | Sound: how loud each one is, beds, single calls, doors, the echo of a room. Recordings only, but for Screech's jump call; each has a line in `sound/CREDITS.md` |
| `smallrooms.js` | Rooms behind doors and outdoor places with things on them, loaded near their door |
| `cards.js`, `card-held.js`, `card-view.js`, `card-stack.js`, `card-art.js`, `card-type.js`, `chime-math.js` | Cards: pick-up, in the hand, text and buttons, the pile, drawing, type, chime. Found ones stay on the device |
| `finds.js`, `finds-moments.js`, `finds-art.js` | Places that answer a walker, Secret Totem, painted rocks |
| `surprises.js`, `rock-eyes.js`, `green-birds.js`, `birds-math.js` | One surprise in each town: rocks that stare, starlings on the Green |

## Files that a tool writes

Change the tool or its source and run it again. Do not edit these by hand.

| File | Written by |
|---|---|
| `places.json`, `paths.json`, `paths-bloomfield.json`, `map-campus.json`, `map-bloomfield.json`, `search.json`, `tracks.json` | `tools/places/` (`build_places.py`, `build_paths.py`, `build_map.py`, `build_search.py`, `build_tracks.py`) |
| `bloomfield.json`, `models/bloomfield/` | The town build: `tools/town/build.py`, `tools/web-export/town_pack.mjs` |
| `service.json`, `bloomfield-trains.json` | `tools/places/build_trains.py`, again for each new schedule |
| `rooms.json`, `indoor.json`, `doors.json` | The site build; not committed |
| `paths-blocked.json`, `paths-blocked-bloomfield.json` | `tools/viewer-test/routecheck.mjs`: ways that the model blocks |
| `treecards.json`, `treecards*.webp` | `tools/treebake/bake.mjs` |
| `canopy.*`, `farcover.*`, `horizon.json` | `tools/farview/`; `tools/town/horizon.py` |
| `smallrooms.json`, `models/rooms/` | `tools/town/rooms.py`, `tools/web-export/room_pack.mjs` |
| `kit.json`, `words.json`, `card-type.json`, `models/kit/` | `tools/kit/` |
| `models/walkers/`, `walker-*.webp` | `tools/walker/` |
| `poster-*.webp` | `tools/viewer-test/poster.mjs`, again when the opening view looks different (AGENTS.md rule 9) |
| `place-*.webp` | Pictures of `tools/viewer-test/poses/places.json` |

Written by hand: `cards.json`, `finds.json`, `facts.json` (checked by `tests/facts.test.mjs`). `crest.svg` is the university's own file: never redraw or recolor it.
