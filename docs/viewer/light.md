# Daylight, night sky and clocks

## Daylight against the photographs

By day the campus has the lightness and the colours that it has in photographs, not in one part by itself but as a whole: lit
walls, clay roofs, walks, lawns, trees, sky and the land to the horizon. The numbers come from ten drone photographs of
August 2016 to October 2024 and, for the lawns, from ground photographs of summer 2026 (© Montclair State University, looked
at for reference and not in this repository).

- **How it was measured.** The camera of each photograph is known to a few pixels. The viewer draws the same view at the same
  date and hour twice: once lit, once with one flat colour per material. Where the second picture holds one material, the median
  of the photograph is set against the median of the viewer. A photograph has its own exposure and its own white: each one is
  first divided by its own sunlit white walls, set to 0.58, the lightness they have in the viewer.
- **Exposure** (`exposureAt`, `viewer/haze-math.js`). 0.756 in broad day, so sunlit white walls keep their shape instead of
  burning out; 0.9 with the sun under 7 degrees and under a grey sky; 1.26 at night.
- **Sky** (`daySky`, `viewer/sky-math.js`). The clear sky of broad day follows six photographs read at the horizon, at 5, 15 and
  40 degrees and overhead: pale blue at the horizon, a full blue above, brighter toward the sun. It is laid over three's own sky,
  which is white near the horizon at any exposure that suits the campus, and only over the sky that is seen and that colours the
  haze; the sky that lights the shade is as it was. It fades out as the sun goes from 24 to 7 degrees (`broadDay`), so
  golden hour, dusk and night are as they were.
- **Surfaces** (`MEASURED` and `CLAY_ROOF_TONE`, `viewer/tone.js`; `COLOUR`, `blender/scripted/ground.py`). One clay for the red
  roofs, a warm sand grey for the walks, dark grey-brown mulch, and the brick of the plazas, of Calcia Hall, Freeman Hall and
  Sprague Library.
- **Land** (`LAND_LIFT`, `STREET`, `viewer/farview-math.js`). Lawns and the open land have one tone by position, about a
  seventh as light as the white walls. The drone photographs show the lawns of October, December and April (olive, 0.05 to
  0.09) and of August (0.08); photographs from the ground of July and August 2026 show them as a fresh green, a sixth to a
  fifth as light as the concrete beside them. The viewer's lawns go with the date, as its trees do: fresh green in summer, olive from December to March (`winter` of the grass, `viewer/surfaces.js`). Modelled asphalt lies
  between the old streets of the photographs (0.11) and 0.155, a little darker than their grey lots (0.19): `ASPHALT`, `viewer/tone.js`, and the asphalt of the paint sheets has the same limit (`sheetGain`). The streets past campus
  have the tone of the scripted roads (0.155), lighter than the old streets were in the photographs: US 46 and its side roads go
  over from one to the other, and a change of tone there read as the end of the road.
- **Air** (`STATES.clear`, `viewer/weather-math.js`). See "Haze".

| Lightness (linear, 0 to 1) on a sunny day, white walls set to 0.58 | Photographs | Viewer |
|---|---|---|
| Walks of concrete | 0.33 to 0.38 | 0.34 to 0.35 |
| Brick paving | 0.28 | 0.27 |
| Clay roofs | 0.12 to 0.19 | 0.19 |
| Lawns (photographs of autumn, winter and spring; the viewer in summer) | 0.05 to 0.09 | 0.08 to 0.11 |
| Mulch | 0.04 | 0.04 |
| Land from 1 km to the horizon | 0.07 to 0.12 | 0.10 to 0.12 |
| New York, 21 km away | 0.19 and 0.27 | 0.25 |

What is left: the houses of the town stand out at 0.17 to 0.40 where the photographs have 0.08, because in the
photographs trees hide nearly all of them.

## Night sky

What the sky shows after sunset, for the date and time chosen in the bar for sun and weather. The stars and the moon run nothing per frame except following the camera, and
they do not redraw a still view. The flashing obstruction lamps (below) do.

