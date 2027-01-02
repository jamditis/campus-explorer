# Trees, leaves and shrubs

## Leaf light

This is about the leaves that the tiles bring: shrubs, hedges, ivy and bed plants. The trees have a light of their own (see "Trees and shrubs"). Leaf cards are double-sided, and three.js turns a back face's normal toward the camera, so a leaf seen from below faced the ground and took only the soil half of the sky light: overhead leaves were black blobs at eye level (#223). In the fragment shader of every leaf material (`look.js` `leafLight`) the normal is bent 65 % of the way to world up, whichever face is seen. Crowns read lit by the sky from above and below, and the sun's shadow map still darkens the leaves in a crown's own shade. The 65 % is UNVERIFIED, set by eye against the walk shots.

The leaf textures are khaki and go pale to near white where their alpha fades, so `leafLight` keeps only their light and dark and draws them in greens as light as those of the trees and a little less yellow (`LEAF_DEEP` to `LEAF_MID`), as the hedges and bushes before Chapin and Cole Halls are in photographs of summer 2026. Each plant is a little lighter or darker, by a number from its instance's origin. The bed plants of a scripted plan (`SW_foliage_clump_…`) keep the colour of their file instead (`farview-math.js` `ownLeaf`), because there the colour tells the plant: red barberry, silver lavender, straw grass. A leaf card seen edge-on is at a grazing angle, where Fresnel made it mirror the sun as a warm grey sheen; the leaves keep a tenth of their direct and a third of their sky reflection. The twigs on the bed plants of the scripted plans are drawn twice as fine as their files have them (`leafUv` in `viewer/farview-math.js`; in the shader, since a copy of the texture would keep its picture in memory), because the picture's leaf is 7 cm long and a barberry's is 2 to 3; the core of such a plant is dark, as the shade inside it.

A shrub in the tiles is a body (`ShrubCore_…`, 320 triangles) with thousands of cards of 3 to 6 cm on it, each with a whole sheet of leaves in its picture: near by it looked like moss on a stone. `viewer/shrubs.js` draws one leaf on each card, an egg shape with a vein, or a twig of needles for yew, and lets the body wear leaves of the same size and green, one over the other and dark between them, in masses of a hand's width and more (`shrubBody`): the bushes that have no cards, as before Morehead Hall, and the clipped hedges of the scripted builds too. A body whose material ends in `_own_` and six hex digits keeps that colour (`cat.js` `ownGreen`): the red and yellow bushes of Bloomfield. Toward the edge of a round body fewer leaves lie, so its corners do not show against the sky. The body's normals, one to a face in the files, are made round (`roundOff`). All of it is in the shaders, with no picture and no triangle more, and fades out where a leaf is about a pixel. In snow the shrubs hold as much white as needles do and their green is darker and greyer. `cat.js` `shrubPart` tells by the material's name what is what. The size and the shape of the leaves are UNVERIFIED.

## Tree sway

