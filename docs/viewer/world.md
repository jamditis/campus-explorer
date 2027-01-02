# Tiles and the world

## `world`

```js
world.tiles                      // [{ file, center: [x, z] | null, bytes, state, root }]
world.raycast(origin, dir, far, { builtOnly, bigOnly, glass })  // -> { point, normal, distance, object } | null. World space. Solid meshes only.
                                 //    builtOnly: use only BVHs that already exist (never stalls a frame, may miss)
                                 //    bigOnly: wide surfaces only (ground, paving, roofs)
                                 //    glass: a pane stops the ray too
world.groundAt(x, z, fromY, opts) // -> y | null. The walkable ground: the first surface at or below fromY (default: above everything)
                                 //    a person can stand on (viewer/ground-math.js: normal y at least 0.45, not a tree's bark or branches).
                                 //    Every ground-height lookup goes through it; the walker's collision (player.js) uses raycast. A read for a walker starts CLIMB (1.5 m) over its feet,
                                 //    so a roof, a wall top or a canopy over the point is never reached
world.groundsAt(x, z, opts)      // -> [y, ...]. Every walkable surface at (x, z), highest first: ground, deck levels, floors, landings, a flat roof
world.topAt(x, z, opts)          // -> { y, ny, name, mat, cat } | null. The first surface from the sky down at (x, z): object and material names
world.roughGroundAt(x, z)        // -> y | null. The same where the full tiles are not in: on the last level of the square, within 1 m (labels, the readout, the end of a flight)
world.pick(clientX, clientY)     // -> same as raycast, through the camera; `rough` where the full tiles are not in: on the last level of the square then, within 1 m of the real surface
world.pickSure(clientX, clientY) // -> a promise of the same after the squares of a town that the ray could miss are back in the page (Walk from a view above, a double tap); false when they do not come
world.isLoaded(x, z)             // -> true when the tiles that cover (x, z) are in the scene, or failed 3 times in a row (they are still retried). In Bloomfield this, isReady and prioritize answer for its squares (viewer/town-squares.js)
world.bringRound(x, z, r)       // -> a promise: true when what a walker meets there is in the page, false when a part of it does not come: then nobody goes there. In Bloomfield: the square under the spot, and those within r metres whose points are out (viewer/loan.js). On the campus always true: ask isLoaded
world.isReady(x, z)              // -> true when the tiles that cover (x, z) are in the scene (not only settled after failing)
world.addSolid(mesh), removeSolid(mesh) // a mesh outside the tiles (the finds' art, a standing train) that the walker and rays collide with
world.viewState()                // -> { ready, loaded, total }: the centred tiles in the camera frustum, all in (themselves, or their square stands without them as well as it will, also where the cap of a phone leaves no place for a finer level, or settled; a square's shrub leaves never hold it, shownInView in schedule.js) and their bytes
world.viewWaiting()              // -> { paused, pumping, urgent, tiles }: what holds viewState().ready. urgent: how many tiles are asked for first; tiles: each one in view not shown (`waitingTiles` in `viewer/schedule.js`). The smoke test prints it when the first view is late (#620)
world.prioritize(x, z)           // -> load the tiles that cover (x, z) next, and keep them for a minute after the last ask and the last of them came in, whatever the ring says
world.pictures                   // -> { files, here, sent }: shared image files in use, textures whose picture the page still has, and those whose picture only the GPU has
world.startIn()                  // -> a promise: the squares round the walk's start are in, or have failed. Before the opening view stands it brings them ahead of that view's levels
world.warm(x, z, radius)         // -> a promise: every BVH within the radius built, 6 ms in a task
world.updateLevels()             // -> show in each cell of the campus what is right from here of what is in memory, and ask for what is missing; true when something changed
world.squares                    // -> the campus's squares: { at, tiles, errors, cells: [{ q, box, now }], files: [{ file, k, root }] }; `now`: 0 the full tiles, 1 to 3 a level, -1 nothing yet
world.levels                     // -> the files of the levels: { in, loading, waiting, cut, held, cap, land } (two counts, names, names, bytes, bytes); loading and waiting count those of the land too, land: how many of its pieces draw each level, the tile's own first
world.refit(obj)                 // -> collision boxes of the meshes under obj brought to where they are (doors.js after a leaf moves)
world.profile, world.whole       // 'lite' or 'full'; whether every tile is asked for, not only those near the visitor
world.loadAll()                  // -> every tile, for good; on lite also the one change to full (full versions of the light ones)
world.foresee(views, { only })   // -> bring what the film or the tour is about to show: [{ position, target, fov, later, around }] in place of the last ones (later: 1 the next shot, 2 what
                                 //    comes after; around: the ring round that place, not the picture alone; only: nothing beside those and the picture on the screen is needed). A phone does without
                                 //    In a town (away.js): the squares that the views show come before the others
world.foreseen()                 // -> true when what those views need, but for the later ones, is in or will not come (failed, or no place under the cap)
world.groundFor({ position, target, fov }) // -> a function: whether something stands in all that this camera sees; it asks for the last detail level where nothing does
world.load({ place })            // `place`: what the visitor chose on the start card, or a promise of it. Until then no tile comes; with 'bloomfield' the campus rests, and comes with the way back
world.rest(on)                   // -> while on, nothing of the campus starts to load but what is asked for by name: another place has the line
world.early(x, z)                // -> a promise: the tiles over (x, z) are fetched and unpacked while another place is shown, for the way back; fails when one does not come
world.bringHorizon()             // while another place is shown and its own land is in: the files of the far country that both share (viewer/horizon.js) come, if they are missing
world.sendGuest(root, wanted)    // -> a promise: the shapes and pictures of a root of another place are on the graphics chip, in steps (upload.js)
world.stow()                     // on a phone, while another place is shown: what only the campus shows leaves the graphics chip, in steps
world.unstow(inTurn)             // -> a promise: all of it is there again; inTurn(job) does one piece of the work when its turn comes
world.near                       // { ring, cap, held, waiting, cut }, or null when every tile stays: metres round the visitor within which the tiles are in full, the most and what
                                 //    the tiles in memory hold (bytes), the files asked for and not in, and those within the ring that find no place under the cap (viewer/near-math.js)
```