- **Stars** (`viewer/sky.js`, `viewer/sky-math.js`). The 892 stars of the Yale Bright Star Catalogue brighter than
  magnitude 4.5 (`viewer/stars.json`, 24 kB, 10 kB compressed), at their J2000 positions turned to the campus horizon
  by the sidereal time (IAU 1982; precession since 2000, about 0.3 degrees, is left out). One `Points` draw on a
  sphere 31 km out, inside the camera's far plane, so buildings and ridges hide them. Brightness follows the
  magnitude scale, compressed (`starBrightness`), colour follows B-V (`starColor`, kept pale). They fade in from
  the end of civil twilight to nautical dusk (sun 4 to 12 degrees down), and out toward the horizon where haze and
  the region's lights hide them. The file loads the first time stars are due, so a daytime visit never fetches it.
- **Moon.** Its position from the low-precision series of the Astronomical Almanac (about 0.3 degrees), corrected for
  parallax (up to 1 degree from the campus). It is drawn at its real angular size (0.52 degrees) as a disc facing the
  camera and lit from the sun's real direction, so its phase and the side it is lit from are right without a phase
  formula. Its dark patches are a rough sketch of the maria (UNVERIFIED shapes). By day only its lit part shows,
  pale. It brightens the night sky with its lit fraction (`look.setMoon`).
- **Twilight** (`look.js`, the sky shader). three's sky gives no light once the sun is 2.3 degrees down, which left dusk
  darker than midnight. From sunset until the sun is 13 degrees down the sky shader adds the sun's light from under the
  horizon (`twilight` in `viewer/sky-math.js`): a deep blue over the whole sky, an orange band where the sun went and a
  rose band opposite, over the earth's own shadow. The hemisphere fill has a rise of its own for the blue hour (`light` in
  `viewer/weather-math.js`), so the ground only gets darker from sunset into the night. Fair-weather clouds lose their
  last colour as the sun goes and then stand dark before the blue. Set by eye beside a photograph of the campus taken 23
  minutes after sunset; UNVERIFIED colours and strengths.
- **Ground under a low sun** (`up` in `light`, `viewer/weather-math.js`). The sky stays bright when the sun is low, but the sky picture that lights the scene does not, so streets and lawns went nearly black under a blue sky. Under 38 degrees of sun the upper
  half of the hemisphere light grows, up to 4.6 times from 8 to 5 degrees, and goes back by 3.5 degrees under the horizon; its lower half stays as it was, so walls keep nearly their tone. A street in shade at sunset shows at 44 of 255 under a sky at 155, where it had 23. Dark
  clouds do the same by `lift`. UNVERIFIED, by eye and by what a surface of that color can show under such a sky.
- **Dark days** (`dull`, `viewer/weather-math.js`). Lamps and lit windows go by the height of the sun less 14 degrees times `dull` (`duskAt`): in a storm the lamps come on with the sun about 6 degrees higher than on a clear day, in rain 2. Rooms with their light on
  show through the glass on a dull day too (`giDull`, `viewer/glass-look.js`). UNVERIFIED, by eye.
- **Golden hour, opposite the sun** (`goldTint` in `viewer/sky-math.js`). three's sky is one flat grey there while the sun
  is low, and under 4 degrees it fell to a brown darker than the dusk that follows. Two photographs of New York from the
  campus (2023-02-11, and 2020-02-17 at sunset) show it cream to orange over the horizon, pale from about 4 degrees up and
  bright until the sun is gone. So the sky away from the sun is multiplied by a tint near the horizon (from sunset until the
  sun is 14 degrees up) and by up to 2.2 with the sun between 3 degrees down and 6 up. A test walks from golden hour to dusk:
  it only gets darker. How strong the colours are from day to day is UNVERIFIED.
