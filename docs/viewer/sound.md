# Sound

## Ambient sound

`viewer/sound.js` plays the campus's sound behind the speaker button at the top. It is off by default; the choice is
kept in localStorage. Every sound is a real recording, free of copyright, under a Creative Commons licence, or the maintainer's own (the trains); nothing is
synthesised but Screech's call (below) and the hum and the two notes of a card (`viewer/cards.js`, `chime-math.js`), which stand for no real sound; the walker's steps make no sound (Joe, 27 December 2026, [recorded in #721](https://github.com/jamditis/campus-explorer/pull/721); `tests/sound.test.mjs` holds
the modules to the first). Everything goes one of two ways to the master gain: what sounds outdoors through `outside`, a
low-pass filter and a gain that stand for the walls, and what sounds in the room through `inside`.

**Beds** (field recordings, `viewer/sound/CREDITS.md`). `layerGains` in `viewer/sound-math.js` sets each
bed's gain from the day of the year, the sun, the height and the place; `season` holds the days (UNVERIFIED, set from
what these animals do in New Jersey, not measured on the campus):

| Bed | When |
|---|---|
| `spring`, `birds`, `winter` | by day; most at sunrise (`birds`); April and May, spring to autumn, November to March |
| `cicadas` | July to September, most in the heat of the afternoon |
| `insects`, `crickets` | after dark, summer and to October |
| `peepers` | spring nights, loud at the two ponds (`PONDS`), faint elsewhere |
| `leaves`, `dry` | trees in leaf; dry leaves in autumn; more in wind |
| `traffic` | a faint hum everywhere that rises within about 100 m of a street of the place that is shown (`viewer/paths.json`, `viewer/paths-bloomfield.json`), 8 dB softer at night |
| `wind` | under everything, louder high up |
| `room`, `vent` | indoors: the air of a large empty hall, the ventilation of a small room (`indoorGains`) |

Animals fade as the camera rises, full at 40 m over the ground and gone at 400 m. The weather's shares apply on top.
A bed is fetched the first time its gain is over 0.005, stops 12 s after it falls under that, and leaves the memory after 2
minutes more.