Leaves move in the wind, in the vertex shader: no per-tree work in JS and no extra draw. A tree's wood and leaves
(`viewer/leaves.js` `woodSway`, `leafSway`) bend together by up to 1.2 cm per metre of height, in two slow beats, each tree in
its own phase from its position. The leaf cards of the tiles (`look.js` `sway`) bend the same way where they are instances and
flutter 1 cm, faster. The trees move only in a storm and in the film (`look.setFilm`, which the teaser's page sets too); in all
other weather they stand still, so a still view needs no new pictures and a phone keeps its battery (Joe's choice, recorded in [#670](https://github.com/jamditis/campus-explorer/pull/670)).
`weather-math.js` `treeWind` gives the strength: nothing up to a weather `sway` of 1.7 (rain has 1.6), 2.2 in a storm; in the film
the weather's own `sway`, 0.2 in fog and 1 in clear weather. The weather's `gust` runs the clock faster. Far trees, which are cards, stand still. The shadow map is not redrawn for it, so shadows stay
still.

The clock (`look.setSway`) advances with every frame the loop draws anyway (moving, film, tour) and, while the view
is still in a storm, in an idle loop in `app.js`: a redraw 14 times a second (8 on the lite profile) that stops 2 minutes after
the last input (pointer, wheel, key, touch), while the tab is hidden, and on the lite profile when the Battery API
reports a battery at or under 20 % and not charging. Any input starts it again. A frame drawn only for the sway does
not force the screen-size cull or a new shadow map, and none is drawn while a lazy redraw is pending (tiles
streaming in on a slow GPU are still drawn in batches). With `prefers-reduced-motion` the sway is off and the idle
loop never runs; a change of that setting is followed at once. Cost: each idle frame is one full redraw of the view (on the lite profile at eye level by Susan A. Cole
Hall: 498 draw calls, 2.8 M triangles), where before a still view drew nothing.

## Trees and shrubs

A tree of the campus stands where a tile's file has one: its place, its foot, its height, the width of its crown and its
species come from there. What draws is not the mesh of the file but a tree that the page grows, so that the near tree, the
middle one, its card and the tree without leaves are one and the same. `trees.js` knows which tree stands where, and picks what draws
of it by the distance from the eye to its foot (metres):

| Quality | All its leaves | Middle version | Card | Shrub cards thinned (to the card batch's box) |
|---|---|---|---|---|
| Low | under 58 | 58 to 110 | 110 to 2,600 | past 35 |
| Medium | under 58 | 58 to 180 | 180 to 2,600 | past 45 |
| High | under 58 | 58 to 320 | 320 to 2,600 | past 60 |
| Lite profile | under 40 | none | 40 to 2,600 | as its quality |

The numbers are `TREE_NEAR`, `BARE_NEAR` (farther for a tree over 15 m), `SWAP` and `SHRUB_REACH` in `viewer/treelod-math.js`. The detail levels of the squares (`viewer/levels.js`) and
the screen-size cull (`look.js`) go by rules of their own: a mesh of the full tiles is hidden when its radius is under 0.8 % of its distance
(0.3 % on High).

- **From the file to a tree.** `trees.prepare(root)` takes the trees out of a tile's scene before
  `look.js` decorates it (`viewer/trees-find.js`). Three things in the files give one kind of record (`treeRecord`,
  `viewer/trees-math.js`): an instance of a tree mesh; a mesh that is one tree or a few joined ones (`treesOf` finds their crowns
  and trunks; a crown whose trunk stands far to one side counts as two trees); a line of a tile's tree list. The published tiles hold
  only the list: in the site build `tools/web-export/trees_out.mjs` runs this same code on each tile and on the land's own files (`context.glb`, before its light version is made), writes what it finds
  (`treeRows`: kind, crown, foot, height, trunk, turn) into the tile, and `levels.mjs` into each level of its square, so the trees come with the first one; it takes the tree meshes out, which
  were a third of all tile bytes. A plain tree's trunk stays as a bare solid (`Bark_tree`), not drawn, for the walker meets it. A tree whose foot
  hangs over the ground (on a bank the lowest ground under the trunk's edge counts, for the foot is flat) gets it onto the ground in the lists, and its top stays (`tools/web-export/trees_ground.mjs`): only the site build has all the ground at hand, a phone never has. The same step takes trees off streets, lots, curbs and water. The meshes are read only
  where the site build did not run (a local server on the checkout). A form's height begins at the end of its trunk in the ground, so a foot in a list is that end. The list of a town (`tools/town/build.py` `tree_list`) gives the height of the ground instead: `rootedIn` (`viewer/trees-math.js`) makes the one from the other when the trees of a town take their places.
  What the file does not say (the
  turn, the form, the tint of the leaves) comes from the place to the metre. So a tree is the same tree in a tile and in its far
  version, and stays one object while one of them gives way to the other. The tree meshes of the files never reach the GPU. The bark of a
  tree that is no instance stays as a solid that nobody sees (`SOLID`): a walker still meets its trunk and a ray still finds bark.
- **Cards first.** The first view needs the cards' pictures and nothing else of the trees: `loadCards` asks for them with the first
  tiles, and `viewer/ui.js` lifts the cover when they are in too. Until a form has grown, its trees are cards at every distance.
  Once the first picture is drawn (`drawn`, `app.hold`) `trees.grow()` loads `viewer/growntrees.js`. It grows each form
  in a worker (`asideLong`, `viewer/aside.js`), those of the trees nearest the eye first; where a browser starts none, in idle time on the page, 6 ms at a time (`SLICE_MS`: more where a frame takes long). A form that has grown comes in over its cards, at the
  same place and size and in the same light.
- **The change-over.** A tree that crosses the distance of the table goes over in 0.4 s (`SWAP_S`, `viewer/treelod-math.js`): meshes and card
  share its pixels by one screen dither (`treeDither`, `viewer/treecards.js`), each tree by itself, so several can be half changed at once; where the eye rests, none is. It is by time and not by a band of distances: on a phone, 40 m from a building, a band always has some
  trees in it, and one sees the pattern of the dither in their crowns. A tree goes over 1.5 to 8 m past the distance and back as far before it (`swapTo`), so an eye that sways on the spot
  changes nothing. The pick of what draws says where each tree goes; `trees.tick()` moves the shares on every frame. A tree that comes into
  view, and all trees after a jump to another place, are what they are to be at once. Between the near version and the middle one there is nothing to
  hide: by 55 m the vertex shader has closed the sprays that the middle version leaves out. A shadow is thrown by the meshes
  or by the card, never by both.
- **What draws** (`update` in `trees.js`, `viewer/pick-math.js`). Every tree within 2.6 km has its card, whichever way the camera looks, front to back; where its meshes draw all of it the card has no
  size. The cards are written and sent again when the eye has gone some way (15 m and more), not on a turn. The meshes near the eye are the triangles, so only those in the picture are drawn: a pick takes them
  from a view that is opened wider to all sides (`EDGE`), more the way the camera turns, by what it turns in a quarter of a second (`widen`), and some metres round that (`spareOf`). The moment a picture could show
  something else, and before it is drawn, comes the next pick (`holds`): no tree or plant is missing at the edge, however fast the camera turns or goes sideways. Else a pick comes at most every 250 ms, once the eye has gone a metre. A pick
  sends only the sets of meshes that hold other trees than before. The shadows have meshes of their own (`cast` in `viewer/growntrees.js`), the same shapes with the places of all trees in the shadow map's box.
- **On High** the scene is drawn with four samples a pixel (`buildComposer`, `look.js`), as the canvas of Low and Medium is: with one sample wires
  broke into dashes and crowns without leaves into dots.
- **On High** the occlusion pass (`buildComposer`, `look.js`) draws every mesh with a material of its own, which knows nothing of
  how a leaf or a card is cut out. So it holds the trunks and thick limbs, not the crowns and cards, and its occlusion is laid
  only where the picture shows the very surface it was reckoned of: a crown before a wall does not show the wall's.
- **Which form stands where.** `formOf(species, height, x, y)` returns `{ name, age, seed, key }`; trees with one `key` share
  their meshes. A tree is young under 9.5 m, grown under 19 m, else old (`AGES`): a leaf has nearly one size on all of them, so
  a small tree is no small old one. Each age has one to three forms (`seeds`), so a row is not one tree again and again; 52 forms
  in all. `PLACES` names what stands where the tiles say something else: the old red cedars before Cole Hall's south door are
  white pines there, and the wide oak before Morehead Hall, 18.7 m high and a column in the tile, takes
  the form of an old one, 1.35 times as wide (UNVERIFIED which of the two oaks there it is). Five trees round the stone church on Valley
  Road are named there too: the low wide one at the corner, one of many stems, two broad pines and a spruce. `wideOf` gives the width of an instance, so that the crown in leaf is as wide as the tile's tree. A tree is
  turned about its trunk only, never mirrored.
- **How a tree grows** (`viewer/tree-grow-math.js` `HABIT`, `grow`, `mesh`). A trunk, limbs and three levels of branches, each into the
  emptiest part of the crown and no further than the crown's outline. The width, the outline and the trunk's foot are measured on the
  trees of the tiles. Where those have not the shape of their species (the beech, the honey locust, the plane, the pin oak, the
  old tulip tree), the outline is set by eye beside photographs of the campus; so are the branching and the colours of
  all: UNVERIFIED. Thick wood is a tube. Near by, the trunk divides into its heavy limbs (`joined`): such a limb starts
  inside the trunk, as wide as it is, and bends into its own way and width; a lighter one has a collar. Thin wood is a ribbon that
  the vertex shader turns to the eye; where a twig is thinner than the target can show, it is drawn as wide as a line can be and
  only as many twigs as keep the tree's shade.
- **Leaves** (`viewer/crown-math.js`). `leavesOf(tree)` puts a spray on each last twig. `opening()` measures how much light
  comes in at each place of the crown, from 26 ways through the leaves that stand there. A spray that gets less than its species
  bears (`shade`) goes: the inside is hollow and the masses stand apart. `cards()` makes of each spray two triangles, bent
  across the middle: leaves of 7 to 13 cm on a card of 0.5 to 0.9 m. The cards of an old tree are up to 1.3 m long and take the
  second picture of their kind, a bough with more and smaller leaves.
- **Leaf pictures** (`viewer/leaf-math.js`). `leafAtlas()` draws 24 pictures in code into one atlas of 512 x 768 px (2.1 MB with its
  smaller sizes): for each kind a spray and, to its right, a bough. The needles of the white pine
  stand in brushes on the ends of the shoots, with sky between them (`brushes`): a brush as long as its shoot closes to a feather, and the crown looks made of ferns. Every picture at every size shows the same share of leaves as
  the kind's first one (`keep`), as light and as rough (`lively`). In the small sizes a pixel is full or empty, evenly
  scattered (`scatter`): a mean of what is there, cut at one half, has one smooth edge round all leaves of a card, and a crown
  50 m away looks like a few giant leaves. One size is read at a time: a mean of two shows fewer leaves over the cut than
  either.
- **Tufts** (`tufts`, `viewer/crown-math.js`). The sprays of a crown stand in 17 to 60 tufts, each round the nearest of some middles, so that one sees masses with air between them. How much, `tuft` in `LEAVES` says by species: a little for the
  dense maples, most for the open pin oak, not at all for spruces and cedars. Sprays inside the crown move up to 0.3 of the way to the middle of their tuft, the outermost stay where they are, so the crown keeps its outline (95 % of the sprays
  within 2 % of where they were); in an open kind the few between two tufts go. Each tuft has a number, `late`, from 0 to 1: those high up and outside turn first in fall, those inside and low last.
- **Near and middle.** From 35 to 55 m (`LEAF_FAR`) 70 % of the cards close and the rest grow to 1.76 times their size and take
  the bough one after the other, in the vertex shader, together always the same area; the middle version draws a shorter range of
  the same buffers. Measured on the leaves alone, as a share of the crown's outline, for 10 and 30 m near, 60, 120 and 250 m
  middle: red maple .87, .86, .84, .83, .82; pin oak .79, .78, .76, .75, .72; honey locust .72, .70, .66, .65, .64; Norway spruce .90, .89, .87, .86, .85.
  At 55 m a middle tree covers what the near one covers within 7 %, for all twelve species, and is as light on the mean (within
  15 % for each).
- **Light on the leaves** (`viewer/leaves.js` `leafLight`). Each corner of a card carries what `opening()` found there. The sky
  reaches a leaf by that share, and so does the sun where no shadow map speaks (level low, or past the map's box), so a crown
  has a lit and a shaded side and dark hollows on every quality level. Leaves lie more level than the crown's own shape; the sun
  and the sky light a leaf from above, and from below one sees the clearer green that comes through. The leaves cast the
  shadow of slightly smaller cards, so that light finds its way in. Needles stand every way, have no lit face and do not fall.
  A leaf also hands some of the sun on to the next one, so the inside of a crown is dim and not black (`GLOW`, `viewer/treecards.js`, the same for a mesh and a card): a share of the
  sun that grows with how open the crown is there and is largest for an eye that looks toward the sun. The shadow map has no part in it. On its way the light takes on more of the leaf's own
  colour (`treeHue`), so red leaves stay red. Where a crown is closed, `SHADE` of the sky's light still reaches a leaf, and a quarter of it a limb. UNVERIFIED, by eye at 10 AM in June, where from under the trees the crowns
  were nearly black. The numbers of light under "In a wood" and "Colour" below were measured before this.
- **In a wood.** What stands beside a crown takes the light from its sides. `crowdBook` (`viewer/trees-math.js`) keeps for each tree how much of the
  horizon the crowns round it hide, 0 for one alone, 1 in a closed wood; a tile that comes or goes changes it for its own trees and those beside
  them. `treeAmong` (`viewer/treecards.js` `AMONG`) makes shade of it, the same for leaves, wood and cards: none in the top 20 % of a tree, most of it
  where the crowns meet, more for a low sun than for the light from above. The sun's own shadow map holds the neighbours' shade already, so near
  trees lose the light of the sky alone. When the leaves are down most of it goes. The picture has one exposure for the whole campus, and an eye has not:
  so the trees next to an eye that is lower than they are lose almost none of their light, and it is dark further in (`treeCrowd`). Set beside the wood east of
  the campus in a photograph of July 2017 (UNVERIFIED; linear luminance, the mean and what 5, 25, 50, 75 and 95 % of the pixels stay under): photograph .053 | .002, .015, .044, .080, .138;
  a wood of 700 trees in the same sun .057 | .005, .024, .047, .074, .147 as meshes and .055 | .013, .031, .048, .068, .118 as cards, and the cards without this shade
  .064 | .025, .040, .056, .076, .126.
- **Colour.** `GREEN` (`viewer/treecards-math.js`) holds the leaf's own colour for each species, set so that a crown in the viewer's
  sun measures what the photographs say (linear luminance: whole crown / hollows / lit masses). From the air the photographs
  have .057 to .063 / .011 to .020 / .093 to .105; the maples, oaks and beeches measure .051 to .063 / .015 to .021 / .078 to .100, the
  honey locust .068 / .022 / .103, the white pine .055 / .018 / .084. `leafColour(name, a, b)` makes each tree a little lighter, darker,
  more yellow or more blue. The crowns of the land beyond (`CROWN_GREEN`, `viewer/farview-math.js`) and its trees keep to the same.
- **Wood under leaves.** `mesh(tree, { leafy: true, open })` leaves out the twigs that leaves hide, about half of the triangles.
  `woodShade` darkens it by how open the crown is there, and more so in leaf than on a day of snow.
- **Cards** (`viewer/treecards.js`). A card is a square turned to the eye at the tree's middle, as high and as wide as the tree, with a picture of
  the grown tree (its middle version). `tools/treebake/bake.mjs` takes the pictures: 14 rows (ten species grown, the old pin oak and tulip tree,
  the young white pine, the old red cedar) from 15 sides each (`TREE_AZ`, `TREE_EL`: 6 round the tree at 6 degrees, 6 at 36, 3 at 70), 128 px a picture. The
  vertex shader picks the side nearest to the eye's, turned with the tree. A picture holds no colour and no light of a day. It says how
  much of a texel the tree covers (`treecards.webp`), and at half the size which way the crown is open there, how open it is and how much of it is wood
  (`treecards-n.webp`). The card is lit from that by the same sums as the leaves, for four leaves that lean about the way the crown is open. What is left between
  the two, one leaf against the mean, is measured on the meshes and kept as a third picture (`treecards-tone.webp`). So a
  card has the tree's own colour and keeps its light and its hollows in every sun, snow and weather. Measured where the meshes give way, the mean of three
  suns: as light as the meshes within 7 %, as wide and as closed within 7 %, each species, with a shadow map and without. Where a tree is another form of its age than the one in the picture
  (`seeds`), it changes its shape a little there; an old tulip tree differs the most. The share that a tree covers goes to the samples of a pixel
  (alpha to coverage), with no blending and no sorting. The three pictures are 687 kB, 18 MB on the GPU. Bake again when a
  form, `GREEN` or the light on the leaves changes.
- **Cards from close by.** On the lite profile a card stands 40 m from the eye, and for the first seconds of a visit nearer still, where a texel
  of its picture is several pixels wide. There the fragment shader draws leaves in place of the blur (`cardLeaves`): shapes as large as a leaf that lie every way, each
  with a lightness of its own, as many of them as the picture says the crown is closed there. Needles are longer and thinner. A narrow tree's
  picture is pressed together sideways, the leaves drawn on it are not (`cardSide`). A trunk has furrows in the colour of its
  bark (`trunkTone`; the mean of the wood in a picture is that of twigs), and where the shadow map draws, a high sun leaves it in the shade of its own crown (`CARD_STEM`): before that it was tan and light beside
  the dark trunks of the meshes. From 40 m on (on a screen 900 px high) tufts of leaves take their place, twice as large and then four times, each spot of a crown at a distance of its own, and past 160 to 400 m the picture is fine enough alone:
  without them a card at 90 m had less than half of the light and dark from pixel to pixel that the meshes have there. The sizes: UNVERIFIED. An eye in or under a crown would see a flat
  picture hang in the air, so a card goes from 1.5 to 0.9 times its half width from the trunk; the meshes stand there as soon as they have grown.
- **The foot.** A trunk runs out into nine uneven roots where it meets the ground (`ROOTS`, `viewer/tree-grow-math.js`), and the widest ring of them lies a little under the grass.
- **Trees with no place of their own.** The trees of the land beyond (`far_trees.bin`, from the laser scan, see "The town") are always cards: a broadleaf that grows in about the crown's shape (`farShape`, `viewer/treecards-math.js`), sized to 1.3 times
  the LiDAR crown's width, at most its height, its foot on the ground (`farRooted`, `viewer/trees-math.js`). Trees of a tile that is not in memory draw from the list in the last level of its square, near ones as meshes too.
- **Bare trees in snow.** The trees that shed (`sheds`, `viewer/treecards-math.js`) stand without leaves while snow lies; pines,
  spruces and shrubs keep theirs. As leaves come down, a card of a spray closes in its own turn, and the wood that the leaves hid comes in. The
  shadow map is drawn again in five steps as they fall and as they come back (`shadeStep`, `viewer/weather-math.js`), so the shade on the
  ground goes with the leaves. Needles hold snow on the upper side of the boughs (`SURFACE.needle`), the lighter tufts more than the dark ones, so green stands between the white; from under the crown one sees more of their dark side
  (`boughSnow`). What green is left of them is darker and greyer; the cards the same, bough by bough: where their picture is lighter than what is round it.
- **Bare cards.** The trees without leaves have a picture of their own, baked as well (`treecards-bare.webp`, 231 kB, 9 MB on the GPU; `bake.mjs --bare` writes it alone and leaves
  the others as they are), framed as the summer's, from the grown bare tree. It holds two numbers: how much of a texel the wood covers, in five steps (as many as a pixel has
  samples), and how much of that is bark, the rest twigs, one number for 4 by 4 texels. `treecards.json` says of each row how level its branches run (`level`: the snow that lies on them). The picture loads with the first view when the season has taken leaves,
  else before the first snow or with the first day that has bare trees. If it does not come, all trees stand in summer green, and the next step of the clock or change of the time asks again. While a part of the leaves is down
  the card shows the wood in patches of no regular shape, fewer than the leaves that are down (`gapsOf`, `viewer/treecards-math.js`): behind a leaf that has gone hangs another. The leaves that are left shade each other less, on the card and on the grown tree alike: the crown is as open there as its share of leaves leaves it. The card
  lights it as round branches that run every way, by the angle between the eye and the sun, with the snow on their upper side: within 8 % of the meshes. On the lite
  profile a bare tree goes over to its card at 150 m, not 40 (`BARE_SWAP`), one that has lost part of its leaves in between: a picture 128 pixels high blurs the twigs of a near tree.
- **What is kept.** On the full profile sets of meshes stay until all together pass 28 MB (`KEEP_BYTES`); then those that no tree can need go, the longest unused first: the leaves of what sheds
  while all is down and white, the bare wood while all is in leaf. So a second snow finds its trees. On lite they go at once. They grow again before the first leaf comes back or falls. In the season each kind keeps only
  what its trees wear that day (`reachOf`): no leaves grow in December and no bare wood in June; on the days between a kind has both. Wood that grows behind the leaves asks for no new picture. While leaves fall, only the trees that show their meshes get both sets. The page gives up its own copy of a shape once the GPU has it; after a lost
  WebGL context the shapes are grown again. On lite, 14 sets are kept, those of the trees last near the eye.
- **Sending the places.** Every change of what draws goes to the GPU by `upload` (`viewer/treecards.js`). three.js uploads a mesh once per frame number, and a
  picture right after one with shadows finds its number used: it drew with the old places, or with none and kept that when the list had outgrown its
  buffers, so that all cards were missing. `upload` counts the number up. What an earlier call sent and no picture has fetched yet goes with it.
- **The season.** The trees follow the day that the Explorer shows: bare in December, young leaves in April, green in summer, colours in October. `viewer/season-math.js` knows, for a day
  and a species, the share of the leaves that is down and the colour of the rest. `followSeason` (`viewer/scenery.js`) gives the day to `trees.setSeason`, which dresses each tree, near and far, and hands the woods
  to `look.setWoods` in the same frame. The land beyond has no trees to dress: `woodsOn` gives ten sorts of crown (nine shed, one keeps its needles) and their mean, and the crowns that are painted on the far ground, the rows of trees before New York and the far crowns of the model take their sort by a hash of the place (`wxCrown`, `viewer/weather-glsl.js`), the mean where a pixel holds many. They are bare by the season or by the snow, whichever took more. A wood that is open shades its trees less (`open`), and its floor is brown with leaves (`LITTER`).
  Bare wood with no snow about it is darker and browner than beside snow (`BARE`, `viewer/treecards-math.js`). Shrubs stay as they are (for the beds see *Beds in winter* below): the shrubs of the tiles carry no species, so which of them shed is not known.
  A crown turns tuft by tuft (`treeTurn` in `TURN_GLSL`, `viewer/season-math.js`): each tuft is green, then gold, then has the tone of its species, and no leaf has a mixture of them. `seasonOf` gives the summer green of a tree, its tone and how far on it is, and the mean color for what shows no tufts
  (the far trees, the painted woods). A card reads from its picture when each place turns (`treecards-n.webp`, lower half, blue).
- **Fallen leaves** (`viewer/fallen-leaves.js`, loaded on the first day that has some). Round each of the 48 nearest trees that have lost leaves, up to 90 m off, a thin sheet lies on the ground, half as wide again as the crown, 220 triangles, all in one draw call. Its shader draws single leaves of 8 to 12 cm with five pointed lobes and a stem, in four layers, each with its own size, turn, tone and fold and a little shade on what lies under it, in the color of the crown they came from; the older ones are brown. They lie thick by the trunk, farther out on the side to which the wind blows (`LEE`), and thin on a walk or a street (`HARD`). Farther off, where a leaf is smaller than a pixel, the sheet has their mean color. The ground under each corner is read once, when its collision is built (`world.warm`), and again for a sheet with a gap when more ground has come. A sheet that was first measured on a surface up to 0.6 m too low, before the full tile came, keeps that height. Near a curb the corners on the street are raised, so that the sheet does not pass under the walk. The brown leaves that the ground itself shows under the crowns ("Leaves on the ground" in [far-field.md](far-field.md)) lie under this sheet. By the end of December all are gone, and under snow there are none. The days, the sizes and the shares: UNVERIFIED.
- **Lawns in winter.** The lawns and the open land turn olive over the five weeks to December 22 and green again over the five weeks from March 13: `lawnOn` gives the factor on their colour (`winter` of the grass, `viewer/surfaces.js`), and the land shader takes it as far as the ground is green (`wrWinter`, `viewer/wear-math.js`), so streets, water, built land and straw keep their colour. Patches some metres wide stay lusher or go to straw. Where trees and walls shade a lawn is not known to the shader. It costs no texture read.
  There is no setting for the trees: the season in the bar for sun and weather sets the date (`viewer/sky-bar.js`). A link with `s=1` and `?season=0` give summer trees on any day, until the visitor presses Now or picks a season or a date; `?season=0` or `?season=1` goes over the link. The day and the trees of a link are set before the campus loads (`applyDay`, `viewer/ui.js`), so its first view has them. The default light of `?live=0` is a day in September: green.
  Dated photographs of the campus set the frame (October 2020 and 2024, December 2020, April 2023); the days of each kind, the sorts of the woods and all tones: UNVERIFIED.
- **Cost.** Triangles / draw calls of the trees alone (Medium, 1000 x 600, the picture | the shadow map). Lite: the
  quad .02 M / 7 | .02 M / 7; before Morehead Hall .08 M / 13 | .08 M / 13; the Alumni Green .04 M / 11 | .04 M / 11; the campus from the air .01 M / 1 | .01 M / 1. The full profile:
  the quad .23 M / 88 | .22 M / 71, Morehead Hall .36 M / 74 | .34 M / 56, the Alumni Green .15 M / 72 | .14 M / 52, the campus from the air .03 M / 28 | .03 M / 17.
  A form takes 52 to 67 ms to grow, in idle slices of 6 ms each. The meshes of a visit are up to 23 MB on the full profile and 3 to 14 MB on lite.
- **Shrubs.** A shrub is a core and thousands of instanced leaf cards of about 2 x 5 cm (876,000 cards in 12 batches on the sw16 tiles),
  drawn whole at any distance before. Past the reach one card in 8 is drawn (`thinPick`, a hash of the index), grown by the
  square root of 8 about its own origin: the same covered area from an eighth of the cards. At 45 m a full card is 0.28 x
  0.61 px in the walk view, a grown one 0.8 x 1.7 px. The shrub's mean colour and covered area stay the same (rasterized: 111.7
  to 111.8 / 255 red, 209 to 210 px at 45 m); its speckle changes.

- **Bed plants** (`viewer/plants.js`, `viewer/plant-math.js`). The scripted beds hold thousands of plants (names with
  `clump`): 25 to 180 small pieces (twig cards, blades, blossoms), most of them round a closed core, 100 to 360
  triangles a plant. Plants out of the view are left out, by the same pick as the trees; their shadows come from meshes of their own, which hold the plants in the shadow map's box. A pick writes and sends a kind of plant only when others of it draw. From 30 / 40 / 60 m
  (Low / Medium / High) a plant keeps one piece in 2, from 80 / 110 / 160 m one in 6, and the pieces that stay grow so
  that the plant covers the same area in the same outline: a card both ways, a blade only across. A plant of more than
  1 m radius changes farther off, in proportion. Past 1,000 times its radius, where a plant is about a pixel, it is
  not drawn. The lighter versions are made from the tile's own mesh in idle time, once per mesh, without a download;
  until then every plant in view draws whole.
- **Beds in winter.** From November 10 to May 9 no blossom is drawn, nor the leaves of bedding plants, celosias and broad-leaved perennials (`TENDER`, `viewer/winter-props.js`, by the
  names of their materials; `dateBeds`, `viewer/scenery.js`). Shrubs, conifers, hedges and dry grasses stay.
  The detail levels of a square draw these plants as a kind of their own (`tender`, `tools/web-export/level_look.mjs`), which goes on the same days; a shrub in bloom keeps the mixed tone of leaves and petals there. UNVERIFIED: what the campus does with its beds in winter.