- **Light dome** (`nightSky` in `viewer/sky-math.js`). The night sky over Montclair is never black: a navy glow low in every
  direction under a dark blue zenith, in two peaks with a dip between (`domeShape`): a broad glow and a bright core toward
  Midtown Manhattan (bearing 124 degrees), a weaker core over Newark and its airport (168 degrees), standing higher over the
  cities, and at the feet of the towers a pale band half a degree high. The colours and the band are set by a photograph of
  the towers from the campus (2019-11-13, an hour and a half after sunset); how the glow goes on above 1.5 degrees, where the
  picture ends, and away from the city is UNVERIFIED. The sky never gets brown between blue dusk and night (a test walks
  through it by quarter degrees). The environment sky has it too, so night reflections and the haze colour follow.
- **City lights.** The far houses (`far_houses.glb`, the house proxies in `context.glb`) light windows on their walls
  (the same panes that are dark by day; the proxies in cells of 3 m by 2.8 m storeys) one by one as it gets dark, up to one in four, from the sun 2 degrees up to 6 down. Which
  windows are lit is a hash of position: a pattern, not data. The materials' own shaders, no extra draw. New York
  comes on over the same time (`skyline.light`; see "Skyline").
- **Light after dark** (`look.js`). The hemisphere fill rises at night (sky `#5a6d96`, ground `#262a33`, up to 1.1). The one
  key light, by day the sun's, turns while its strength is 0 (`keyDirection`, `viewer/weather-math.js`): after dark it is a cool
  light (`#bcc8e2`, 0.3) from high toward the light dome over New York, so paths, lawns, walls and trees keep their shape at eye
  level and from the air. The warm light that the ground throws up onto the walls falls to a fifth, so lit windows stand out. Each light that shines is there at every hour. The first time the sun is under 4 degrees, a dark point light joins them, and the programs that know the lamps are built in the background (`viewer/extras.js`, `docs/areas/drawing-speed.md`). The exposure grows from
  0.9 to 1.26 while the sun goes from 1 degree up to 5 down (`exposureAt`, `viewer/haze-math.js`; broad day has less).
