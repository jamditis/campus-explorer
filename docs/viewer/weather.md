# Weather and the time now

## The campus as it is now

The campus opens at the time and in the weather it is in Montclair: after dark
with the lamps and the windows lit, in rain when it rains. Neither is stored; both hold until the visitor chooses another.

- **Time** (`viewer/clock.js`). `app.followTime()` puts the sun where it stands now and goes on with it once a minute, from
  the frame loop, so not while the page is hidden. Any other `setTime` ends it (`app.time.live`). In the bar for sun and weather (`viewer/sky-bar.js`) Now goes back to the clock, the actual weather and the trees of the date together; `app.resetTime` is the default light.
- **Weather** (`viewer/weather-now.js`). `app.weatherNow.follow()` asks for the last hour's reports from the airport in
  Caldwell (KCDW), 4 miles west of the campus, takes the newest that says something (`readReports`, pure) and sets it with
  `by: 'live'`: what falls first, then fog that hides a kilometre, then the cloud (few clouds count as clear, scattered and
  broken ones as cloudy). Light and heavy rain and snow fall as such (`stateAt`), and what stopped within 45 minutes leaves
  the campus wet. It is there at once under the loading screen, else as a change of 6 s. It asks again every 10 minutes
  while the page is in front. The report's wind (`windOf`: speed, gusts, bearing) flies the flags and carries the clouds and what falls. The weather drawer of the bar names the report and its wind (`noteOf`).
- **One other host.** Besides the trains' relay, `api.weather.gov` is the only host other than the page's own that the viewer asks, approved for this one
  use. The request is one fixed public address with no cookie, no page address
  (`no-referrer`) and nothing about the visitor or the view; the service sees the visitor's internet address and the site's
  origin, as every host a page asks does. The info box's notes say so. Nobody is asked while a chosen weather shows, and
  `sw.js` leaves the answer alone. No answer within 8 s, or no report younger than 3 hours: a clear sky, and the drawer says that.
- **Links** (`lightFor`, `lightIn` in `viewer/permalink.js`). A link to the campus as it is now holds neither time nor
  weather, so it opens as it is then. A chosen weather is in it, and a chosen time takes the weather it was seen in with it.
  A link with a time and no weather is from before there was any: its sky is clear.
- **The opening still** is of an afternoon, so it is blurred, and darker while the sun is down;
  the choice at the start says the time and the weather, and after dark offers the campus by day.
- **`?live=0`** opens the campus in the default afternoon under a clear sky and asks nobody. Every check, still and film
  opens the viewer that way (`still` in `tools/viewer-test/lib.mjs`; a test holds every tool to it), so that none depends on
  the hour. A check of the live opening gives the page a clock and reports of its own (`open(url, { now, reports })`).

## Weather

`app.weather` (`viewer/weather.js`) puts one of seven weathers over the campus: clear, cloudy, overcast, rain, storm, snow
or fog. Fog, and the mist after rain, lie on the land of the place that is shown (`layerOf`, `app.land`), and thin out with the height over it. The view opens with the weather over Montclair now (see above); one a visitor chooses is made up for the view. The buttons are in the bar for sun and weather, the key is U (Shift+U goes back in orbit, where Shift is no run key), and a link holds a chosen one as `w=rain`.

`set(name, { seconds = 6, by = null, after = null, amount = 1, wind = null })` eases to a weather and emits `weather` `{ name, by }`; `seconds: 0` cuts to
it, ground and all. `after` goes with 0: as if that weather had stopped this moment, so `set('clear', { seconds: 0, after: 'rain' })`
is a wet campus under a rainbow. `amount` makes rain or snow light (under 1) or heavy (over 1). `hold(t)` stops the weather's clock at `t` seconds for stills; `step(dt)` moves everything on by
`dt` seconds, the change included, for films made frame by frame; `hold(null)` gives the clock back.
`keep()` returns a function that puts the weather back as it was, a change half way and the snow or the wet on the ground
included (the film). `ready` is false while the falling rain or snow is still loading or the bare trees are growing. `state` holds the numbers of the moment.

- **Only numbers change.** Every material carries the weather's shader text from the start (`viewer/weather-glsl.js`,
  joined to three's chunks once by `look.js`), and each block is skipped while its uniform is 0. A weather changes uniform
  values, light strengths and colours, the direction of the one shadow-casting light, and whether its own meshes show. It
  must never change the set of lights, `castShadow`, `shadowMap.enabled`, a define or a cache key: each of those compiles
  every material again while the visitor watches. The exceptions are water and snow on the ground, and the lamps with the
  walker's shade: their programs are built in the background at their first use (`viewer/extras.js`, `docs/areas/drawing-speed.md`).
- **State** (`viewer/weather-math.js`, pure). One flat record of numbers per weather (`STATES`); `between` blends two of them
  in the order the eye expects: wind, cloud from the west, light, distance, and the rain last; when rain stops it stops
  first and its cloud leaves last, to the east. The ground remembers (`stepGround`): wet in 8 s and dry again in 90, white
  in 20 s, then the snow lies a minute and melts in another. All looks are UNVERIFIED, set by calculation and by eye.
