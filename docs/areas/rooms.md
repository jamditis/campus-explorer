# Rooms and cards

## Interiors and the glass rule

- **Data:** `app.rooms` from `viewer/rooms.json` through `parseRooms` (`app.js:245`, `viewer/rooms-math.js:16`), asked first on `scene:start` (`app.roomsReady`). `?interiors=0` or a failed fetch gives no volumes and no closed buildings. A closed building (`closed`: outline and door) has no volume, rooms or indoor graph; a walk that would start inside it starts at its door (see Entering walk). Its doors and glass are shut: a walker's step (`tryStep` in `viewer/player.js`) that would end within the walker's radius (0.3 m) of its outline, nearer than it began, is refused (`closedStops`, `viewer/rooms-math.js`), whatever the tile there holds, and `walk` slides along the outline as along a wall. A walker already inside one may walk out. With no `rooms.json` yet nothing is refused. `look.setInteriors(volumes)` (`viewer/glass-look.js`) runs once per load.
- **Cull state:** in the cull pass (at most every 200 ms while moving, and on settle, `look.js:693`), `nearVolumes` finds the volumes within `INTERIOR_REACH` (40 m) of the camera (`look.js:696`, `viewer/rooms-math.js:6`, `:67`). Meshes whose centre lies in those volumes, grown by 1 m, skip the screen-size cull. The test uses the camera position, not the orbit target.
- **Glass rule:** the material copy is decided once per mesh in `setInteriors`, not per frame; the rest per pixel. Glass whose box reaches into a grown volume gets its own material copy (`viewer/glass-look.js` `seeThrough`); per pixel, vertical glass inside the volume is real glass, and clear glazing (`isClearGlass`) is see-through from both sides with a Fresnel sky reflection and casts no shadow. Another model's dark glazing (`isDarkGlass`) is see-through too, darker, except in a rough volume while the camera is outside it (the shader tests `cameraPosition` against that volume): there it stays solid, because a rough interior's shell lays its dark panes on its own wall. Instanced clear window units inside a volume use a 22 % opacity copy (`claim`, `viewer/glass-look.js`). Shell and roof always draw; glass is never solid for collision (`viewer/world.js`).
- **Interior light:** each material reaching into a volume gets a copy with an even indirect light inside the outline, and the sky's own light there keeps its strength but little of its blue; inside a `rough` volume, no sun, the sky falling off inward and half that light (docs/VIEWER.md "Interior light"). No light objects, no extra draw calls.
- **Glass and the walker:** `pushOut` (`viewer/world.js`) treats glass that is not instanced as a wall (instanced meshes, window glazing among them, have no collision), in a building with rooms too; a leaf that `doors.js` holds open is no wall. While `app.rooms` has no volumes (read at each contact, `throughGlass`) all glass is open, except in another place. Rays, picks and ground lookups pass through glass.
- **Walk inside:** see "Entering walk". Room labels show in walk mode or with the camera inside a volume (`visibleRooms`, `viewer/rooms-math.js:128`).
- **A building with more than one volume** (a plan with `part_of`, see "Site build"): the light, the glass and the walker's floor go by volume; room labels take the camera's floor from the levels of all its volumes together, and show when the camera is inside any of them; a room is found, and routed to, under the building's name; the film goes only into its first volume (`planPlay`, `viewer/cinema-math.js`).

- **Ceilings:** a room of `fitout` can have a row of the kind `ceiling` (`blender/scripted/room_fittings.py`): tiles of 2 by 4 feet with light panels, vents, sprinklers, loudspeakers and smoke detectors. A row without places gets those of `layout`, by the size of the room. `bond` staggers the tiles and `lines` are lines of light from wall to wall, as in the lounge on floor 2 of the college. Flat parts have only the face that looks down. The colour `#f6f7fb` is for light panels only.
- **Seats:** a chair of `fitout` stands on four legs (`side_chair` in `office.py`) or, with `star`, on five arms. A `sofa` has a cushion for each sitter.
- **Floors:** a slab of the kind `terrazzo` has the picture that `viewer/terrazzo-math.js` draws (a row of `viewer/surfaces.js`): grey chips, polished, without a shown repeat or a joint. `tiles` in a `fitout` is a floor of dark tiles over a rectangle, as before the restrooms of the college. A floor's `skirting` and `door_paint` are the colours of its base and of its shut and wooden doors.

## Small rooms

`viewer/smallrooms.js` keeps one state for each room of `viewer/smallrooms.json` whose `place` is the one the visitor is in, Montclair or Bloomfield. `app.bringSmallRooms` loads it once, after the scene stands or for the first trip, and is asked again after a failure. A place outdoors with things on it, such as a bench (`open`), goes the same way; it has no door and its volume does not join the interiors.

```
  away --> coming: a walker is within 40 m of the door (`ROOM_COMES`)
  coming --> standing: the file and the pictures on its walls are in, decorated and compiled; the door unlocks, its volume joins the interiors, `room` { id, root }
  coming --> away: the walker is 70 m away (`ROOM_GOES`) or has left the place; the download stops
  coming --> lost: a download or the file failed
  lost --> coming: a step after the pause of `retryWait`, which grows with each failure
  standing --> away: the walker is 70 m away or has left the place; the door locks, `room` { id, root: null }, the memory is given back
```