- **Lamps** (`look.js`, `viewer/lamp-math.js`, `viewer/lamp-glsl.js`). A lamp is known by its glass: posts placed as
  `Lamp_` instances, and every body of lamp glass in the scripted ground's meshes, by its material's name (`lampKind`,
  `bodies` in `viewer/lamp-math.js`; glass longer than 3 m is a pane). Its kind says how large its glow is, in what
  colour, how much light it throws and how high it hangs: a post on a walk, a light over a car park, a bollard, a festoon's
  bulbs (`clusters`: a string lights the ground as a few lights), a canopy light, a blue emergency phone. The globe and collar of one post count once (`onePerPost`);
  heads less than a metre apart are the letters of a lit sign and light nothing. The site build lists the lamps of all tiles once (`tools/web-export/lamps.mjs`, `lampsOf`) in the
  manifest, because the viewer holds only the tiles near the eye and a detail level has no lamps; a checkout without the list takes each tile's lamps as it comes in. They
  go on round sunset at full strength (`lampsUp`), as a photograph of the campus from three minutes before sunset shows. Each
  head gets an additive glow sprite just before its globe (a post's is 2.5 m, never more than 6% of the view's height; in rain, snow and fog it
  swells into a halo and dims with distance). **The light they throw** is one map seen from straight above (`paintLamps`), so
  every lamp of the campus lights the ground, walls, crowns and wet paving round it and none costs a light of its own. A
  texel holds the way to its lamp, the lamp's height and the light on level ground; every Standard material makes one light
  of it. The map lies round the view, a kilometre wide, two from the air (1024 texels, 512 on a phone); it is painted on the
  CPU after dark only, when the view has moved an eighth of it or lamps came in with a tile. It has one colour, so a blue phone
  keeps its glow alone, and knows no objects: light reaches round a corner, and only a walking character throws a shadow in it (see "Walking character" in [walking.md](walking.md)). What faces a lamp gets up to 2.9 times
  the light of level ground there, a character never more than that ground (UNVERIFIED, by eye: with more it shone). The lit ground
  throws a quarter of that light back (`BACK` in `viewer/lamp-glsl.js`, UNVERIFIED, by eye): the underside of a roof gets all of it, a wall half, the
  ground none, so the platform roofs at Bloomfield station are not black over their lamps. Where a lamp's light only grazes a drawn surface, the
  face's own direction counts (`LAMP_FACE`) and not its relief, or concrete looks like rock. A character also gets
  a part of it back from the lit ground, on the side away from the lamp too, and after dark the sky draws the edge of what looks up, so that a dark
  figure stands out where no lamp is near (as in [Team Fortress 2](https://steamcdn-a.akamaihd.net/apps/valve/2007/NPAR07_IllustrativeRenderingInTeamFortress2.pdf), section 5.2; the strengths are UNVERIFIED, by eye). Falling rain and snow shine in the lamps
  nearest the view (`nearestLamps`; 4 on Low, 6 on Medium, 8 on High, `QUALITY.lamps`). UNVERIFIED colours and strengths, set by eye.
  Inside an open parking deck the build names what the deck's own lamps light (`deck_lit_…`, `redhawkdeck/materials.py`): those
  walls, slabs and tubes glow in their own colour after dark (`litSurface`), so its floors stand lit behind the openings. The gas station on US 46 is
  lit the same way (`station_lit_…`, `route46/materials.py`), with the lit signs there; the lamps in its roof are lamps like the others. The red script over the door of Café Diem (`sprague_lit_cafe_sign`) is lit by day too (`alwaysLit`), as in the photographs. The small lights in the canopy over it (`lamp_downlight`) throw a twelfth of a street lamp's light and glow 0.4 m wide. The neon round the eave of the Red Hawk Diner burns blue and red, as in two night photographs in The Montclarion (kinds `neonblue` and `neonred`): each tube is one long body, so its glow is a row of sprites half a metre apart (`along`), and a wet road mirrors both tubes in one violet (`mirror`), because only four or eight lamps have a place there. Its sign is lit in shares of its own colours (`litSurface`). Buildings have their lamps in the glass of the street lamps (`lamp_lens`): a piece shorter than 0.42 m (`SMALL`) counts as a lamp on a wall (`wall`, but not on the poles of `POLES`), with three tenths of the light and a glow of 0.9 m. The same holds for a globe shorter than 0.41 m (`SMALL_GLOBE`): the posts of the campus carry globes of 0.51 m, its wall lanterns 0.23 to 0.40 m. The two floodlights on the roof of the Student Center (`roof`) light the plaza from 13 m. A lamp of the street kit with two heads has two lights.
  The ceiling over the pumps (`station_lit_ceiling…`) shows pale by day too (`groundLit`): in the world the sunlit ground lights it from below.
- **Shop windows** light the pavement after dark (`viewer/shine-math.js`). `shopLamps` puts a small lamp a meter behind each 4.6 m of shop glass, by the rooms that `viewer/window-math.js` found, and `shines` says which are on: a shop that
  is closed throws no light. These lamps have the upper half of the lamp map for themselves, because a texel holds one way to the light: in one map with the street lamps they pulled the light off the walls above them. Their light
  reaches 11 m and ends 1.5 m over the lamp, so it falls on the pavement, parked cars and walkers and not on the upper floors. The campus's glass walls at the ground do the same. The glass of a residence hall does not. UNVERIFIED strengths (`SHINE`), by eye.
- **Floodlights** of the sports fields are lamps too (`field` in `viewer/lamp-math.js`), but off (`look.setFloods`): the film turns
  them on for a shot, and Sprague Field for a walker at dusk (see "Finds"). All heads of one mast are one light. The map of
  the lamps' light holds a lamp no more than 18 m over the ground, so a mast stands in it at 8.5 m (`MAST_LOW`) with the reach
  of its real height. No lamp shines on ground or walls from lower than 30 degrees (`viewer/lamp-glsl.js`; a ceiling takes the lamp's true direction, so its light fades), and artificial turf keeps
  the lawn's small share of sheen (`spec` in `viewer/surfaces.js`): else a floodlit field turned white far from the eye, like plastic.
  Floodlights are aimed so that the light lies even: where many lamps add up, `evenLight` in `viewer/lamp-math.js` holds
  the sum under 2.1 times one lamp's light, so the seats and walks under a mast keep their colour, and on snow the lamps'
  light is damped the more the brighter it is (`viewer/lamp-glsl.js`), as in a camera set for snow (UNVERIFIED numbers, set by eye).
- **Traffic lights** (`viewer/signals.js`, `signals-math.js`). From dusk, and in weather as thick as rain, each lit lens of Bloomfield's signals shines and has a soft halo; by day the
  glass keeps the color of the model. The lenses are read from the shapes: in the street kit by the color of lit glass (`litAs`), in the squares by the names `signal_green`, `signal_red`
  and `sign_d9552b` (the hand). Every hand-built head has a green lens that is bright: at a crossing (60 m) the street that most heads look along keeps it, and the others show red (`turns`,
  UNVERIFIED). The lights are steady, those that flash in the world too. All are one mesh in one draw call. On Low and Medium they light nothing round them; on High wet ground mirrors them. A lens is never drawn smaller than 0.16 % of its distance.
- **Obstruction lamps** (`viewer/beacons.js`). Glass whose material name holds `lamp_beacon` is a red lamp on a tall tower
  (kind `beacon` in `viewer/lamp-math.js`). It comes on with the campus lamps, and by day in rain, storm, snow and fog
  (`beaconsUp`). It lights nothing round it and costs no light of the scene: all of them are one draw call of points,
  painted over what is behind them, because an added red vanishes against bright fog, and never smaller than about 0.6% of the
  view's height, so the lamps show from all over the campus. The glass itself stays plain red glass. On each tower the
  lamps at the top and at the middle height flash together, 30 times a minute, with a fade of half a second on and off
  (`flashing`, `flashAt`); those between burn steadily, as a [lamp maker's summary](https://www.flashtechnology.com/wp-content/uploads/2020/01/FAA-Advisory-Circular-70-7460-1L-key-changes.pdf)
  gives FAA circular AC 70/7460-1 for a tower of this height before its edition of 2015. Which lamps the real tower has and which of them flash is UNVERIFIED: no photograph shows them. A still view draws one frame
  for each step of a flash, 4 a second, and only with a flashing lamp on the screen; under reduced motion, on a low battery and 2 minutes
  after the last input or move of the view (45 s on lite) all of them burn steadily.

## Tower clocks

The clocks on University Hall's tower (north, east and south sides) and on the tower of the NJ Transit deck (north side)
show the time the campus shows (`app.time`), as the clocks in Montclair show it: the real time, a chosen one, the default
afternoon or the film's. `viewer/clocks.js` turns their hands; the pure parts are in `clocks-math.js`.

- **Nodes.** The build (`blender/scripted/clocks/`) makes a dial, the mesh `SW_clock_<clock>_dial_...`, and two hands,
  the nodes `CLOCK_<clock>_hour` and `CLOCK_<clock>_minute`. The hands stand at twelve and carry extras `clock` in Blender
  world axes: `{ id, hand: 'hour' | 'minute', centre, axis }`, the middle of the dial and the way it faces.
- **Turning.** The hands are set when their tile arrives (`tile`) and at every `sun` event. A picture is asked for only
  when an angle changed. Nothing runs per frame. Seconds count too, so a hand may stand between two marks.
- **One pair of hands.** A tile with a clock is in no detail level (`hasClock` in `tools/web-export/pack.mjs`): it is drawn
  whole at every distance and stays in memory on lite. The dial and its hands are culled together, as if their radius
  were 20 m (`CLOCK_R` in `look.js`), so a dial never stands without its hands.
- **No obstacle, no shadow.** The hands are left out of the collision (`world.js`). Dial and hands cast no shadow: they
  hang closer to the wall than the shadow map can tell apart.
- **In front of the wall from afar.** From 650 m the depth buffer cannot tell a dial from the wall 5 cm behind it, so dial,
  hour hand and minute hand are drawn a few of its steps ahead (`stepsAhead` in `clocks-math.js`, `look.js`).
- **After dark** the dials are not lit. No photograph shows them lit (UNVERIFIED).