**No people without people.** The buildings stand empty, so nobody is heard in them: no voices, no steps, no busy hall (Joe,
28 December 2026, [recorded in #725](https://github.com/jamditis/campus-explorer/pull/725)). The crowd at Sprague Field at dusk, the match in the ice arena and the practice at
Chapin Hall belong to "Finds".

**No loops to the ear.** `viewer/sound-bed.js` plays each recording as two voices, to the left and to the right. Each voice plays
passages of up to 16 s from random places (`passage`), each 3 % faster or slower at most, faded one into the next with equal
power; six seconds are always laid out ahead. On top of that each bed's gain swells and falls by itself (`breath`), by 1 to 7 dB over
9 to 24 s, and the leaves with the wind.

**The mix is layered: each sound as loud as it is beside the others** (Joe, 28 December 2026, [recorded in #725](https://github.com/jamditis/campus-explorer/pull/725)).
No module sets a loudness of its own. `viewer/sound-levels.js` holds one table for every recording, `LEVELS`, in dB(A) as in the
world: light wind 28, leaves 30, a spring chorus 50, a wren 65 and a crow 70 at 10 m, a train 88, near thunder 97. A few are known from
published figures (the file names them); the others are UNVERIFIED, set between those. One law leads from there to a gain:

- **Distance** (`fromAfar`): 6 dB less for each doubling, and a little more for the air. It holds for each call, the train, the bell, the
  doors, the hawk; the air also takes the high tones of what is far.
- **The loudspeaker** (`played`): the world has 100 dB between a leaf and thunder, a room with a loudspeaker about 30. So 10 dB in the world are 6 dB
  here, over 60 dB(A) 3 dB, and nothing goes over -11 LUFS. The order stays, the steps are smaller. HDR audio in games does the same.
- **Depth** (`DEPTH`, `viewer/sound-bed.js`): in one recording too, not every bird is as near as the next. Each passage has its own distance: near and
  clear, or up to 14 dB softer and dull. A sound that is all round, such as the air of a room, has none.

The recordings are stored equally loud (beds -23 LUFS, calls -20 LUFS at their loudest 0.4 s), only so that the table means the same for each.
To change a balance, change its line in `LEVELS`; to add a sound, add its line (a test asks for it). The master goes through
one gentle compressor (`GLUE`): thunder or a near call pushes the rest down a little and nothing clips; `TRIM` takes its make-up gain
back. Measured with the real modules in an offline audio context, 40 to 100 s for each scene: a spring dawn -26 LUFS, a July afternoon -23,
a summer night -26, a winter day -27, rain -27, a storm -19, the College's lobby -35, an office -36. Alone, in the spring dawn: birds near and
far -27 (from -43 to -17 as they come and go), the street 12 m away -31, wind and leaves -36.

**Single calls** (`viewer/sound-life.js`): a robin, a song sparrow, a wren, a nuthatch, a woodpecker, a jay, crows, a flicker, a killdeer, red-winged
blackbirds at the ponds, geese overhead, an owl on winter nights. `callsNow` lists what can be heard now and `callGap`
says when the next comes. A bird sings on from the same tree for a few calls (`bout`), never the same take twice in a row, some loud and
some soft. A call comes from a real tree near the visitor (`app.treesNear`) through a panner, so it has a
direction and a distance.

**The trains** (`trains` in `viewer/sound-life.js`) sound the same way in Montclair and in Bloomfield: recordings of NJ Transit trains, each
part from its own place on the train, within 900 m. What is heard follows from the train's speed and its way to the next stop (`trainPhase` in
`viewer/sound-math.js`), not from a clock:

| The train | Heard | From |
|---|---|---|
| rolls | its wheels (`train`), faster and louder with its speed, 9 dB for twice the speed | the part of the train nearest to the visitor |
| has its locomotive on | `engine`: soft while it stands or rolls, 13 dB louder while the train gains speed | the locomotive |
| is 200 m from a stop | `trainhorn`, one of three takes, by every second train of each direction (`blows`) | its front |
| is 180 m from a stop, until it stands | `trainbell` | its front |
| is 12 m from a stop | `trainbrake`, the squeal | the nearest part |
| stands, and again as it leaves | `trainbrake`, the air, one of two takes | the nearest part |
| closes its doors | nothing: the warning is not recorded yet | |
| passes a stop | its wheels and its locomotive, no bell and no horn | |

Of several trains each part is heard from the one that is loudest in it. **The horn:** no train blows for a level crossing. All 12 in Montclair are in
the township's [quiet zone](https://montclair.ss19.sharpschool.com/our_community/train_safety) since 31 January 2011, and Bloomfield's modelled
line has none (OpenStreetMap). None blows at Montclair Heights, where one of these crossings is. At a station no federal rule asks for a horn; [the railroad
decides](https://railroads.dot.gov/regulations/federal-register-documents/2026-17786). The recordings have one, and then the bell, as trains come into
a station; that it is every second train is UNVERIFIED, as are the distances. A real horn has over 100 dB(A) at 10 m; here it has 96, so it is
never louder than near thunder, and it swells over its first 60 ms.

**The hour bell** (`BELL`, `strokes` in `viewer/sound-math.js`): while the campus goes by the clock, the bell in the south
gable of Cole Hall strikes the full hours, one stroke for each: three at 3, twelve at noon and at midnight (Joe,
27 December 2026, [recorded in #723](https://github.com/jamditis/campus-explorer/pull/723)). It is heard from its place, so it is loud on the lawn before the hall and
faint at the stadium, and through walls inside. A time that the visitor chose stands still, so nothing strikes then, and
a recording that comes more than 5 s after the hour is not played. The stroke is another college's bell tower, and how far it carries is UNVERIFIED.

**Screech's call** (`viewer/sound-walk.js`): on `jump`, in third person as Screech, one take of `screech`, never over the last one, and none
when it comes more than 0.2 s late. When they open up to float (`glide`), the call stops, for they hold their breath; it comes out when the float ends. It is the one sound that is made in code (`tools/sound/screech.py`), stored as a file like the others.

**The walker** (`viewer/sound-walk.js`): in walk mode, rays to the ceiling and the walls give the room's size every
0.4 s. In a building with rooms (`app.interiors`: `viewer/rooms.json`, and the rooms that stand in Bloomfield) the outside is dull and quiet (`throughWalls`), less so near an open
door; a deck or a canopy counts by how closed its sides are. Entrance doors are heard as they open and shut (the `door` event of `viewer/doors.js`).

**For other modules** the sound gives its recordings: `clip(name)`, the takes of a single sound, and `loop(name, out)`, a loop
that runs into `out`, silent until its gain is raised. The rain and the thunder (`viewer/weather-sound.js`) and the moments of
"Finds" use them; each file is fetched the first time it is wanted.

All levels are UNVERIFIED: set by meter from the recordings, not measured on the campus.

The gains follow the sun and the date of the time shown, so the film's clock moves them too. They are worked out again on
a camera move (at most four times a second, and once a second while the sound plays so the last move counts; the height
over the orbit target in orbit, eye height in walk, and over the built collision under the camera, twice a second, in
fly) and on a new sun position, and glide to the new value. The browser loads one format: Opus in WebM where it plays it,
else AAC (Safari on iOS); if decoding the Opus file fails it falls back to AAC. The passages stay inside `loopBounds`,
which skips the silence an encoder adds at either end.

Autoplay rules: the AudioContext is created only on a tap or key. With the saved choice on, the sound starts at
the first tap or key on the page. A hidden tab, a low battery (the sway rule), and a browser interruption (a phone
call) silence it; it comes back when they end. The film keeps the sound as it found it: silent if it was off.
States: docs/STATE-MACHINES.md "Ambient sound".