Leaf cards and instanced meshes (trees, lamps) are not solid (trunks stop a walker by their records: [walking.md](walking.md)), nor are handrails that are fixed to a wall (`HANDRAIL` in `viewer/solids-math.js`, by the name of the material: a build names them `handrail`); a railing that guards an edge is. Rays and picks pass through glass, except a ray with `glass`. For the walker, glass is a wall, inside a building with rooms too: its entrance doors open (`doors.js`) and the doors inside stand open in the model. With no interior volumes (`?interiors=0`, a failed `rooms.json`, or before it arrives; read at each contact) all glass stays open. Instanced meshes, instanced window glazing among them, have no collision at all.

The solids are filed by ground cell of 32 m (`viewer/solids-math.js`), so a ray, a push of the walker's capsule or a check for unbuilt collision tests the boxes on its way and not all 8,000. A collision tree (BVH) is made of at most 3,000 triangles (`PART_TRIS`): a bigger mesh comes apart into compact parts the first time something needs its tree, a mesh of more than 60,000 triangles (`SPLIT_TRIS`) when it arrives, and each part has a tree of its own, so one is built only where someone is. A hit still names the mesh of the tile. Trees are built at three times: ahead of a walker, 3 ms in a frame, for what comes next within 60 m on the way (`buildAhead`; the sides count three times as far, what lies behind six times); in idle time, within 250 m of a view that has stood still for 400 ms (`warmIdle`); and when a ray or a push without `builtOnly` meets one that is not there yet. A flight builds none.

### The first picture

A visit that opens on the start card gets the scripts, and then what it chooses (docs/STATE-MACHINES.md "Opening poster"). One that opens on the view from above gets, in this order: the scripts in one trip (`tools/web-export/preload.mjs`), the ground, the detail levels that the view is drawn from and, beside them on a phone, the light town; then the picture. The full tiles round the walk's start and the levels out of view follow. A visitor who asks to walk before that gets the full tiles at the start first (`world.startIn`), then those ahead beside the levels. The maintainer asked for a faster and smoother viewer with no loss of quality (28 December 2026, recorded in [#727](https://github.com/jamditis/campus-explorer/pull/727)).

Measured on 28 December 2026 in headless Chrome with the draw calls left out, the median of three visits with an empty cache:

| | Line | First picture | Downloaded until then |
|---|---|---|---|
| Phone (412 by 915, lite) | 10 Mbit/s, 100 ms | 19.6 s | 19.9 MB |
| Laptop (1440 by 900, full) | 50 Mbit/s, 25 ms | 11.4 s | 35.1 MB |

