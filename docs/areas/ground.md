# Roads, walks, curbs and ground

How this part works now, in Montclair and in Bloomfield. The pictures of each surface are in
[the viewer's notes](../viewer/bloomfield.md); the build round them is in [build.md](build.md).

## Concrete in the viewer

- Plain concrete, a walk and a curb are one kind of draw. The table that gives a part its colour on a page
  (`viewer/parts.js`) also says which of the three it is. `viewer/surfaces.js` has one row for each (`pave`),
  and `viewer/walk-math.js` draws it.
- A walk has joints square to its way. A point of the walk carries the way (`_way` in Bloomfield's squares, `_WAY` in the
  campus tiles). A slab is 1.5 m in Bloomfield. On the campus it is 2 m, and 2.6 m on a plaza.
- A curb has a little dirt on its side.
- UNVERIFIED: the length of the slabs on each single walk, and how strong the dirt is.

## Joints in the site build

`site.sh` runs `walk_ways.mjs` after `leaves.mjs` and before `one_point.mjs`. It gives each point of a campus concrete walk
the way along that walk, read from the walk's own edges, or from `viewer/paths.json` where it bends or forks. The way changes
at a joint alone: the slab in a bend or a fork has no joint, and a plaza has one grid. The detail levels are made before this
step, because no joint shows at their distance.

## Steps in the campus ground

`blender/scripted/court_steps.py` draws each flight of steps from its first and last riser. Two rules join it to the ground:

- **Ends:** at the first and the last riser the ground lies on the level of the flight. From there it goes back to its measured
  height at 1 in 6, over 3 m at most (`meet_ends`). A difference over 0.8 m is another level, such as the foot of a wall: only
  the riser itself is met. The edge of an area keeps the height that it shares with its neighbour. UNVERIFIED: the 1 in 6.
- **Openings:** an opening in the ground that reaches up to 0.2 m past its flight is drawn back to the riser (`fit_openings`).

The face under the outer edge of an area is 0.6 m deep. Where the neighbour's ground lies deeper, the face goes down to it, 2 m at
most (`ground.py`).

## Covers in the ground

The scripted build lays each iron cover, grate and plate level. At the end of the ground steps `covers.mjs` leans each as the
ground under it does, 12 mm over it. Along each of its two ways the gentler side counts, so a curb at one edge does not tip it.

## Grass blades and far streets

On Medium and High the viewer lays grass tufts within 15 m of the camera (`viewer/scenery.js`, `viewer/tuft-math.js`), in both
towns. The streets past campus are drawn on the lawn itself, from the street map. `viewer/ground-look.js` reads that map once more
for the page (`readStreets`, `onStreet`), when the first tufts are laid, and no tuft stands on a street. A phone lays no tufts and
does not read the map. The blades are not in the pass that reckons the soft shadows in corners.

## Thin layers on the ground of Bloomfield

The town's ground is one net of wide triangles, which lies some centimetres over or under the surveyed heights between its
corners. A module that lays a drive or pavers 3 to 5 cm over the ground names that place in `sheets()`; there the net gets a
point every 2.5 m, and the sheet (`shapes.py` `sheet`) has the same points. Curb paint and the soil round a street tree start
from the net as it is drawn (`Plan.drawn`).

Asphalt of less than 10 m² that touches no street is walk or lawn, whichever it borders on most (`paving.py` `no_yards`): it is a
slip between a walk and a wall, or a spot in a lawn.

The survey files a bridge under no ground. `bloomfield/parkway.py` `BRIDGES` has the two streets that cross the Garden State
Parkway: their ends, their width and the height of the deck, read from the same scan.
