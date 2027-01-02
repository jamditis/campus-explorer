# Export steps for the far field

## Far-field steps of the export

The export applies five steps to the published files (`build_web.sh`, after supersede, before the shared images):

- `farcut.mjs`: every mesh that is not ground and lies wholly past 10 km goes, and so does the flat stand-in the step
  made of them until December 2026: the city has a file of its own (`skyline.glb`, see "Skyline"). From `context.glb`
  go also the plain boxes for houses past the campus square, WPAT's masts and the Country Club Towers, which `plain.glb`
  draws from measured outlines, and from `far_houses.glb` the larger of those two towers (`TWICE`). Without those files
  beside it the step leaves what they would draw and says so.
  It also drops the far-field filler `look.js` hides in `context.glb` (`FILLER`: the canopy carpet `WS62_crown_*`,
  its trunks and the 1,300-triangle street-tree crowns `Icosphere.001`, about 3.1 M triangles in 133,000 instances,
  never drawn because they float above the skirt).
- `skirt.mjs`: the skirt simplified to 5 cm (borders locked, only existing vertices kept), once (marked in extras).
- `skirt_ground.mjs`: the skirt where it is the campus's only ground. In the ring of campus tiles that no area or
  session has built, the skirt was the ground, with triangles about 10 m across
  and 42.9 % of it more than 0.5 m off the 1 m LiDAR (#216). Inside the campus box (x -700..700, y -700..1700,
  60 m past the tiles) the step takes the heights of `skirt_dem.py`'s grid: 3DEP class-2 ground on a 1 m grid
  (2017, else 2014), gaps under roofs and canopy filled from round them, lightly smoothed, and OpenStreetMap
  carriageways and paths graded as the scripted build grades paving (`terrain.py`; widths from the lanes tag,
  else UNVERIFIED defaults). Where another tile's ground covers a 1 m cell the skirt lies under it and keeps its
  heights; on its own borders (the scripted areas' cuts, whose ground meets it there) and at the box edge too.
  Between, the weight eases from 0 to 1 over 1 + 4 m (50 m at the box edge), and edges longer than 1.5 m there are
  split until none is left, conforming across the skirt's primitives. The changed triangles are then simplified,
  their borders locked: 3 cm on graded paving and 10 cm on soft ground (about the LiDAR's own 10 cm RMSE).
  606,266 to 1,257,676 triangles, 2.72 to 5.31 MB. Once per exported skirt: each primitive carries the grid's id
  in its extras, and a skirt with a mark is left alone, whatever grid it names (its heights are a grid's already),
  so a new grid reaches the next skirt the export writes. Only a skirt without the mark needs the grid, made once
  on the box (`$SKIRT_DEM`, default `web/build/skirt_dem`), fetching the LiDAR in 200 m blocks and OpenStreetMap
  with `tools/evidence/fetch.py`'s sources the first time. A main-model ground patch added in
  the ring after the step ran on a published skirt stays over the re-heighted skirt until the skirt is exported
  again (a fresh skirt carries no mark).
- `drop_zero.mjs`: triangles of zero area in the stored positions are dropped from every tile
  They draw nothing. Most come from the
  main model: the skirt's `*_skirt_under_*` geometry-node patches each subdivide the mesh again (levels 2 to 5),
  so 5.3 M of the 7.0 M evaluated triangles have an edge under 6 cm, the 16-bit position step over the skirt's
  4 km; quantized, they collapse.
- `far_thin.py`: a far tree (`far_trees.bin`) whose crown is under 4 px wide (68 degrees, 1080 px) grows to that
  width, and only the share (old radius / new radius)^2 of them stays, chosen by a hash of the position: the same
  covered area, fewer crowns (37,571 to 34,812). A second run changes nothing.

The site build (`site.sh`) adds the far-field steps that depend on the skirt or need these files as they will be served:

- `skirt_lite.mjs`: the lite profile's far ground, `lite/skirt.glb`. The skirt's five primitives joined into one mesh
  (the viewer drapes one land-cover material over all of them), welded at 2 cm, simplified within 0.1 m with its
  edges free (the dense ring along the campus edge thins; an edge moves less than the 0.25 m the campus ground
  overlaps it), then within `ERR_M` with its edges locked, so it meets the campus ground and the far 3DEP ground at
  2 km where the full skirt does. 606,266 to 53,229 triangles, 2.72 MB to 225 kB. The phone gets the same hills,
  roads and land cover as the desktop for one more draw.
- `town_lite.mjs`: the town's ground for a phone's opening view, `lite/town.glb` (manifest `town`). The ground, roads and masts of `context.glb`, `n_context.glb` and `sw_context.glb`, simplified within 2 m (8 m for the ground past the town, 0.3 m
  for the campus paths), and the campus lawns as a 4 m height grid 0.6 m under the real ground: 791,023 to 15,486 triangles,
  122 kB. It stands in for those three tiles (about 5 MB) until each is in.
- `paint_lite.mjs`: every lot-marking sheet at 5 cm a pixel for the lite profile, half the published size. 33.7 to 8.4
  million pixels in all, so about 180 to 45 MB on the GPU with mipmaps.
- `paint_etc.mjs`: every picture of a `*_painted_*` material, in the tiles and in the detail levels, as a file of its own
  (`tex/<hash>.webp`) and in ETC2 for a phone (`tex/<hash>.etc`), at most 1024 pixels long, with all smaller sizes. It first
  takes out the noise that lossy webp leaves beside the lines. The encoder (`etc2.mjs`) is our own: that of `etcpak` left
  olive and green spots beside white lines, because it counts the blue less. It uses the words of earlier blocks again where
  that costs little (`cheap`) and does not move the mean colour of the block (`TINT`), so the 513 files are 4.6 MB, and the
  webp files 5.6 MB. `LOD_CACHE/etc` keeps each file under a hash of its picture and the tools; without it the step takes
  3 minutes of one processor.
- `plain_lite.mjs`: the lite profile's plain, `lite/plain.glb`: every mast, and the rows, whole buildings and lamps that show
  most from the campus. `tools/skyline/plain.py` marks them (the lowest bit of their number), so the step only reads the mark.
- `lakes.mjs`: the town's lakes, before all these steps. See "The town's lakes".
- `ground_far.mjs`: the town (next section) on the ground the viewer draws, and nothing of it twice. Every campus tile's triangles
  are painted by kind into a 2 m grid (`tile_mask.mjs`), and `far_clear.mjs` asks it: a house goes when enough of its plan lies on a tile's building, road,
  pitch or water, or on the ground of a scripted area (`TAKES_HOUSE`); a tree goes when its trunk stands on
  any of these or on a path, or when a tile's own tree stands in its crown. So a house or tree that a new area builds leaves the
  town by itself at the next site build. What stays is moved: each house (with its wings) so that its foot is just under the lowest ground below its corners, and each tree a little under the ground, the ground being the lower of the
  full and the light one, so both profiles stand them on it. A headstone is low, so it has a rule of its own (`footOn`, `far_clear.mjs`). The build prints what went and why.
- `farlite.mjs`: the far trees at 8 bytes each in place of 20 (`packFar`, `viewer/trees-math.js`), and the lite
  profile's share, `lite/far_trees.bin`: one in two up to 520 m from the campus's middle line, wider by 1.35, one in five
  beyond, wider by 1.95, so the same ground is covered. 33,822 trees in 264 kB, 8,327 of them in 65 kB for a phone.
- `land_split.mjs`: the land in pieces. A mesh is left out of a frame as one, and the big meshes of `context.glb`, `n_context.glb`,
  `sw_context.glb`, `far_houses.glb`, `skirt.glb`, `lite/context.glb` and `lite/skirt.glb` reach over the whole land, so all of them
  were drawn whichever way the camera looks. Each one with more triangles than the limit (6,000 in a file that phones load,
  12,000 in one that has a light version for them) and a radius of 120 m or more is halved across its longest side until no piece holds
  more, the pieces of one mesh of one size (`landsplit.mjs`). It works on the stored bytes, so both sides of a cut have the same vertices and no
  triangle moves. Mean of 60 views round the campus by the loader's spheres: 0.66 to 0.27 million triangles and 20 to 44 draws with
  the phone's files, 1.84 to 0.87 million and 26 to 87 draws with the laptop's. Each piece carries the size of the mesh it is cut from in its
  node's extras: `land`, its radius, and `rise`, its height, in metres. What the viewer decides by the size of a mesh it decides by
  the whole (`viewer/land-math.js`): a piece is never hidden for being small on the screen, casts a shadow only when the whole did,
  and is a wide surface for the rays that look only for those when the whole was one. `plain.glb` and `skyline.glb` stay whole: they are drawn
  from far to near in the order of their triangles, which a cut by place would lose. It runs after the last step that reads these files whole.
- `land_levels.mjs`: lighter levels of the land's ground for the full profile (`land/<file>_<error>cm.glb`; pure part `landlevels.mjs`), from
  the pieces `land_split.mjs` made: the campus terrain in `context.glb` and `n_context.glb`, and the skirt. Each piece is a cell, and its
  levels lie within 3 cm, 12 cm, 50 cm and 2 m of the whole ground; `viewer/land-levels.js` draws with `levelFor` (`viewer/level-math.js`) the coarsest whose error is under
  half a pixel (from 60 m, 240 m, 1.0 km and 4.0 km on a laptop at 1,350 pixels of height) and keeps it until 0.6. A level is made of corners of the whole with
  their stored bytes, normals too, and keeps every corner its cell shares with another, so any two levels side by side meet
  without a crack. The simplifier alone keeps a mean error only (it dropped a lawn of 20 by 36 m from a level of 2 m), so each
  level is measured (`tridist.mjs`): the corners that lie too far off are kept and the level is made again, until only loose specks
  of about the size of the error are missing. The simplifier gets the normals too, so the shade of a bank does not spread over the flat ground
  at its foot. Up and down a level stays four times closer than sideways, or the ground would come up through the roads and floors that lie
  a few centimetres over it. Through some of them it still does: 0.1 % of that paving at 12 cm, 1 % at 50 cm and 10 % at 2 m, by less than
  a pixel from where these levels are taken. A level that keeps over 75 % of the triangles of the one before it is left out for that cell,
  except in the last file. The site grows by 11.1 MB. Counted in the same 60 views with every level in: 0.87 to 0.63 million triangles of land for a laptop, as many draws. The light
  profile has no levels: its own ground files are lighter than these (0.27 against 0.41 million).

After those, `one_point.mjs` makes points of a mesh that are alike to the last bit one. The cuts of the ground steps give each
piece corners of its own, so 1.27 of 15.29 million points in the campus tiles and 0.14 of 0.64 million in the light files stood twice.
Every triangle keeps the place, normal, colour and place in the picture at each of its corners. Measured on the site of
January 2, 2027: tiles 122.4 to 119.1 MB, in gzip 2.1 MB less, and 17 MB less on the graphics chip with the whole campus in; the light
files 0.49 MB less (0.26 MB in gzip), and 1.9 MB less on the chip of a phone. The squares of Bloomfield do not take part: 3 % of their
points stand twice, and a file written again loses the filter of its normals, which costs 0.33 MB more in gzip than it saves.

Then `inst_filter.mjs` stores instance transforms through the meshopt filters made for them (EXPONENTIAL for
translation and scale, QUATERNION for rotation; gltf-transform filters only normals and animation). Each batch gets
the fewest bits that keep every vertex of its mesh within 1 mm of where the unfiltered transform put it, checked on
the decoded values, and records them in the node's extras (`inst_bits`) so a later rewrite re-encodes at the same
bits and the error does not add up. A rotation batch with quaternions off unit length (some shrub leaf cards: the
filter stores unit quaternions, and normalizing one moves its card by more than 1 mm) keeps its 16-bit values.

Last, `pos_grid.mjs` stores the positions of the full tiles, the light ones and the land on a grid of 2^-11 m through the
same EXPONENTIAL filter. The last bits of a raw float are noise that no compression shortens. No point moves more than 0.25 mm along an axis
on the campus: a mesh that its node or its instances make larger (the land round the campus is stored in units of
1,980 m) gets a grid as much finer. The far ground, 12 km wide, moves by no more than the last step of its own floats,
1 mm. A point that two tiles share stays shared. Measured on the site of 28 December 2026, in gzip bytes as GitHub Pages
sends them: full tiles 66.4 to 50.5 MB, light tiles 2.9 to 2.7 MB, land 7.1 to 6.0 MB. The viewer has the same Float32 attributes as before, decoded by the same
workers. The detail levels hold 16-bit positions already.

`lines.mjs` guards the wires and rails. gltf-transform gives each mesh 2^14 steps over its whole length. The overhead line north of the
campus station is one mesh of 1.3 km, so its step was 82 mm, and its wires are 14 mm thick: over a quarter of their cross-sections fell
together and the rest stood as blades. Such a mesh now keeps its exact points as floats, which `pos_grid.mjs` puts on its grid. In the export
`put` takes them from the raw tile. The tiles that were published already got them from the model of 30 December 2026 (`line_source.py`).
The site build runs `check` on every file and stops at a mesh whose step is over half the thickness of its parts.

Scenery runs only when the camera moved. Before each picture of a moving view `scenery.js` asks `trees.follow()` whether the last pick of trees and plants still holds that picture (see "What draws" under "Trees and shrubs"); four times a second it looks round: detail levels, grass tufts, the ground under a flyer. While another place is shown (Bloomfield) only the trees are looked after. `app.refreshView()` does all of it at once, with a new shadow map.

**The shadow map is drawn again only for a change that it shows** (`look.js` `update`, Medium and High). At once: the light has turned, the box has moved (below), a tile or a detail level has come into the box or left it (`mapChanged()`, `standing`), a door or a train moves (`invalidateShadows()`), trees have grown, one enters a building and its rooms show. With the next map, or when the view rests (`atRest`: nobody sees it move), or after 4 s (`throwsLater`): something that has become large enough to show, or small enough not to, a detail level that takes the place of another or of the full tiles, or gives it back (`mapChanged(true)`; `landSwapped()` for the land's ground), a tree that goes over to its card. A turn on the spot changes nothing on foot; in flight the box may follow it. What throws a shadow is chosen for the box and not for the picture: the tiles stand in the scene, and the trees and plants give a list of meshes for the frustum of the light (`look.setCasters`, `castInto` in `trees.js`) that stand in the scene for the shadow pass alone.

The box (`viewer/shadow-math.js`) lies round what an orbit view looks at, round a walker, and in flight on the ground ahead: `flightBox` makes it 2.9 times as wide to each side as the eye is high over the ground (45 to 655 m), and puts its middle up to a third of that before the eye. It is wider than what must have shadows by a slack (1/16 in orbit, 1/8 on foot, 1/4 in flight), and moves only when the view leaves that, by whole points of the map along the light's own axes, so no edge of a shadow crawls. The shadows end round the middle of the view and not at the box (`shadowAt` in the shader, `fade`), so a move does not show. Measured over the campus: 0.1 maps a second at 1.4 m/s, 0.8 at 7 m/s, 0.4 in flight at 40 and at 120 m/s, 0.3 while an orbit view goes round.