### Tiles near the visitor

The viewer holds the tiles near the visitor in full and lighter levels of the rest, on a phone (the lite profile) and on a computer (the full one), by one rule (`viewer/near-math.js`, "Detail levels" in [campus.md](campus.md); the states are in [STATE-MACHINES.md](../STATE-MACHINES.md), "Tile loading"). Near is a distance, the ring, and the tiles together stay under a cap in bytes. The levels have a cap of their own:

| | Profile, `navigator.deviceMemory` | Ring | Cap | Levels |
|---|---|---|---|---|
| `SMALL` | lite, under 8 GB or not reported (every iPhone) | 120 m | 300 MB | 200 MB |
| `LARGE` | lite, 8 GB or more | 200 m | 600 MB | 260 MB |
| `DESK` | full, not reported (Safari, Firefox) | as far as this screen shows the full tiles, and 20 m | 900 MB | 400 MB |
| `ROOMY` | full, 8 GB or more | the same | 1,350 MB | 500 MB |

- **The ring of a computer** goes by the screen, for a square is drawn in full nearer than its level 1 is half a pixel off: on foot 192 m on a picture 1,080 pixels high, 240 m on 1,350, 384 m on 2,160; in orbit 278, 347 and 556 m. It lies round the eye, in orbit too, so all that the eye needs is in. A long lens (under 50 degrees, the film) counts for what it looks at only.
- **The caps of a computer** (counted with `node tools/viewer-test/nearcount.mjs SITE` from the files of 26 December 2026, for places on a grid of 40 m over the campus; count again when the campus has grown): a ring of 260 m holds 618 MB at half of them, 1,031 MB at nine of ten, 1,305 MB at the worst (x 20, z -900). The whole campus is 493 files, 105 MB, and 2,949 MB in memory; the ring at the start plaza, 164 files, 52 MB, 941 MB. A tile that finds no place is drawn from level 1. On foot on 1,350 pixels that happens at 22 % of the places under the cap of 900 MB and at none under 1,350 MB; on 1,800 at 42 % and 9 %; on 2,160 at 55 % and 22 %. Such a square is off by 0.71, 0.94 and 1.13 pixels at most under 900 MB, by 0.6 and 0.72 under 1,350 MB, where half a pixel is the rule. Measured in a browser on the campus of the day before, an eighth smaller, with caps of 900 and 1,200 MB (1,350 pixels, the still view after 60 jumps over the campus on foot, in flight and in orbit): no square in view is more than 0.6 pixels off or empty, under either cap.
- **On the way.** A computer has six tiles on their way at once, a phone three, by the metres that brought them into the choice: what is nearest to the visitor or to the place 5 s ahead comes first (`loadOrder`). While the opening view still waits for the town round the campus (from above), a computer has three on their way too, so that they do not take the line from it. Counted with the viewer's own rules on a clock, tiles and levels on one line of 50 Mbit/s, for a picture 1,350 pixels high at 60 a second: walking and running no square is more than 0.65 pixels off, at 40 m/s one is in 3 % of the pictures, by 0.8 at most.
  At 120 m/s 68 % of the pictures have one, 16 % one that is more than 2 pixels off, and the worst is 14; with the files already on the device 22 % and 0.1 %, the worst 2.9. A slower machine takes them in more slowly, for each picture sends 4 MB: at 20 pictures a second and 40 m/s it is 7 %, at 13 pictures 31 %, and 4 % have a square more than 2 pixels off. The clock is kinder than a browser: the same flights in one, with the graphics chip left out, on four slow processor cores and about 20 pictures a second, have a square more than 0.65 pixels off in 13 % of the pictures at 40 m/s, 1 pixel in 7 % and 2 pixels in 0.4 %; at 120 m/s, straight after the opening, 60, 57 and 43 %.
- **Every tile** comes, and stays, after Load full campus (under About in the menu; `world.loadAll`), with `?all` in the address (tools that need the whole campus ask so), and on a campus without levels. On the lite profile, `?all` and a campus without levels keep the ring. `?tiles=N` (tests) loads a small part of the campus round the start (`nearestTiles` in `viewer/schedule.js`), with no detail levels.

