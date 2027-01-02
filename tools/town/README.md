# Town kit

Makes a part of a town from public data: ground, streets, walks, lots, trees and every building, in the materials of the campus. A place is a folder here:

| Place | What it is |
|---|---|
| [`bloomfield/`](bloomfield) | Bloomfield, with the university's campus there, the green and the stations |

## A place's folder

| File | What it holds |
|---|---|
| `place.json` | Its `name`, its `title`, the `mark` its nodes start with, its `origin` (metres of the campus's frame) and its `box` (metres of its own frame). `square` (metres): the side of the squares of the map that get a file each. `joined`: `{id: [ids]}`, outlines that stay whole although the scan has several houses in them, because a module draws those, with the houses beside them that it does not draw. `turned`: `{id: degrees}`, houses whose wings hide the direction of their walls. `gone`: `{id: what is there}`, outlines where somebody saw no building. `sheds`: `{id: [x, y, width, depth, degrees, eaves, rise, kind]}`, small buildings that the scan has no roof for, measured on the aerial; `kind` a roof of `roofs.py` |
| `plan.json` | Written by `plan.py` from the evidence |
| `grades.json` | Written by `grades.py` from the scan (optional): the levels of the streets, every four metres at five places across |
| `far.json` | Written by `far.py`: the country round it, to 1.8 km (optional). A body of it that a module of `hand/` covers stays out |
| `gaps.json` | `known`: the gaps that `gaps.py` finds and `shut.py` does not close, `[x, y, lowest, highest]`; take a row out when it is closed |
| `looks.json` | What each known building looks like, by its OpenStreetMap id, with the source; of a house also `parts`, `dormers` and `chimneys` where they are known better than from the scan, `bay` (metres from window to window), `storeys`, `shutters` (their colour) and `sills` (stone over and under each window) |
| `looks/SX_SY.json` | The same as `looks.json`, for one square of the map (160 m; square 0_-3 begins at x 0, y -480). A building stands in one file only |
| `hand/NAME.py` | A building made by hand, found by its place in this folder: `ID` or `IDS`, `build(m, p)`, and `footprint()` where the plan's outline is not the ground it covers; optional `plaza()`, `green()` and `sheets()`: its walks, where the plan's ground beside it is lawn, and where it lays a thin sheet (a drive) over the ground |
| `trades.json` | `[x, y, word]`: the trade of each shop on OpenStreetMap (optional), for the boards that nobody read |
| `rooms/NAME.py` | The room behind a door of `hand/NAME.py` (optional): `KEY`, the door's name, and `room(p)` (see "A building with a room") |
| `stalls.json` | The painted rows of stalls in the car parks, each read on an aerial photograph as seven numbers (optional; the place's `own.mend` lays them, in Bloomfield with `stallrows.py`). Without it `plan.py` lays rows by rule |
| `years.json` | When each building was built, by its id (optional): what no look says follows the year and the width (`looks.py` `usual`), UNVERIFIED |
| `own.py` | What is particular to the place: `OWN` (buildings the kit leaves out), `holes`, `plaza`, `NEAR` (metres from the route within which bars and rails are drawn), `stalls` and `green` (optional: painted lines of parking stalls, and where a yard of the plan is lawn), `forecourts` (optional: filling stations, paved from wall to walk), `raised`, `build`, `place` (what the viewer needs to know), `ROUTE` and `CENTRE` (where the most detail goes); if it needs them, `GROUND` and `FAR` (other colours of the ground and of the far country) |

## The kit

| File | What it does |
|---|---|
| `plan.py` | The survey and the map as one plan (needs the evidence folder) |
| `far.py` | The country round it (needs the evidence folder). `far.py PLACE EVIDENCE lanes` writes only the streets beside the town new, from `far/m*.osm`: they go on for 400 m |
| `horizon.py` | The land farther out that the campus's far land leaves open, as a net of heights (`viewer/horizon.json`; needs numpy, pillow, pyproj and the network) |
| `build.py` | Entry point: the place's folder to raw models, one for each square |
| `looks.py` | The usual looks of buildings that `looks.json` does not hold (UNVERIFIED) |
| `roofs.py` | The planes of a sloping roof from the survey's heights: gables, hips, mansards, flat tops (pure) |
| `houseplan.py` | A house as parts, each with its own roof, from its outline and the survey (needs the evidence folder) |
| `houses.py` | A house as faces: siding, windows, doors, porches, eaves, chimneys |
| `cover.py` | Lawn, drives and yards from the aerial and the scan's brightness; a tree weakens the scan's light, so under it the strongest returns count (needs the evidence folder) |
| `verges.py` | The strip of lawn between a street's curb and its sidewalk, and the walk where the scan shows it (needs the evidence folder) |
| `strips.py` | Private drives as strips with parallel edges, square to a wall or a walk near them, in place of the survey's patches; a drive from each garage door that has none to the street. The courts of the college and of civic buildings stay as they are. Where such a drive lies is a guess (UNVERIFIED) unless `drives.py` of the place draws it from the aerial |
| `paving.py` | The faults of the ground as classes: `faults` lists them for a whole town (crossings in each other, corners that are no arc, steps in the edges of drives, slits and blots of lawn, drives and walks that end before they arrive, loose paint), `mend` takes them out before the ground is drawn. A build of a whole place prints what is left |
| `dips.py` | Where the curb goes down: before drives and at crossings; the plates and covers on the drawn ground; the joints of the walks |
| `treebeds.py` | Trees that the survey has in the paving: to the lawn beside it, or into a bed of soil at the curb with 1.2 m left to walk |
| `ages.py` | Lists the buildings whose newest picture is of a year or before, for a check against newer ones |
| `grades.py` | The level of each street and its walks, measured on the scan's bare ground (needs the evidence folder). The plan's net of ten metres is too coarse for a street beside a bank. `Plan.z` takes the street's level on its paving and the net's away from it |
| `brook.py` | A brook between its walls, measured on the scan (`python tools/town/brook.py PLACE EV` prints the runs for the place's `water.json`), its footbridges (`footbridges`: the map's path over the water; the form is a guess), and swimming pools |
| `forms.py` | Towers, cones, columns and pillared fronts for known buildings (pure) |
| `frame.py` | A frame of its own for one known building: walls with round-headed ways through them, bars, fences, sheets (pure) |
| `cuttings.py` | Streets over a railway or a freeway: the track's height under a bridge, and the bridge's outline; the ramps at a freeway's side, where its surface goes over into the street's (pure). A bridge that the scan of the ground leaves out comes from the place: `bridges()` and `level()` of `own.py` |
| `bloomfield/landmarks.py`, `techcenter.py`, `westminster.py`, `collegehall.py`, `library.py`, `quad.py`, `halls.py`, `talbott.py`, `hall225.py`, `windows.py`, `garden.py`, `gymnasium.py`, `stjohns.py`, `grounds.py`, `station.py`, `stationbridge.py`, `stationstairs.py`, `glenridge.py` | Bloomfield's towers and halls, a street side measured on a photograph (`by_hand` in `looks.json` keeps the kit's windows off sides longer than that, with `open` its wall too; measure with `tools/evidence/wall_photo.py`), and the two stations from the scan's measures; `own.py` calls them. `curves` in `rails.py` lays the map's two tracks on one even curve each, along the platforms of the scan; `mend` in `own.py` calls it. `level` in `own.py` corrects the ground where the plan's net is too coarse (a retaining wall) |
| `bloomfield/openings.py`, `churchgreen.py`, `oldlibrary.py`, `esplanade.py`, `towngreen.py`, `parkchurch.py`, `sacredheart.py`, `civic.py` | The town center: walls with openings of any outline (round, pointed, circles) with their glass, tracery and dressed stones; the Church on the Green from its measured drawings of 1934; the library of 1927 with its paving; the green's walks and monuments (`redraw` in `own.py` replaces the survey's ground there); Park United Methodist Church; Sacred Heart Church; the town hall, the post office and the fire headquarters |
| `bloomfield/hand/seibert.py`, `knox.py`, `park1.py`, `austin.py`; `bloomfield/houseparts.py` | Seibert Hall with the bell, Knox Hall, 1 Park Place with the college's sign, and 19 and 23 Austin Place, measured on photographs; and the parts of wooden houses they share: cased windows, shutters, hipped and gabled roofs, dormers, balustrades |
| `facade.py` | Walls with openings: bays, floors, windows, storefronts, cornices (pure) |
| `frontwalks.py` | The walk from each front door to the pavement or a drive, laid with the ground; a door without one has a named reason (pure) |
| `sides.py` | The openings of a building's sides as its look says them: kinds of windows and doors, casings, heads, sills (pure) |
| `doorway.py` | A doorway that a walker goes through: the hole in the wall, and two leaves of boards or of glass that the viewer opens (pure) |
| `shaped.py` | Shapes in a frame that stands any way (boxes, beams, wheels, turned bodies, lofts), for machines, boats and furniture (pure) |
| `fitted.py` | The furniture, partitions and doors of Montclair's interiors (`blender/scripted/interior.py`, `fitout.py`) in a town's rooms, without Blender |
| `things.py` | Things that somebody left on a bench or a ledge outdoors, for the modules in `rooms/` |
| `montclair/` | The places with things on them on the campus in Montclair, outdoors and on a board indoors: `place.json` and `rooms/` only, without a plan |
| `wall_art.py` | The web files of the anniversary picture in room 2012 and of the label beside it, from the full picture, which is not in the repository |
| `rooms.py` | The rooms of a place's `rooms/` to raw models, one for each |
| `bloomfield/canalboat.py` | A boat of the Morris Canal in the car that carried it up an inclined plane, whole or as a model |
| `bloomfield/noticeboard.py` | The notice board on the lawn at Broad Street with its drawn poster |
| `entrances.py` | Steps, rails, urns and a flat stone front at the door of a flat building (pure) |
| `crowns.py` | No branch and no trunk in a house: each tree against all that is built, with the outline that the viewer grows it to; a tree that meets a wall steps away, grows narrower or goes, and a length of hedge or fence with a trunk in it goes too |
| `trunks.py` | No tree on a drive, a parking lot, a curb, a track or a brook: it goes to the nearest lawn within 6 m or is taken out. Then each trunk gets its foot on the ground as it is drawn |
| `loose.py` | Finds what hangs in the air: a part that touches nothing that stands on the ground is printed, and the build ends with an error |
| `outward.py` | Finds closed bodies whose faces point into them, which look hollow; the build prints them and ends with an error |
| `gaps.py` | Looks from the walk down to the foot of each building, terrace and bridge: a recess without a floor, a step without a face, two sides of a base that do not meet. The build ends with an error at one that the place's `gaps.json` does not list |
| `shut.py` | Closes what `gaps.py` finds before the squares are written: earth, as high as the ground, under a recess or beside a base that is smaller than its cut; a strip of the same wall between two walls that do not meet. A real floor, ledge or door belongs in the module of its building |
| `hanging.py` | Looks level from both sides of the railway, each metre along both tracks, in under the bed: a wall must close the bank wherever no street or walk runs below. The build ends with an error at a track that hangs free |
| `skyholes.py` | Finds places without a surface under the sky: ground cut for a building that does not cover it. The build prints them, with their size and middle |
| `seam.py` | The heights of the town's own ground along its edge, which the land outside meets (`outskirts.py`), and the check of it: land that starts over the town's ground is a crack to the sky, and the build stops |
| `fittings.py` | Fire escapes, quoins, boards on a bracket, long awnings, solar panels (pure) |
| `sidewalls.py` | Finds the plain sheets of walls on the drawn town (rectangles of over 24 m2 with nothing within 0.9 m, that no neighbor hides) and gives them the usual look of a free side wall, UNVERIFIED: joints, a head of another tone and the windows of a corridor on new buildings; patches, walled-up and barred windows, a faded field of paint, tie plates and a pipe on old masonry. `OWN` buildings, churches and wooden houses stay as they are, and a side whose windows a look gives, not named in `unverified`, gets no others |
| `rooftops.py` | A hatch, a unit, fans and vent pipes on the free part of each flat roof, by its size, UNVERIFIED |
| `roofparts.py` | Gutters and downspouts, the caps and pots of chimneys, brackets along a gable, lanterns, skylights, the roofs of pointed and round dormers (pure) |
| `porches.py` | Porches (open, enclosed, of two storeys), stoops, bay windows, fences (pure) |
| `fronts.py` | A building with a flat roof as its look says it: storefronts one by one, signs, awnings, bands, pilasters, cornices, parapets |
| `byhand.py` | Finds the modules in a place's `hand/` |
| `blas.py` | One thread for numpy's linear algebra, set before numpy loads: as fast as 32 here, for less than half the processor time, and two builds give the same file |
| `square.py` | One square alone: what stands there, a build of a few seconds, and the views of each building for `tools/viewer-test/preview.mjs` |
| `woods.py` | The trees of the land round a place from the laser scan, one for each patch of canopy (`woods.json`), and where each trunk may stand: not on a street, a track, in water or in a house. `outskirts.py` plants them; `build.py` writes those more than 60 m from the town to `woods.bin`, which `town_pack.mjs` packs, with a share for phones |
| `furniture.py`, `letters.py`, `outskirts.py`, `shapes.py` | Where the traffic signals stand; words as faces; the far country; helpers |
| `LICENSE-DEJAVU` | The license of DejaVu Sans, the typeface that `letters.py` takes from matplotlib |
| `boards.py` | Fits words to their boards, once, when all is built: a margin of 12 % of the board's height on all sides, at the most half a letter; lines that belong together move and shrink as one. The build stops, with the text and its place, when a word has no room, stands half on a face or lies over another. Repair such a sign in its module: a larger board, a second line, or `free=True` in `letters.write` for letters that stand before a wall without a board. Letters are flat, in a surface of their own that the site build puts on one sheet; `raised=` in `letters.write` gives metal or box letters their depth in metres. The campus has the same rule in `tools/web-export/boards.mjs` |
| `bloomfield/broadbridge.py` | The railroad bridge over Broad Street with its banks, which stands outside the plan. `FAR["more"]` in `own.py` names such modules. `outskirts.py` calls their `ground` (the land's height where the elevation model is too coarse), `net` (lines for the land's net), `footprint`, `trees`, `shrubs` and `build(m, z, road)` |
| `props.py`, `streetmap.py`, `bloomfield/streetscape.py`, `bloomfield/signs.json`, `bloomfield/streetpark.py` | The signs at the corners stand where `signs.json` says that somebody saw them. What stands along the streets and before the houses: lamps, benches, bins, hydrants, poles with wires, signs, parked cars, young trees, bushes, fences. `props.py` has the rules, `streetscape.py` the place's own choices (the lamps, signals, poles and crossings of each street and the spots that photographs of 2018 and 2019 show, which streets are for shopping, the shares of the kinds of tree, how full the curbs are), `streets.json` what the map knows (written by `streetmap.py`). Front walks and house doors keep the curb before them free, a car's length where a mapped walk leads to a building (`fronts`, `front`). Curb paint and the red plates at crossings are part of the squares; a square otherwise gets only a list of places; the models are the [street kit](../kit/README.md)'s. |
| `mesh.py` | Faces to a GLB file, y up (pure). `gather`: a wall, trim or roof material with less than 6 m2 in a square goes in the square's painted stone, in its own colour, which saves a draw |
| `tools/web-export/town_pack.mjs` | Makes the files small, writes the place's list for the viewer (`viewer/bloomfield.json`): start, limits, sizes and hashes, its places and the tracks of its trains (`bloomfield/names.py`, `rails.py`). What is drawn inside `Mesh.nearby()` (gutters, downspouts, the courses and pots of chimneys) goes in a second file of its square, which a phone never loads |