- **Guards:** only a walker brings a room (`app.away` is the place, walk mode, `player.placed`), or a link or a reload whose spot is inside it: `app.setMode` waits for the room (`wait`) before it puts the walker there, and a later mode change wins, as the shell alone has no floor. A look from above in between leaves a room that stands where it is. The door is locked in every state but `standing`.
- **Movement:** while the camera is in the room (grown by 1 m), its `MOVE_*` nodes go to and fro by the time spent inside, and a step that moved one asks for a frame, 15 a second at the most (`createAsker`). In their own pause (`rest`) they ask for none. At rest (`app.rests`, see "Nothing draws forever on its own") they stop where they are, all together, and go on at the next input. With reduced motion they stand halfway and ask for none.
- **Pictures on a wall:** `pictures` in `viewer/smallrooms.json` (place, size and file in `models/kit/art/`, with a smaller file for the lite profile). They load with the room and go with it; a walker who leaves stops their download too. The office 2012 of the College of Communication and Media has its anniversary picture and the label beside it that way.

## Cards

`viewer/cards.js` knows two states of a card, `lies` and `found`, and reads them from the saved record (`campus-cards`, docs/VIEWER.md "What is saved").

```
  lies  --> found: the walker picks it up: E, `#card-near` or a click on the card, which are there on foot while the eye is within 2.2 m and looks its way (`finds` in `cards-math.js`)
  found --> lies:  only when the saved record goes (another tab, or the browser's own controls)
```

- **A card that lies there** is a mesh in its room. The walker notices the nearest one within 12 m of their eye with nothing between (`notice` in `viewer/cards.js`): one ray from the card to the eye (`sightLine`, `cards-math.js`), asked for again after 0.25 m or 0.5 s. What is noticed has the hum (within 5 m), turns the character's head (`player.notice`, `viewer/avatar.js`) and glints: farther than 3 m a spark of 30 CSS pixels stands over it, nearer a light crosses the card. The spark grows and fades with the glint and keeps 0.45 of its strength between two. For a walker seen from behind it stands 0.9 m over the card at any distance, and nothing hides it, as the character's back would. The glint asks for frames, 15 a second at the most, while it runs. All of it is for a walker only, and ends with walk mode, the find or the room. At rest (`app.rests`) it ends the crossing under way and waits (`glintClock`); the first input starts the next one at once. A low battery alone does not stop it: it shows where a card lies. With reduced motion the spark stands still, nothing crosses the card and no frame is asked for. Its programs and pictures go to the graphics chip when it is laid (`held.ready`), so that the pick-up does not wait for them. A found card is not laid.
- **Cards near each other:** two cards lie more than 40 m apart, or a wall stands between them (`tests/left-things.test.mjs`). One behind a wall does not hide one in the same room.
- **A card that hangs** (its `up` points to the sky) can be taken from its front only, not through the wall (`front` in `finds`). The line that says whether a walker sees it begins 6 cm before it, clear of its tack (`sightLine`).
- **On a find:** the record is read again before it is written, so a find in another tab is kept. Then the pile has the card, `app.say` gives its words, the chime plays and `card` is emitted.
- **A card in the hand** (`viewer/card-held.js`): none, wait, in, out.

```
  none --> wait: it is picked up (the mesh leaves the world), or chosen in the pile; the world is drawn once more
  wait --> in:   that picture is kept as the background, the hand comes to the card where it lies (0.16 s) and brings it to the eye (0.45 s). One from the pile comes in the hand from under the view
  in   --> out:  Escape, the X or a click beside it; the hand takes it out of the view, down on the side of the button of the pile (0.28 s)
  out  --> none: the world is drawn again. Walking on (`walkedOn`: 2.4 m from its place, or 0.4 m after a stop), the end of walk mode, a camera that leaves and reduced motion go from `in` to `none` at once
```

- **The turn** (`turnWrist` in `cards-math.js`): front, back, and on the way to one of them. The wrist is a spring on one angle, 0 to half a turn. A new turn in the middle goes back from where the card is. The hand never lets go; with reduced motion the other side is there at once, still held.
- **The page's part** (`viewer/card-view.js`): hidden, front, back. `body.holding` hides the rest of the interface, and the mouse is let go. The text of the back (`.ticket`) lies on the card: each picture of the card gives it the card's own pose, and it shows while the back faces the eye, also on the way out. The type of a long back goes down, to 0.82 of the reader's own text size at the least, until all of it is in the frame; one that is longer even so scrolls with a finger and with the arrows, Page Up, Page Down, Home and End, wherever the keyboard is. From the moment the card is put away this part is `inert`, and it is hidden when the card is gone. After a tap or a click no ring stands round the button that has the keyboard, here and in the pile (`body.tapped`); the next key brings it back. A card from the pile goes back to it: the pile opens again with the keyboard on that card.
- **The type** (`viewer/card-type.js`): none, on its way, held, in. It is asked for when a card is laid or opens, or with the pile. What arrives while a card is in the hand waits (held) until it is put away. Then the cards are painted again. A load that fails leaves the fallback type, and the next request tries again.