- **What counts.** The arrays of a tile's geometry twice (the page keeps them beside the graphics chip's), its pictures once, decoded at the size they are drawn from and with their smaller copies, and a picture that tiles share once for all of them (`contentsOf`). Before a tile was ever in memory its bytes and the number of its shared pictures give a guess (`guessContents`). Not counted: the land, the town and the trees, which stay whatever the visitor does, and collision trees. A file of levels 1 and 2 counts its geometry once: it leaves the page when the graphics chip has it.
- **Where the caps come from.** Safari reloads a page that holds too much, so a small phone holds no more than it did under the rule before, the nine nearest files and two more left in memory: that rule came to 321 to 329 MB at its worst place. Under the small cap the nearest tile that finds no place is 80 m from one who stands and 76 m from one who walks, on a way round the campus; the squares ahead share the cap, so at a run of 12 m/s it is 66 m and on a flight of 40 m/s near the ground 37 m, each at a few places. The ring of 200 m comes to 499 MB at the most for one who stands (at x -40, z -320) and to 510 MB with the place ahead of a runner; what stays in behind them comes on top, up to the large cap. Measured on the tiles of 24 December 2026.
- **No place under the cap.** The nearest tiles come first, and the first that finds no place is the last to be asked for: a level of its square stands. `node tools/ci/phone_tiles.mjs` fails when what stands on one square alone comes to more than the small cap.

### To the graphics chip

three.js sends a mesh and its pictures in the first frame that draws them. So the first turn round on the plaza sent 37 MB in one frame on a phone and 156 MB on a laptop (counted on a WebGL context that only counts, `tests/fake-gl.mjs`), and the view stood still for it. `viewer/upload.js` sends all of a tile before the tile joins the scene, in steps (the pace is in [STATE-MACHINES.md](../STATE-MACHINES.md), "Tile loading"); a level of its square, or the land, stands until then. A picture goes by `renderer.initTexture`. A mesh goes by one draw of the mesh itself into a target of one pixel, with one plain material that reads what the tile's materials read and puts every corner out of the view: three.js has no other way to send it, and no shader of the tile is built for it. That draw has a scene of its own, without light, shadow or cover, and leaves `renderer.info.render` as the last picture set it, all but the frame number.

- What goes this way: full tiles, detail levels, the light town, and the squares of Bloomfield that the visitor sees on arrival (`sendGuest`). What does not: the trees, the grass, the category textures and maps of `look.js`, trains, finds and the later squares of Bloomfield, which go in the first frame that draws them.
- A tile goes to the chip as it arrives, also one whose square still stands in a level, so a turn finds all of it there. Its pictures leave the page for it (`viewer/pictures.js`): with the whole campus in, the page holds 1 MB of decoded pictures and 2.3 GB have gone to the chip, where 1.1 GB waited in the page and 1.1 GB had gone after a turn round at the start. The sum is the same but for the smaller copies of the pictures; a graphics card with memory of its own holds twice as much.
- A picture larger than 1024 x 1024 is more than a step and goes alone. Only the full profile has such pictures: 140, the largest 20 MB.
- A part of a page (next section) is written into its page by the same line. It counts 4 kB at the least, another mesh 32 kB.

**The campus leaves a phone's chip while Bloomfield is shown** (`stow`): 226 MB less than the 641 on Broad Street. Nothing of it may cost a download on the way back:

- Pictures (`pictures.stow`): those of the tiles and levels. The paint sheets of `look.js` and the land and street maps stay (73 MB): some go up in one piece of more than 20 MB, which holds the film of the way home. The page reads the packed file of each first (`gather`), and only then does the picture leave the chip: one whose file does not come stays there.
- Shapes: the pages of `viewer/parts.js` whose parts are all of the campus, and single meshes, where the page still has their numbers (`staysHere`). The numbers of a level have left the page (`lendShapes`), so a level stays on the chip.
- What something outside the campus wears or uses stays (`worn`, `used`).
- A lost context brings back what is shown; what is stowed waits for `unstow`.

### One draw for many parts

A view of the campus holds thousands of plain solid meshes with hundreds of materials. Each was a draw of its own, with its material set anew, and that was most of the work of a picture for the processor. When the colour, the roughness and the share of metal are left out, those materials are of about 80 kinds. `viewer/parts.js` puts the points of all meshes of a kind into the same buffers, a **page**, and one draw (`WEBGL_multi_draw`) shows those that the camera sees.

