// How loud every sound of the campus is beside the others: one table of real loudness and one law from there to a gain,
// so no module sets a level of its own. The way of HDR audio in games: levels in the world, taken at the listener, then
// fitted into the narrow range that a loudspeaker in a room can play. docs/VIEWER.md "Ambient sound", "The mix".

/**
 * dB(A) in the world. A sound all round the visitor: at the ear, where it is fully there. A sound with a place: 10 m from
 * it. Known: crickets 40 dB(A) at 5 m and thunder 100 near by (National Park Service), moderate rain 50, a wren 85 dB at 1 m
 * (as its European kin). All others are UNVERIFIED: set between these by what they are, not measured on the campus.
 */
export const LEVELS = {
  // all round
  birds: 50, spring: 48, winter: 32, cicadas: 48, insects: 46, crickets: 40, peepers: 56, leaves: 30, dry: 30, wind: 28,
  hum: 28, traffic: 40, highway: 76, // far traffic everywhere, a street from 10 m, and a highway from 10 m: no car drives in the model, so none is near
  rain: 48, drops: 44, downpour: 56, pane: 38, // on leaves, under a tree, a heavy shower, on a window or a roof over the head
  brook: 40, fountain: 48, // from 10 m
  room: 32, vent: 28,
  crowd: 54, rink: 50, practice: 42, singers: 42, // as they reach the walker: across the field, through the walls, through the window
  // with a place
  robin: 62, sparrow: 60, jay: 66, crow: 70, crows: 68, wren: 65, nuthatch: 56, woodpecker: 56, redwing: 62, geese: 74, flicker: 66, killdeer: 64, owl: 62, hawk: 72,
  door: 56, screech: 58, bell: 96,
  train: 88, engine: 72, trainbell: 82, trainbrake: 72, trainhorn: 96, // its wheels at 15 m/s, the locomotive that stands, and the rest; a real horn has over 100, which would frighten
  thunder: 97, roll: 97, rumble: 97, // from 1 km, not 10 m
};

/** How much softer a far passage of a recording is than a near one, in dB: what has many places near and far (sound-bed.js). */
export const DEPTH = {
  birds: 14, spring: 12, winter: 14, cicadas: 10, insects: 7, crickets: 9, peepers: 12, traffic: 9, leaves: 5, dry: 5, wind: 2, brook: 2, fountain: 2,
  rain: 3, drops: 9, downpour: 2, pane: 5, crowd: 5, rink: 7,
};

const BED = -20, CLIP = -20; // LUFS of a recording at gain 1: two voices of -23 each, and the loudest moment of a call (tools/sound/cut.py)
const LOUDEST = -11;         // LUFS: what a loudspeaker plays cleanly beside all the rest
const FAR = 0.02;            // dB lost for each metre in air, leaves and ground, beside the spreading. UNVERIFIED

/** Loudness from the loudspeaker (LUFS) of what has `db` dB(A) at the ear: ten in the world are six here, over 60 only three. */
export const played = db => Math.min(LOUDEST, -20 + (db < 60 ? 0.6 : 0.3) * (db - 60));

/** dB(A) `d` metres from a sound that has `db` at 10 m. */
export const fromAfar = (db, d) => db - 20 * Math.log10(Math.max(1, d) / 10) - FAR * d;

/** dB(A) of a strike `km` away: the crack that has `LEVELS.thunder` at 1 km. `power` from 0 to 1. */
export const strikeLevel = (km, power = 1) => LEVELS.thunder - 20 * Math.log10(Math.max(0.3, km)) - km + 10 * Math.log10(Math.max(0.05, power));

/** Two sounds together, in dB. */
export const together = (a, b) => 10 * Math.log10(10 ** (a / 10) + 10 ** (b / 10));

/** The gain of a recording that runs on, and that of a single call, for `db` dB(A) at the ear. */
export const bedGain = db => 10 ** ((played(db) - BED) / 20);
export const clipGain = db => 10 ** ((played(db) - CLIP) / 20);