## What a look can say

Sides are `front`, `right`, `back` and `left`, as one sees the building from the street. `at` is a share of the whole side, 0 at
its left end seen from outside. The front doors are the `door`s of the front's first floor: the posts of a porch stand beside them, the steps lie before them
(`tests/py/test_town_doors.py`). Every key is optional; a look that rests on no photograph has `"unverified": true`, any other
names its source in `src`, and `"unverified": ["trim", "door"]` names those of its keys that the source does not give, on one side also as `"windows.left"`; a word that is no key stops the build, and what needs a sentence stands in `guesses`, which nothing reads. The kit marks as UNVERIFIED what the look does not say.

| Key | What it says |
|---|---|
| `front` | The way the front looks (`"n"`, `"sw"` ... or degrees), where the nearest street misleads. On a flat building a point of the compass means its longest wall that looks about there; degrees are taken as they are |
| `wall`, `walls` | `[kind, colour]`; `walls` by place: `"1"`, `"2+"`, `"front"`, `"front.1"`, `"gable"`, `"top"` (over the last floor). Kinds: brick, siding, shingles, boards (upright), stucco, limestone, brownstone, fieldstone (rough stones with joints), block, concrete, metal, glass |
| `trim`, `casing`, `frame`, `door`, `garage`, `shutters`, `roof`, `sill`, `base`, `pier`, `floor`, `rail` | Colours; `base` and `pier` (of a porch) as `[kind, colour]`. `sill`: a colour for the sills under the windows, on houses too. `casing`: the boards round windows and doors where they differ from the `trim` (eaves, porches). On a flat building the shutters hang on the front only; a window elsewhere has them with `{"shutters": true}` |
| `windows` | By side, then by floor (`"1"`, `"2"`, `"+"` for the others, `"attic"` for a gable): a number, `"3 pair"`, or `[[at, kind, {more}], ...]`; `[]` for none. The kinds and `more` are at the top of `sides.py` |
| a door's `{more}` | All in one frame: `sides` (`true`, `left`, `right` or a width: lights beside it), `over` (`true` or a height: a row of small lights over it), `fan` (`true` or a rise: an arched light over the whole). In its leaf: `light` with `grid: [columns, rows]`, `glass: oval` or `fan`, `panels` (6 without a light, 0 for a flat leaf), `color`. A `garage` or `wide_garage` has four leaves with `panels` in a row (0 for flat ones), the uppermost of glass with `glazed`; `panels: "x"`: two barn leaves with crossed boards. `lamps: true`: a black lantern at each side |
| a window's `{more}` | Also in gables and dormers: `shutters` (`false`, `true` or a colour of their own), `panes`. Only in a wall: `color`: the paint of its frame and casing; `grid`: `[columns, rows]` of bars in the wide pane of a `picture`, `glass` or `flanked`; `box` (`true` or a colour): a box of plants under it |
| more kinds of windows | Kinds with a frame of their own, also in a gable: `palladian`, `trabeated` (the same with a flat head), `half`, `oval`, `diamond`. Row `"0"` of a side: the low windows in a house's foundation (`[[0.3, "cellar"]]`, `[]` for none); without it a foundation of 0.5 m or more gets two at the left and two at the right, UNVERIFIED |
| `panes`, `heads`, `window` | Bars `[columns, rows]` of the upper sash and of the lower one, 0 columns for small panes set across (`[0, 0, 1, 1]`: in the upper sash only); heads in masonry (stone, brick, ends: brick with a pale stone at both ends, toothed: long and short stones beside the window too, hood, pediment, none); the kind of the windows that no row names |
| `porches` | `{kind: open, enclosed, two, stoop or none, side, at, wide, deep, height, roof: shed, gable, hip or flat, posts: square, box, round, turned, pier, iron or none, rail, steps, hood, wall}`. Without `wide` it stands where the scan has a porch. `pairs`: two slender posts at each place; `arches`: `trim` or `wall`, round arches between the posts, `rise` the height of the widest. `door`: `{more}` as in a row of windows, the outer door of an enclosed porch. `knee`: `[kind, colour]`, the low wall under the windows of an enclosed porch, with square posts on it. `wrap`: `left` or `right`, the porch goes on round that corner for `along` metres. `steps`: where they lie, a share of the porch, or `false` for none. `flight`: the steps, also those of a stoop, run so many metres out, with a rail at both sides; of the kind `wood` they are boards, open below. A stoop's `hood` has a `roof` (shed, gable, flat, round), a `rise` and, if `brackets`, two brackets. A stoop's `rail` puts rails beside its steps. `rail`: `"wall"` is a closed parapet between posts of any kind. `"crossed"`: a cross in each field of the rail. In `colors`, `step_rail` is the paint of the rails beside the steps, where it differs from `rail`. `lattice`: `true` (of the trim) or a colour, crossed slats under the floor of the porch, dark behind them. `balcony`: the same, a rail round the flat roof of the porch. `brackets`: `true`, curved brackets from the posts to the beam |
| `pents` | `{side, from, to, z, deep, rise}`: narrow roofs along a wall, without `z` over the ground floor |
| `split` | Houses side by side in one outline, from left to right along the front: `[{to, wall, roof, trim, door, shutters, base}, ...]`, `to` a share of the front (the last has none); what a row does not say it has from the look. On a flat building `only: "front"` keeps a row's colours off the other sides |
| `colors` | In a porch, stoop, bay, tower, dormer or pent roof: colours of its own, `{roof, trim, wall, base, pier, steps}`; `steps` as `[kind, colour]` |
| `bays` | `{side, at, wide, deep, floors: [1, 2], shape: canted, square or round, roof: hip, flat, gable, cone or none, windows, wall, under}`, `under` the colour of its sloped underside |
| `dormers` | `{side, at, wide, high, back, roof: gable, pointed (a steep little spire), round (an arch), hip, shed or eyebrow (a wave of the roof over a low window), windows, kind}`, `windows` a number or a row `[[at, kind, {w, h, panes, shutters}], ...]` along the dormer, `kind` that of its windows (`arch` under a round roof), or rows as in the plan. They take the place of the scan's |
| `decks` | On houses: a floor before a door without a roof: `{side, at, wide, deep, steps, flight, rail, lattice, solid, colors}`, as high as the floor of the house. Boards on posts, or with `solid` a terrace of the foundation's masonry. `steps`: their place as a share of its width, `false` for none; `rail`: `false`, or `"crossed"` |
| `fences` | On houses and on flat buildings: `{kind: picket, iron, chain, board, wall or hedge, side, out, high, gate, color, from, to, gaps}`: `from` and `to` are shares of the side, also under 0 and over 1 (a front yard's fence along the right side: `side: right, from: -0.4, to: 0`); `gaps` for drives: `[[at, metres], ...]` A hedge without a `color` is the hedge of the street kit. One with a `color` is a plain box with the viewer's clipped leaves on it. A `wall` takes a `material` (brick, fieldstone, stucco ...) and a `cap` (the colour of its coping) |
| `plants` | `[{kind, at, side, to, n, out, high, tint}]`, for any building: `kind` is ball, low, shrub, cone, hydrangea or a tree by its name (BlueSpruce, NorwaySpruce, RedMaple ...); `at` a share of the side as for `fences`, `to` and `n` a row; `out` metres from the wall or the porch there; `high` metres. A bush whose leaves reach over a walk moves nearer to the wall, gets smaller or is left out. The rule's own bushes stay away from a house that has it (`plants.py`) |
| `edge` | what stands along the front walk of a house: `hedge`, `fence_picket`, `fence_iron`, `fence_chain`, or `""` for nothing. Without the word a rule picks it, but not before a house whose look has `fences` at the front (`props.py`, `yard`) |
| `drive` | `{side: left, right or front, wide, out, at, to, mat}`: the drive beside a house, or `""` for none. `out`: metres from the wall; `to`: the share of the side that it reaches back, or the id of its garage; `mat`: asphalt, concrete, gravel or brick. With the word no other asphalt lies between the house and its street (`driveways.py`) |
| `escapes` | Iron fire escapes: `{side, at, floors: [2, 3], wide, deep, first, color}`; without `floors` on all but the first; `first`: one more landing so many metres over the ground |
| `balconies` | Iron balconies: `{side, at, floors: [2, 3], wide, deep, color, floor}`; without `floors` on all but the first; `floor`: `[kind, colour]` of a thick one, of concrete for example |
| `walk` | `[kind, colour]` of the walk to the front door where it is not of concrete: `["brick", "#8a4a3a"]` |
| `quoins` | Corner stones: `{sides, at: [0, 1], color, high, from, to}`, `at` the corners as shares of a side; without `sides` round the whole building |
| `blades` | Boards on a bracket out from the wall: `{side, at, z, wide, high, color, ink, text}`, `text` a line or a list of lines |
| `awnings` | One awning over several shops: `{side, from, to, z}` (`z` its upper edge), `out` metres before the wall (on the front of a closed porch), and the words of a shop's `awning` |
| `stacks` | Chimneys and stair boxes on a flat roof: `{side, at, back, wide, deep, high, wall, pots}`: `at` a share of the side, `back` metres in from its wall, `high` over the roof, `wall` as `[kind, colour]`. A house has `chimneys` |
| `flues` | Metal pipes up the outside of a wall: `{side, at, from, to, wide, out, color}`, `from` and `to` metres over the ground floor |
| `chimney` | `[kind, colour]` of the chimneys of a house; without it brown-red brick. A row of `chimneys` (`[x, y, top]`) takes a colour of its own as a fourth value. One outside the walls goes down to the ground |
| `pots` | How many clay pots stand on each chimney of a house (1); every chimney has two courses that stand out under its top |
| `gutters` | Every house with a sloping roof has gutters along its level eaves and downspouts at the corners of its walls, in the colour of the trim, by rule (UNVERIFIED); garages and shops have none. `false`: none. `{color, spouts}`: their colour, `spouts: false` for gutters alone |
| `rake` | Under the slopes of a gable: `brackets`, small ones all along, or `braces`, wooden struts at its feet, half way up and at its peak |
| `lanterns` | A small house with windows on the ridge: `{at, wide, high, roof: pyramid, dome or flat, peak, windows, kind, vane, colors}`, `at` along the ridge from the left, or from the front where the ridge runs away from the street |
| `skylights` | `{side, at, up, wide, high}`, `up` metres in from the eaves |
| `slope` | The colour of the front slope of a house's roof where it differs from the others |
| `plain` | `true`, or a list of sides and `"roof"`: these are plain in the street, so `sidewalls.py` and `rooftops.py` add nothing. A building of `hand/` can have a look with this word alone |
| `solar` | Panels on the slope over a side of a house: `{side, at, up, cols, rows}`, `up` metres in from the eaves |
| `wings` | `true`: low parts of the scan at the street are rooms, not porches. By rule so for a building as low as a garage whose `porches` say `none` |
| `house` | `true`: a building of which the plan has only the outline is built as a house, with porches, a `form` or `parts`; without `parts` one flat roof over its whole box |
| `form` | The large roofs in another form than the scan's fit, at the same height: `gambrel`, `mansard`, `hip`, `gable`, `jerkin` (a gable with a small hip at its peak). A part's own kinds: `ridge_x`, `ridge_y`, `jerkin_x`, `jerkin_y` (clipped at both ends), `jerkin_s`, `jerkin_n`, `jerkin_e`, `jerkin_w` (at that end of its frame alone), `gambrel_x`, `gambrel_y`, `hip`, `mansard`, `shed_n` ..., `flat`; dormers in a mansard stand with `back` 0.1 |
| `eaves`, `returns`, `bargeboard` | `brackets`, `rafters` or `dentils` under level eaves; `true`: short returns of the eaves at a gable's feet; `true`: a deep board along a gable with a finial |
| `towers` | `{side, at, out, wide, shape: round, octagon, square or rounded (square with round corners), high (its eaves), peak (its roof), roof: cone, dome or flat, windows, every, wall}`; `every`: a window in each free face of a round or octagonal one, not in every second; at 0 or 1 it stands on the corner |
| `timbers` | Half-timbering from a floor up: `{from: 2, color}`; `sides`: `["front"]` where only those sides have it |
| `parts`, `flat`, `top`, `plant` | The scan's roofs in better order; `flat: true`: no sloping roof at all; one height for the whole outline; `plant: false`: what stands on the roof is a storey, not a machine |
| `floors`, `levels`, `base_high` | Flat roofs: how many floors, their heights over the ground, the height of the first; `down`: how far the pavement before a flat building's front lies under the plan's foot of it, so that its doors and shops stand on the pavement and the front's heights count from there. On a house `base_high` is the foundation (0.55 m; 0.12 m for a garage or a shop) |
| `entrances` | On flat buildings: steps and a stone front at a door that lies over the ground. `{at, side, wide, deep, color, rail, urns, lamps, number, portal: {wide, high, color, line, cornice}}`, explained at the top of `entrances.py`. The door's `sill` in `windows` says how high it lies. The door gets a front walk, and no band runs over it |
| `shops` | On flat and on sloping roofs. An awning's `stripe` is a second colour, in stripes `step` metres wide. `{side, from, to, doors, leaves (2: double doors), stairs, recess, base, sill, head, pane, transom, frame, wall, sign: {text, color, ink, high, z}, awning: {kind: slope, round or box, color, stripe, step, deep, high}, shutter, closed}`. A sign's `text` is a line or a list of lines. A `sign` without `text` gets the trade that `trades.json` has behind it, else a blank, worn face; `text: ""` leaves it blank. A company's name stands on its sign in plain capitals and neutral colours: no mark, none of its colours |
| `bands`, `pilasters`, `cornices`, `parapet`, `parapets` | `{floor or z, color, high, out}`; `{at: [...], wide, out, from, to, flutes}`, `flutes` the number of grooves; `{kind: plain, bracket, dentil, corbel, tile, cap, pediment or none, high, deep, color}`, a `pediment` (a curve broken in its middle, over a window) with `at`, `wide`, `gap`, `z`, its top, and `disc`, a round medallion in the gap; a `tile` with `slate: true` has flat slates; the height of the parapet; `{line: [[at, metres], ...]}` for its outline. With `body: 0` (or 1, 2 ...) only on that body of the building, the lowest first in the plan's order |

## One square

```sh
/tmp/town/bin/python tools/town/square.py tools/town/bloomfield 0_-3 --build /tmp/sq --photos /tmp/photos
node tools/viewer-test/preview.mjs /tmp/sq/0_-3.poses.json /tmp/sq/pictures /tmp/sq/0_-3.glb
```

The first prints the buildings with their sides and builds the square (5 s), the second draws each from the street, its photograph
beside it. Work on a square goes into its own look file and modules only. The models are built from all of them in one step (below),
so two squares never change the same file.

- Before you add a detail to a look, look for a module that holds the same building.
- Read all three pictures of a building at full size before you call it finished.
- After each kit change, run `test_town_center_hand` and `test_town_frontwalks`: the quick tests do not find a module that a kit change breaks.

## Sweeps

These two tools find faults that a look at one building misses (issue #782). Each prints a count and a list. They read the packed files:

```sh
node tools/web-export/oneplane.mjs models/bloomfield --gap 0.004     # two colours in one plane, which flicker; also models/main
node tools/web-export/town_clash.mjs models/bloomfield               # trees in houses, props in each other, street signs without names, copies
```

`town_pack.mjs` moves the smaller of two such faces 8 mm forward, 30 mm on a flat roof (`settle.mjs`). The ground stays where it is, or a slit would open beside the piece that moved: what lies under it goes back.

## A building with a room

A room is a model of its own, so that the street does not carry it. The viewer brings it when a walker comes within 40 m of its door
and drops it past 70 m (docs/VIEWER.md, "Small rooms"). A new one needs a module for the building, a module for the room, and no code
in the viewer:

1. `hand/NAME.py` draws the building with a hole in its wall (`doorway.hole` or `doorway.sides`) and hangs the door
   (`doorway.leaves(w, KEY, s, z, origin)`). `KEY` is the door's name.
2. `rooms/NAME.py` has the same `KEY` and `room(p)`, which returns the `door`, the `ring` of the inside, `floor`, `ceiling` and
   `draw(m)`. It can import its building as `hand_NAME`. A part that moves is a node of its own:
   `m.named("MOVE_...", {"move": {...}})` with a door's extras and `seconds` and `rest`.
3. Build the town (below), then the rooms:

```sh
/tmp/town/bin/python tools/town/rooms.py tools/town/bloomfield /tmp/rooms
/tmp/town/bin/python tools/town/rooms.py tools/town/montclair /tmp/rooms
node tools/web-export/room_pack.mjs /tmp/rooms models/rooms viewer/smallrooms.json
```

`tools/town/montclair/` has only a `place.json` and `rooms/`: the campus model has the ground and the buildings there, so `room(p)` gets no plan and
brings its own heights, read from the tiles in `models/main`. `tests/left-things.test.mjs` checks them against those tiles.

Things that somebody left on a bench, a step or a ledge outdoors are a module in `rooms/` too: `room(p)` returns what `things.bench` makes of the seat's
place, the height of its seat, `draw(q)` and `card(q)`. `things.py` has the cup, the newspaper and the other things.

A large room with walls and much furniture is a plan as `blender/scripted/<area>/interior.json` has it: `fitted.floor(m, at, plan)` draws it, `at` being the frame of its
building (`bloomfield/rooms/college_library.py`). Its building can be any module: the room names it `outside`. The light of a room begins `edge` metres (0.2 when not given) inside the
`ring`, so the faces of the walls lie farther in than that. Glass within 1 m of the `ring` is drawn clear: close such a window of another room with a sheet behind it.

A picture on a wall is a file in `models/kit/art/` and a row in `pictures` of what `room(p)` returns (`montclair/rooms/office_picture.py`). `wall_art.py` makes the files
of that one and its label. `room_pack.mjs` reads them for their hashes, so they come first.

`room_pack.mjs` writes `models/rooms/` anew from the folder, so give it the rooms of both places and not one. The parkhouse's room has 35,514
triangles in 10 meshes and 258 KB.

## Build

The plans are in the repository, so a build needs no survey data:

```sh
python3 -m venv /tmp/town && /tmp/town/bin/pip install shapely numpy matplotlib
(cd tools/web-export && npm ci)
mkdir /tmp/bloomfield && /tmp/town/bin/python tools/town/build.py tools/town/bloomfield /tmp/bloomfield
node tools/web-export/town_pack.mjs /tmp/bloomfield models/bloomfield viewer/bloomfield.json
```

To make the plans new, get the point cloud with `tools/evidence/fetch.py` and the map from `https://api.openstreetmap.org/api/0.6/map?bbox=...` into one folder (`lid/lidar.npz`, `osm/map*.osm`, `far/*.osm`), and for a town of houses also the outlines of USA Structures (`fetch.py structures`, to `st/` and `far/houses.json`), run `tools/town/plan.py PLACE FOLDER` and `tools/town/far.py PLACE FOLDER`. `plan.py PLACE FOLDER --houses` makes only the houses new and leaves streets, lawns and trees as they are. A house that stands across the edge of the `box` is whole in the plan, and the far town leaves it out. A house keeps its row until a third of its outline changes, and its name when only its middle moves. That folder never goes into the repository.
