# Viewer file index

Find the file that does a thing. Paths are from the repository root. The module contract and the
review checklist are in [docs/VIEWER.md](../docs/VIEWER.md). A new viewer file gets one row here.

| File | What it does |
|---|---|
| `app.js` | Entry. Renderer, the shared `app` object, frame loop (draws on demand), modes, sun |
| `viewer/areas.js` | The parts that come after the campus (finds, small rooms, cards, trains, ride): one row each, and each starts by itself (tested) |
| `viewer/events.js` | The events of the page (`app.on`, `app.emit`); a listener that fails stops no other one (pure, tested) |
| `viewer/pace.js`, `viewer/glide-math.js` | How often and how sharp the loop draws a moving view: the screen's refresh, even rates, adaptive resolution, sleep; how a drag runs out (pure, tested) |
| `look.js` | Sky, sun, shadows, lamps, culling, quality levels |
| `viewer/world.js` | Streams tiles from `models/main/manifest.json`, brings the files of the detail levels; collision (BVH on demand), ray casts |
| `viewer/levels.js`, `square-math.js`, `level-math.js` | The detail levels of the campus's squares: each cell of 80 m draws the coarsest version within half a pixel of the full tiles; which files come first, and which stay under the cap |
| `viewer/aside.js`, `aside-worker.js`, `aside-jobs.js`, `aside-steps.js`; `drop.js` | Long jobs in workers beside the page (pictures drawn in code, their relief, smaller copies; the shapes of the trees; what a square of Bloomfield needs counted: the light behind its windows, its lamps, its trees, its round shrubs, from the plain numbers of `points-math.js`); heights on the detail levels without a collision tree |
| `viewer/cladding-math.js` | Boards of house walls and shingles of roofs as pictures drawn in code (pure) |
| `viewer/walk-math.js` | Shader text. What sets the kinds of plain concrete apart: the joints and tones of the slabs of a walk, drawn from one number a point or a part (`_way`), and the dirt on the side of a kerb (`pave` in `viewer/surfaces.js`; [docs/areas/ground.md](../docs/areas/ground.md)) (pure, tested) |
| `viewer/land-levels.js` | The same for the ground round the campus, on the full profile: each piece is drawn as its tile has it or as a lighter level; walkers and rays keep the tile's own |
| `viewer/near-math.js` | Which tiles are in memory in full, on phones and computers: a ring round the visitor (on a computer as wide as the screen needs) and the way ahead, what the film shows next, under a cap in bytes (`tools/viewer-test/nearcount.mjs` counts what the caps come to on a built site) |
| `viewer/upload.js` | Sends a new tile to the graphics chip in steps, before it joins the scene, so that no frame sends it all |
| `viewer/mirror-sight.js` (pure, tested) | Whether a house hides the lamp that wet ground would mirror to the eye |
| `viewer/wet-ground.js` (pure, tested) | When the shaders that know water and snow on the ground are built, and how the ground turns wet then |
| `viewer/early-math.js` (pure, tested) | Reads the list of meshes at the head of a tile's file while the rest still comes, so that the tile's shaders are asked for early |
| `viewer/first-draw.js`, `viewer/first-draw-math.js` (pure, tested) | Draws each kind of thing once into one pixel under the loading cover, so that the first picture does not wait for the driver |
| `viewer/parts.js`, `viewer/slots.js` | One draw for many parts: the plain solid meshes of all tiles lie in shared buffers, one set for each kind of material, and one draw shows what the camera sees of each; `slots.js` (pure, tested) hands out the room in a buffer |
| `viewer/words.js` | The words on signs, campus and Bloomfield: two triangles a letter, with all letter shapes on one sheet of distances to their edges, so the edges are sharp close up and even far away |
| `viewer/again.js` | The picture just drawn, once more with one material for all: the normals for the soft shadows in corners on High, from the list that three.js has |
| `viewer/still.js`, `viewer/pictures.js`, `viewer/solids-math.js` (pure) | What `world.js` stands on: tiles that no picture walks or brings up; the images of the tiles, surfaces and tree cards, let go when the GPU has them, those of the tiles decoded once; the solids by ground cell and big meshes in parts, so collision is built where someone is |
| `viewer/blocks.js` | The ground paint of a phone in the format of its graphics chip (ETC2): which devices take it, the file, and the texture that shows it |
| `viewer/scenery.js`, `trees.js` | Which tree stands where and what draws of it (grown mesh near, card far), land cover, grass tufts near the camera. The cards' pictures (`viewer/treecards*`) are baked by `tools/treebake/bake.mjs` |
| `viewer/growntrees.js`, `tree-grow-math.js`, `crown-math.js`, `leaf-math.js`, `leaves.js` | The campus's trees, grown in a worker after the first view: each species' wood, its leaves or needles, their light and sway, and the same trees bare in snow (docs/VIEWER.md "Trees and shrubs") |
| `viewer/trunks-math.js` | The trunks that stop a walker: a circle for each tree from its record, and the ways round it |
| `viewer/trees-find.js`, `treecards.js`, `treelod-math.js` | The trees out of a tile's file as records (place, kind, height, width); their cards with the light on them; where mesh and card change over |
| `viewer/season-math.js` | Pure. The trees, the woods beyond and the lawns by the day that is shown; `?season=0` and a link give summer |
| `viewer/shrubs.js` | The leaves on the shrubs and hedges of the tiles, near the eye |
| `viewer/plants.js`, `plant-math.js` | Bed plants by distance: whole, two lighter versions made in the browser, none |
| `viewer/skyline.js`, `skyline-math.js`, `skyline-glsl.js` | New York on the horizon (`models/main/skyline.glb`) and the plain before it (`models/main/plain.glb`): real towers, halls and masts, rows of houses and trees; lit windows, crowns, street lamps and red lights after dark; one draw for each file by day, two at night (three for the plain), uniforms only |
| `viewer/draw-count.js` | The triangles of a whole frame, all its passes together, for the stats line |
| `viewer/beacons.js` | The TV tower's red obstruction lamps at night and in thick weather, some of them flashing (UNVERIFIED which) |
| `viewer/signals.js`, `signals-math.js` (pure) | Traffic lights, walk signals and flashing lights of Bloomfield lit after dark and in thick weather, steady, all in one draw call |
| `viewer/player.js` | Fly and walk movement and collision; a walker who is wedged or in a pocket of the model goes back to an open spot (`unstick-math.js`); one in the box of a parked car goes to the nearest free ground (`createBoxes` in `props-math.js`) |
| `viewer/wings-math.js` (pure) | The glide of third person: how fast each character flies, sinks and turns; `player.js` moves the walker by it |
| `viewer/flier.js` | The character that flies through a shot of the film (`fly` in `viewer/film-shots.js`): a second body of `avatar.js`, loaded with the first such shot |
| `viewer/avatar.js`, `avatar-math.js` (pure), `screech.js`, `models/walkers/` | The walking character of third person, loaded with the first walk: clips mixed by the metres it goes, feet that find their ground, a choice of three; `screech.js` is what only Screech does; made by `tools/walker/` |
| `viewer/doors.js` | Entrance doors (`DOOR_*` leaves from the build) that open for the walker in walk mode |
| `viewer/flags.js`, `flags-math.js` | The flags in the wind of the weather (the airport's own under the actual weather): one mesh a tile, laid by the vertex shader; `BUILT` follows `furniture.py` `flag_cloth` |
| `viewer/water.js`, `water-math.js` | Every water surface: waves made in code (in the worker) that run with the wind, the sky and the woods of the shore mirrored, rings in rain |
| `viewer/clocks.js` | The clocks on the towers: hands (`CLOCK_*` nodes from the build) that show the time of the campus |
| `viewer/follow.js` | Follow me: phone GPS and compass drive walk mode on the campus and in Bloomfield (position never leaves the device) |
| `viewer/sensorlog.js` | With `?sensors=1`, Follow me's raw compass and GPS values in memory, saved by the user as a JSON file on the device (#271) |
| `viewer/input.js` | Keyboard, mouse (held by the page after a click, or a drag while it is free), touch sticks, gamepad |
| `viewer/clock.js`, `viewer/weather-now.js` | The campus as it is now: the clock's sun, and the weather from the National Weather Service's newest report (api.weather.gov, one of the two other hosts the viewer may ask; the other is the trains' relay); `?live=0` turns both off, for checks and stills |
| `viewer/weather.js` | The weather: seven kinds, eased from one to the next, what the ground keeps of it, when to draw (`app.weather`) |
| `viewer/weather-math.js`, `viewer/weather-glsl.js` | Pure: the weathers as numbers, their light, ground and storm; the shader text `look.js` joins into three's chunks once |
| `viewer/precip.js`, `viewer/weather-sound.js` | Falling rain, snow and splashes; rain and thunder from recordings; each loaded with the first weather that needs it |
| `viewer/lamp-math.js`, `viewer/lamp-glsl.js`, `viewer/window-math.js`, `viewer/shine-math.js` | The night: which glass is a lamp and one map of the light all lamps throw; the shader text that lights every material from it; which panes are one room, what the room is, and which rooms are lit; the light of the shop windows on the pavement |
| `viewer/camera.js`, `viewer/tour.js`, `viewer/tour-view.js`, `viewer/view-owner.js` | Eased camera moves; guided tour of each place; where it looks at a stop from; the one owner of the view (tour, film, ride, follow me) |
| `viewer/hud.js`, `viewer/labels.js` | Compass, scale bar, position readout, the frame of the small map with its arrow and clicks; place labels |
| `viewer/map-draw.js`, `viewer/map-math.js` (pure, tested) | The small round map, drawn from lines and turned with the view; its colours by day and night, its scale, turn and rim. Loaded when the map first shows |
| `viewer/card-patch.js`, `viewer/patch-math.js` (pure, tested) | The warm patch on the small map near a card that still lies outdoors: which card, where its patch lies, how it breathes |
| `viewer/stick-hint.js`, `viewer/stick-hint-math.js` | The hint of the move stick on a phone, and when it comes |
| `viewer/cinema.js`, `viewer/film-shots.js`, `viewer/film-bloomfield.js`, `viewer/film-plan.js` | Film: the idle screensaver; the player, its library of shots for each place as plain data (a new shot is one entry in `SHOTS`), and the planner that draws each film anew |
| `viewer/sound.js`, `sound-levels.js`, `sound-bed.js`, `sound-life.js`, `sound-walk.js`, `sound-math.js` | Sound behind the speaker button: every sound as loud as it is in the world beside the others (one table, `sound-levels.js`); beds by season, hour and place, played in random passages so nothing repeats; single calls in real trees, the running trains and Cole Hall's bell on the hour; doors, walls that dull the outside. Real recordings only, but for Screech's jump call (`viewer/sound/`, `CREDITS.md`), cut by `tools/sound/cut.py` |
| `viewer/finds.js`, `finds.json`, `finds-moments.js`, `finds-art.js` | Places that answer a walker: a moment made for four of them (practice at the music school, field lights and crowd, rink, hawk), Secret Totem and the painted rocks; no notes, nothing kept on the device; loaded after the campus |
| `viewer/surprises.js`, `rock-eyes.js`, `green-birds.js`, `birds-math.js` (pure) | One surprise in each town, its code asked for near the spot: painted rocks that stare at the walker (Montclair), starlings on the Green that close into a ball before a gliding hawk (Bloomfield) |
| `viewer/trains.js`, `trains-math.js` (pure), `train-model.js`, `train-paint.js`, `tracks.json` | NJ Transit trains on the campus's railway by the schedule of the day and Montclair's clock, with "Watch" in the menu; the track lines come from `tools/places/build_tracks.py`; `?trainclock=` and `?train=now` test it |
| `viewer/service.js` (pure), `service.json`, `live-trains.js` | Which trains stop at the station on each date, from NJ Transit's open schedule by `tools/places/build_trains.py` (run it again for a new schedule; it writes `bloomfield-trains.json` too), and how late they are, from the relay in `tools/live-trains` once its address is set |
| `viewer/away.js` | Another place in the campus's scene (Bloomfield): the campus hidden and held, the other place's ground, trees, lamps, clocks and limits, and the way back |
| `viewer/horizon.js`, `horizon-math.js` (pure), `horizon.json` | The far country that Montclair and Bloomfield share: the land out to 29 km, the plain before New York and the city's towers, in a group that neither place hides; the land of the town is left out of it. The JSON file is a net of heights for the land past the far land's edge (`tools/town/horizon.py`) |
| `viewer/far-lists.js` | Lighter triangle lists for what is far away in Bloomfield: a mesh is drawn with the lightest list whose error is under a pixel (`tools/web-export/town_levels.mjs` makes them) |
| `viewer/loan.js` | The points of a town square leave the page of a phone while the graphics chip has them, and come back from the same file |
| `viewer/town-squares.js` | Pure: which squares of Bloomfield are in, which comes next, and the lines that bring them, with their waits after a failure |
| `viewer/bloomfield.js`, `bloomfield-math.js`, `town-trains.js` (pure), `bloomfield.json`, `bloomfield-trains.json`, `models/bloomfield/` | Bloomfield: from the pictures in the menu, the start card or the search; squares of the map, those round the visitor first; NJ Transit's trains of the day at its two stations |
| `viewer/smallrooms.js`, `smallrooms-math.js` (pure), `smallrooms.json`, `models/rooms/` | The rooms behind the doors of Bloomfield's buildings and the places outdoors with things on them in both places: a small model each, loaded for a walker near its door and dropped after; made by `tools/town/rooms.py` and `tools/web-export/room_pack.mjs` |
| `viewer/cards.js`, `cards-math.js`, `chime-math.js` (pure), `card-art.js`, `card-held.js`, `card-view.js`, `card-stack.js`, `card-type.js`, `cards.json`, `card-type.json`, `models/kit/cards/`, `models/kit/fonts/` | The cards that lie in the small rooms: the pick-up, the card in front of the eye (`card-held.js` draws it, in the hand of the visitor's character, `models/walkers/hand-*.glb`, `card-view.js` has its text and buttons), the pile of the found ones, the type (`tools/kit/fonts.py`), glint, hum and chime; the found ids are kept on the device (`campus-cards`) |
| `viewer/props.js`, `props-math.js` (pure), `kit.json`, `models/kit/` | The street kit: lamps, benches, signs, parked cars, poles, bushes, drawn as instances where a square's `propList` says; made by `tools/kit/` |
| `viewer/winter-props.js` | Pure. What winter takes from the street kit: from November 10 to May 9 the hanging baskets and flowers are gone and the pots hold soil alone; evergreen shrubs stay. In the campus's beds the blossoms and the tender plants go (`TENDER`, `viewer/scenery.js`) |
| `viewer/ride.js`, `ride-film.js`, `ride-story.js`, `ending-*.webp`, `ride-math.js` (pure) | Hidden ride: board a standing train at the campus station or Montclair Heights, the film of every trip between the places, which is its loading screen (`ride-film.js`; the train of `ride-host.js` plays in it), Bloomfield station's platform; from there or from Glen Ridge ride back to the stop where you got on with a train that stands there |
| `viewer/ride-loop.js` | The train ride while a place loads at the start: a small scene of its own (train, one strip of land that repeats, the car's inside at the doors) that needs no campus tiles and runs in a worker. Checked by `tests/ride-loop.test.mjs` |
| `viewer/ahead.js` | What both places need (the character, the pictures of ground and walls, Bloomfield's code, the street props), brought one after another while the visitor chooses a place. Checked by `tests/ahead.test.mjs` |
| `viewer/ride-start.js`, `ride-host.js`, `ride-worker.js`, `ride-run.js` | Asks for the train of the start ahead of the other scripts. What plays that ride over the loading screen: the canvas and its messages on the page, the worker that draws on it, and its clock with the count of late pictures |
| `viewer/route.js`, `viewer/nav.js` | Walking directions to a place's entrance over `paths.json`, and on inside to a room over `indoor.json`; the navigation HUD (route ribbon, arrow, next turn or floor change and the one after, arrival); `viewer/nav-marker.js` is the marker over the end of the way |
| `viewer/landing.js` | Where a walker is put down, one rule for the map, the search, follow me, links and a change of mode: open ground as it is, a building without rooms from the walk before it |
| `viewer/landing-math.js` | The pure part of it: spots on the walks near a building, whether a spot is shut in, the way to look |
| `viewer/finder.js`, `find.js` (pure), `search.json` | The one search of both places: names, rooms, addresses, streets, corners, shops; it runs in the page, nothing typed leaves it. `search.json` comes from `tools/places/build_search.py` (NJOGIS address points, OpenStreetMap), loaded with the first search |
| `viewer/controls.js`, `viewer/menu.js` | The menu and the keys: one list with a row for each control (pure), and the code that draws it in the card at the bottom. A new control is a row and its function in `ui.js` |
| `viewer/out-math.js` (pure), `viewer/out.js` | What comes out on the view while it is on (the next step, "Following you", the compass, the tour), in one mechanism. A new one is a row, and its module says when it is on |
| `viewer/ui.js` | What the controls do, the search box, the start card, share link, loading display |
| `viewer/sky-bar.js`, `sky-bar-math.js` | The bar for sun and weather: time, season, weather and Now, closed until the menu opens it. A new weather or season is one row in its list; what the controls show for a scene, pure |
| `sw.js`, `viewer/offline.js` | Offline cache: the page's files by hash, model files up to a budget; registered after the first view; a page that opens is the newest release, with no reload |
| `index.html`, `style.css`, `styles/` | The static page (canvas, menu, import map) and its styles: one sheet per area, in the order of `style.css` |
| `viewer/treecards.json`, `treecards*.webp` | The cards' pictures, made by `tools/treebake/bake.mjs` from the grown trees |
| `viewer/doors.json` | One record per entrance door, merged by the site build from `models/main/doors/`; not committed |
| `viewer/clocks-math.js` | Pure. Where a clock's hands stand at a moment, and how a hand turns about the middle of its dial |
| `viewer/noise-math.js` | Pure. The random number of a cell for every value noise in the shaders (clouds, far crowns, roof clay, wet, snow), in whole numbers: one from a sine rounds another way on the two sides of a cell's edge on some phones, and shows as straight lines |
| `viewer/glass-look.js` | The look of window glass: panes with a lit room, a shop or a garage drawn in them, church windows, and real glass where rooms stand behind it, with the light in those rooms |
| `viewer/ground-look.js` | The look of the ground and of every surface with a picture: land, woods and streets (`canopy`), pictures and wear (`texturize`), painted markings (`setPaint`); `look.js` dresses materials with it |
| `viewer/surfaces.js` | Pure. The kinds of surface, one row each: picture, tone, roughness, weather and wear, and which material is of which kind |
| `viewer/library-math.js` | Pure. Draws two pictures of the library: a row of books 0.32 m high and the carpet in tiles |
| `viewer/terrazzo-math.js` | Pure. Draws the picture of the polished floors inside the college: a grey ground full of small long chips |
| `viewer/mix-math.js` | Shader text. The picture of the asphalt without a visible repeat, and the road paint on it that wears (`mix` in `viewer/surfaces.js`) |
| `viewer/wear-math.js` | Shader text. What use and weather leave on large surfaces, from the place alone and without a picture: the patches of a lawn, the cracks, repairs and oil of a street, the age and dirt of a flat roof |
| `viewer/haze-math.js` | Pure. Aerial perspective: how much colour survives a distance, the haze colour from the sky |
| `viewer/triplanar-math.js` | Pure, with its GLSL. Which sides of a surface the ground and wall shader reads its pictures from |
| `viewer/land-math.js` | Pure. How a piece of the land round the campus is drawn and hit: by the size of the whole mesh it is cut from; and whether a mesh is big enough on the screen to be drawn |
| `viewer/farview-math.js` | Pure. Where the far view's maps lie in the viewer frame, how a cover share becomes crowns, and the far ground's colours |
| `viewer/house-windows.js` | Lays the grid of windows (`house-math.js`) on a mesh of bare walls, for the wall's shader: the campus's far houses and the land past Bloomfield |
| `viewer/crest.svg` | The university's crest: the icon file of montclair.edu, unchanged (README.md "Licence"). Never redrawn or recoloured |
| `viewer/sky-math.js` | Pure. Sidereal time, star coordinates to the local horizon, the moon's position and phase, star colour |
| `viewer/pose-math.js` | Pure. Where a move to a place ends: target on the ground, camera above the ground or roof under it |
| `viewer/flight-math.js` | Pure. The soft flight limit around the campus |
| `viewer/tree-chart-math.js` | Pure. The chart of the trees that are drawn: where leaves lie, and where the ground needs no painted crowns |
| `viewer/trees-math.js` | Pure. What a tile's file says of a tree as one record; far-field trees grouped in ground cells |
| `viewer/pick-math.js` | Pure. How far past the edges of the picture a pick of trees looks, more the way the camera turns, and until when it holds |
| `viewer/street-math.js` | Pure. The street map of the land past campus, read for a point of the ground, so that no grass stands on a street |
| `viewer/tuft-math.js` | Pure. The grass tufts near the camera: each at a place of its own in the world, what is known of the ground there |
| `viewer/footing-math.js` (pure), `viewer/footing-glsl.js` | What ties a walking character to the ground: the patch under its feet and the shadow that the lamps, and on Low the sun, throw of it; shader text in every Standard material, no map and no light |
| `viewer/shadow-math.js` | Pure. Where the box of the shadow map lies, how wide it is, when it moves; what stands in the scene, when a view rests |
| `viewer/treecards-math.js` | Pure. Which picture a card shows, which one a land-cover tree borrows, the green of each species |
| `viewer/rooms-math.js` | Pure. Interior volumes, the camera's floor, which room labels show, rooms as search places |
| `viewer/nav-math.js` | Pure. Progress along a route, its turns, their words and what stands by them, the arrow's angle, the marker's place |
| `viewer/route-math.js` | Pure. The path graph, snapping to it, A* to a place's entrances, walking time |
| `viewer/walk-line.js` | Pure. The smooth line that a person walks along a route, for the ribbon, the small map and the turns |
| `viewer/indoor-math.js` | Pure. The indoor graphs, the walk inside a building, the route to a room |
| `viewer/ground-math.js` | Pure. What counts as walkable ground, and the scan down to it (world.groundAt) |
| `viewer/follow-math.js` | Pure. Phone orientation to a view direction, GPS fixes to a smooth track, magnetic declination, the course check (#271) |
| `viewer/cinema-math.js` | Pure. The film's shots made from the campus data, poses, the train, idle gate, restore |
| `viewer/shot-math.js` | Pure. A planned camera move: splines walked by length, eased speed, lenses; the teaser uses it too |
| `viewer/geo.js`, `sun.js`, `schedule.js`, `permalink.js`, `places.js`, `cat.js`, `tone.js`, `texshare.js`, `*-math.js` (`rooms`, `pose`, `flight`, `shot`, `house`, ...) | Pure logic, unit tested in `tests/` |
| `viewer/fetching.js`, `hold.js` | Downloads (stall limit, retries; `bring` for what nobody asks for twice); what waits until the first view is done on the lite profile |
| `viewer/fit.js`, `bitmap.js`, `canvas-texture.js`, `compile.js` | Texture size limits for phones; images decoded before their first draw; small textures drawn on a canvas; shader compiles that always settle |
| `viewer/sky.js`, `stars.json` | The night sky: bright stars and the moon where they are |
| `viewer/startup-profile.js`, `startup-error.js` | Picks the startup profile without identifying the device; the error when the renderer cannot start |
| `viewer/tips.js` | Names of the icon buttons on hover or hold |
| `viewer/canopy.json`, `canopy.webp`, `farcover.json`, `farcover.webp` | The far view's tree and land cover maps, built by `tools/farview/` |
| `viewer/facts.json` | Short lines for the end of a trip film (`ride-story.js`), checked by `tests/facts.test.mjs` |
| `viewer/words.json`, `models/kit/words.webp` | The sheet of street names and made-up license plates of the street kit, written by `tools/kit/words.py` |
| `viewer/rooms.json` | Room numbers and interior volumes, built in the site build by `tools/places/build_rooms.py` from `blender/scripted/<area>/interior.json`; not committed |
| `viewer/indoor.json` | The walking graph inside each building with rooms (doors, corridors, stairs, lifts), built in the site build by `tools/places/build_indoor.py` from the same plans; not committed |
| `viewer/places.json` | Place names from OpenStreetMap, built by `tools/places/build_places.py` |
| `viewer/map-campus.json`, `viewer/map-bloomfield.json` | The small map's lines of each place: streets, walks, tracks, water, green and building outlines, built by `tools/places/build_map.py` from OpenStreetMap and Bloomfield's plan |
| `viewer/paths.json` | Walkable path graph (OSM) with slopes (3DEP) and building entrances, built by `tools/places/build_paths.py` |
| `tools/viewer-test/poster.mjs`, `viewer/poster-*.webp` | The stills behind the loading screen: six of the settled opening view with the trees of summer, autumn and winter, wide and tall, rendered from a built site. Render them anew when the opening view looks different (AGENTS.md rule 9) |
| `viewer/place-*.webp` | The two small pictures of the start card, one for each campus, shot from `tools/viewer-test/poses/places.json` |
| `viewer/walker-*.webp` | The round pictures of the Walk as buttons, drawn from the models by `tools/walker/portraits.mjs` |
| `viewer/paths-blocked.json` | The path edges a walker cannot follow on the model (a bank, a gap), which no route takes; written by `tools/viewer-test/routecheck.mjs` |
| `viewer/paths-bloomfield.json`, `viewer/paths-blocked-bloomfield.json` | The same two files for Bloomfield |