- **Light** (`look.js` `applyLight`). Under a grey sky the key light turns to the sky overhead while it is dark, with a 512
  pixel shadow map: soft dark patches under trees and eaves. The horizon colours of the haze are the clear sky's with the
  cloud's laid over them in JavaScript (`mixHorizon`), so nothing is read back from the GPU while the weather moves. Cloud,
  drops and flakes grey the haze (`hazeBlue`): a ridge that is blue on a clear day is grey in rain.
- **Wet and white ground.** One block at the top of three's `lights_physical_fragment` darkens and glosses what is wet, stands
  puddles on level paving and lays snow on what faces up. Wet ground mirrors the sky alone, so a low ray shows less of it than a steep one (`MAPS_TAIL`): houses and trees would stand there, and at full strength a puddle reads as ice on a clear day (UNVERIFIED, by eye). How each surface takes it is in `SURFACE`, by texture category. A roof
  or membrane holds its snow, unless it is of metal (`weatherOf` in `viewer/surfaces.js`, by its name and kind);
  in a lighter version of a square its vertices say so (`WX_ROOFS`). Soft ground
  takes snow whatever its normal says, so the low steps of a lawn drift over, and near the eye the snow lies in low drifts.
- **Lamps on wet ground.** After dark, wet ground mirrors the 8 lamps (4 on Medium) nearest to a point 30 m ahead of the eye (`mirrorLamps`, `look.js`; `MAPS_TAIL`, `viewer/weather-glsl.js`; `QUALITY.mirrors`), up to
  110 m away, and the 3 nearest traffic lights that look toward the eye. Each makes one highlight, which low rays draw out to a streak, at half of what the lamp's light on the ground would give (UNVERIFIED, by eye).
  The shader knows no walls, so `viewer/mirror-sight.js` asks the world first: a lamp is left out when a house stands between it and the spot that mirrors it, or before both as the eye sees them. Poles hide none. Traffic lights are not asked about. The floodlights of the sports fields are left out: they stand in the lamp list at a height made for the map. Dry ground and daylight skip it. Low leaves it out,
  and the shaders of a phone do not have it on any quality (`WET_LAMPS`, `viewer/lamp-glsl.js`). Pavement before a lit shop mirrors its window as a soft patch (`WET_SHOP`, same file).
- **Leaves.** Between a tenth and half white (`bareOf`) the trees that shed lose their leaves, each leaf by a number
  of its own, the far cards texel by texel. From the first one on, branches grown for that day stand inside the leaves
  in place of the summer wood (see "Bare trees in snow" under "Trees and shrubs"). They are asked for with the first
  weather that brings snow (`loadTwigs`); until they are in, the leaves stay on, and then take at least 4 s to come
  down (with reduced motion they are gone at once). When the snow melts, they come back the same way.
- **What is under a roof** stays dry: `look.js` draws one depth picture of the campus from straight above (240 m wide, 128 m on
  phones, four times as wide for an eye in the air; trees, glass and moving things left out) when the view has moved an eighth of it or a tile came or went, at most
  twice a second, and only while something falls or lies.
- **Fog** is a layer 45 m deep over the lower campus, not a distance: from the air the roofs and Manhattan's towers stand
  out of it, and the sky over an eye above it stays open (`low` in `STATES`). After rain a thinner one lies in the valley.
- **What falls** (`viewer/precip.js`, loaded with the first rain or snow): instanced draws. Rain and snow have two boxes round
  the eye each: a small one with drops you can follow, and behind it a wide one that makes the curtain; splashes have a third.
  The shader keeps each drop at its place in the world while the box moves with the eye. In a lens longer than the usual
  50 degrees the boxes move ahead into the narrow view (`fallAhead`), so that about as many drops show.
- **Drawing.** Rain and snow draw a still view 30 times a second (15 on the lite profile) and drifting cloud 4, for 2
  minutes after the last input or move of the view (45 s on lite; as long as a film or the tour runs); a drying or melting ground draws 2 until
  it is done. A closed sheet of cloud, but for a storm's, draws 1: it drifts so slowly and is so soft that no pixel changes by more
  than 2 of 255 in a second (`drawRate`). The film draws its clouds 8 times a second (4), and so does a night view toward New
  York, whose red lights pulse with the frames that are drawn. A GPU that makes most of the draws of 4 s later than an eighth of a second is spared the falling, until the next weather. With reduced motion or a low battery nothing moves: the sky and the ground still
  change. Lightning is left out with reduced motion; its flashes are 7 s or more apart, two pulses at most.
- **Sound** (`viewer/weather-sound.js`): recordings of rain, of a near strike, of thunder at a middle distance and far off, through the ambient sound's gain, so silent until
  that is on, and as loud as the weather is then. `rainMix` (`viewer/sound-math.js`) mixes four recordings of rain: soft rain on leaves (`rain`), single drops, most under a tree within 7 m
  (`drops`), a heavy shower (`downpour`), and rain on the window of the room the walker is in (`pane`). The rain swells and falls without a pattern, so steady rain turns into a shower and back; how much is UNVERIFIED. Thunder comes with the speed of sound, up to 50 s after its flash; a cut to other weather, or the speaker going off,
  takes back what is on its way (`hush`). Birds, insects and traffic give way (`STATES` `birdS`, `bugS`, `roadS`, `windS`).