- **The picture is the same.** The three numbers lie in a table (256 colours, a small float texture), and each point names its entry. The pages of a kind share one table and so one material; a kind with more colours gets another. The shader takes them from there and does the same sums. The points are written where they stand on the campus, in the numbers that the tile has.
- **What is a part** (`canBePart`): a mesh with one solid `MeshStandardMaterial` that wears no picture of its own, stands still and is not turned. What stays a mesh: glass, leaves, lamps, what moves in its tile (the leaves of doors, the hands of the tower clocks), signs and paint sheets, instanced copies, everything that sets its own `onBeforeRender`.
- **What a kind is** (`lookOf`): the text of every property of the material but those three, the key of its shader program, and the uniforms of its hook. A uniform object that the hook hands out again each time counts as itself, so what `look.js` changes for all (weather, wetness, season) reaches the page; one that it makes anew counts by its value. A property that is a function makes the mesh stand for itself.
- **The mesh stays in its tile** and holds the state: `visible` (the cull of `look.js`, on the tile or on any parent), `castShadow` and the layers (`land-levels.js`) say each time what is drawn. Rays, collision and names work on it as before. No camera draws it: its layers answer only to one who asks for all of them, so a `Raycaster` that must meet it needs `layers.enableAll()`.
- **For new code.** To change the colour of a tile's material after the tile is in the scene does not reach the page; put a new material on the mesh and call `app.parts.again(root)`, as `setInteriors` does. A walk over the scene meets both the meshes and the pages (`userData.page`): leave the pages alone and set `visible` on the meshes.
- **Near to far.** The pages are drawn before all other solid things, by the nearest middle of their parts in the view (`setOpaqueSort`), near to far up to 80 m (`CLOSE`), so that what stands behind is hidden when its turn comes and its colour is not reckoned. The order counts: measured at the plaza, each pixel of solid things was shaded 2.2 times with the pages in three.js's order, 1.6 times before there were pages, and 1.5 times near to far. Beyond 80 m the pages of one material come one after the other, where the nearest of them stands, so that three.js sets it once: on the quad 87 materials in place of 213, with no pixel shaded more often; by material over the whole way it was 8 % more. Inside a small room it can be more than with single meshes, as a page spans near and far things.
- **Without `WEBGL_multi_draw`** each run of parts is a draw of its own, still with nothing set anew between two.

On High the pass that draws the normals for the soft shadows in corners draws the picture again with one material for all. `viewer/again.js` gives it what three.js listed for the picture just drawn, pages too, in a scene of its own: no second walk over the objects of the campus, and nothing hidden and shown again. What it leaves out: see-through things, points and lines, the sky, the trees' cards and crowns.

Two things keep three.js from working a shader program out anew in each picture. A see-through sheet with two sides (fence fabric, netting, stains) is drawn once (`forceSinglePass`), not back and front. And instanced meshes stand together in the order of drawing, since that pass shares its material between them and the others.

The tests (`tests/parts.test.mjs`) draw into a stand-in that only remembers. Compare pictures of a new kind of material with the viewer before it: they must be equal.

## Flight limit

The camera can fly well beyond the campus but not out to the far stand-ins (New York's towers hold only the faces that show from the campus and from the air over it, up to 600 m high and 1.9 km out).
`viewer/flight-math.js` derives the limit from the manifest: the box of the campus tiles (`FRAME` in `viewer/schedule.js`: not the highway's tiles beyond it, which run to the edge of the near land; the overview leaves them out too) grown by `MARGIN` (1000 m) sideways, cut back to `SKIRT_INSET` (150 m) inside the far-field skirt (`landcover.half`, 2000 m from the origin, so its edge does not come into view at the side; today this cuts the north side to 250 m past the campus tiles and the east side to 730 m), and a ceiling `CEILING_SPAN` (1.25) campus spans over the campus floor, above the top view (1.05 spans). Today: x -1640..1850, z -1850..1640, ceiling about 2800 m over the floor. In Bloomfield the sides are those of its squares (`limit` in `viewer/bloomfield.json`) and the ceiling is as many widths of the town over its lowest ground (`ceilingOver`): 1633 m.
In fly mode the outward part of the velocity slows over the last `SOFT` (250 m) before the limit, so the camera eases to a stop and slides along the limit; motion back toward the campus is never slowed. Everything else (orbit zoom and pan, eased moves, share links that point outside) is clamped to the limit each frame. Walk mode needs ground, so it needs no tighter limit.
