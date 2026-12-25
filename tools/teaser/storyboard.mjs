// The trailer's plan: one shot after another on a clock of bars, as plain data. Places are world coordinates in metres
// [east, north, up], as in the models; times are UTC; a camera walks its spline by length with an eased speed.
//
// The clock: 72 beats a minute in 4/4. A bar is 80 frames at 24 frames a second, a beat 20. Every cut falls on a bar (or
// on its third beat), so the picture and the score need no other link than this file.
export const FPS = 24, BAR = 80 / FPS, BEAT = BAR / 4;
/** Seconds from the start of the cut to a bar and a beat, both counted from 1. */
export const at = (bar, beat = 1) => (bar - 1) * BAR + (beat - 1) * BEAT;

const shot = (name, bars, rest) => ({ name, bars, duration: bars * BAR, dots: 3, ...rest });

// ---- the places, once: both cuts use them ----
const DAWN = { time: '2027-01-15T12:04:00Z', weather: { set: 'snow', amount: 0.45, from: 30 }, grade: 'dawn' };
const STATUE = [-186.1, -112.2, 131.6];
const STORM = { time: '2026-10-28T19:40:00Z', weather: { set: 'storm', from: 12 }, shadow: { at: STATUE, half: 60 }, grade: 'storm', grass: true };
const DUSK = { time: '2026-10-24T22:12:00Z', time2: '2026-10-24T22:30:00Z', shadow: { at: [-175, -85, 131], half: 60 }, grade: 'dusk' };
const TOWER = { time: '2026-10-24T18:40:00Z', time2: '2026-10-24T22:44:00Z', shadow: { at: [-125, 270, 150], half: 130 }, weather: { set: 'cloudy', amount: 0.35, from: 0, rate: 30 }, sway: 40, grade: 'lapse', grade2: 'late', turn: [0.72, 0.98] };
const GOLD = { time: '2026-10-24T21:20:00Z', shadow: { at: [-150, 60, 120], half: 520 }, grade: 'land', high: [-150, 60, 120] };
// `dots`, `glow`: the size and strength of the stars and the far lamps at the cut's full size (README "Rain and points of light")
const NIGHT = { dots: 4.5, glow: 6, time: '2026-10-21T22:49:00Z', shadow: { at: [-150, 0, 120], half: 400 }, grade: 'night', high: [-150, 60, 120] };

// the Alumni Green through one year: one camera, never cut
const YEAR = [
  ['spring', { time: '2027-04-22T21:20:00Z', grade: 'spring' }],
  ['summer', { time: '2026-07-10T22:10:00Z', grade: 'summer' }],
  ['autumn', { time: '2026-10-26T20:20:00Z', grade: 'autumn' }],
  ['winter', { time: '2027-01-20T20:25:00Z', weather: { set: 'clear', after: 'snow' }, grade: 'winter' }],
];
const GREEN = { shadow: { at: [-105, -45, 136], half: 150 } };
const year = (bars, move) => YEAR.map(([name, look], i) => shot(name, bars, { ...GREEN, ...look, move, span: [i / 4, (i + 1) / 4] }));

// up from behind the trees until the land shows as far as New York, then on and back; night falls on the cut
const LAND = {
  pos: [[-430, 120, 150], [-470, 110, 188], [-540, 95, 240], [-640, 90, 275], [-740, 95, 300]],
  look: [[-100, 20, 126], [80, -80, 123], [300, -285, 120], [300, -290, 285], [300, -295, 308]], fov: [[0, 36], [0.5, 29], [0.84, 44], [1, 44]], ends: [0.6, 0.25],
};

// ---- the wide cut, 23 bars ----
const wide = [
  shot('train', 3, {
    ...DAWN, shadow: { at: [-14, 1170, 108], half: 90 },
    pos: [[-7.9, 1207, 108.45], [-8.9, 1203, 108.6], [-9.8, 1199.5, 108.75]], look: [[-16.2, 1125, 110.2], [-16.6, 1130, 110.2]], fov: 27, ends: [0.5, 0.6],
    train: { second: 24524.5, rate: 1.6 },
  }),
  shot('gates', 2, {
    time: '2026-06-22T12:20:00Z', shadow: { at: [-245, -235, 121], half: 80 }, grass: true, grade: 'summer',
    pos: [[-256, -287, 120.5], [-252, -273, 121]], look: [[-236, -200, 123.8], [-230, -180, 124.4]], fov: 34, ends: [0.9, 0.8],
  }),
  ...year(1, { pos: [[-150, -30, 141], [-160, -31, 148], [-174, -32, 160]], look: [[-90, -75, 139], [-92, -68, 138], [-95, -60, 137]], fov: 37, ends: [0.7, 0.6] }),
  shot('storm', 2, {
    ...STORM, pos: [[-191, -116.2, 129.9], [-189.6, -117.4, 129.8], [-187.9, -118, 129.75]], look: [[-185.8, -111.2, 131.9], [-186, -111.4, 131.9]], fov: 46, ends: [0.8, 0.6],
    flash: { at: BEAT, bearing: 40, top: 0.5, shape: 0.3 },
  }),
  shot('figures', 2, { ...DUSK, pos: [[-168.4, -92.2, 131.45], [-169.8, -89.6, 131.6]], look: [[-177, -82, 132.0], [-178.4, -80.4, 132.2]], fov: 40, ends: [0.8, 0.6] }),
  shot('clock', 2, { ...TOWER, pos: [[-95, 240, 166], [-92, 243, 171]], look: [[-136.5, 290, 169.5], [-135.5, 289, 170.5]], fov: 38, ends: [0.8, 0.8] }),
  shot('rails', 1, {
    time: '2026-10-24T20:40:00Z', shadow: { at: [-70, 880, 111], half: 110 }, grade: 'gold',
    pos: [[-90, 838, 113.6], [-79.5, 884, 112.4]], look: [[-70, 878, 112.6], [-54, 930, 111.6]], fov: 42, ends: [1, 1], train: { second: 58648 },
    shutter: { open: 0.5, n: 8 }, // the train and the near ground pass at 40 pixels a frame and more: without the blur of a real shutter they flicker
  }),
  shot('field', 1, { time: '2026-10-24T20:55:00Z', shadow: { at: [170, 1020, 118], half: 150 }, grade: 'gold', grass: true, pos: [[202, 958, 118.6], [184, 984, 121.5]], look: [[94, 1150, 127], [90, 1150, 125]], fov: 38, ends: [1, 1] }),
  shot('reveal', 3, { ...GOLD, move: LAND, span: [0, 0.5] }),
  shot('end', 3, { ...NIGHT, move: LAND, span: [0.5, 1] }),
];

// ---- the tall cut, 9 bars: its own cameras, for a phone held upright ----
const LAND_UP = {
  pos: [[-430, 120, 158], [-470, 110, 195], [-540, 95, 245], [-600, 92, 275], [-660, 95, 300]],
  look: [[0, -20, 118], [150, -120, 100], [250, -220, 85], [250, -225, 170], [250, -230, 260]], fov: [[0, 52], [0.5, 46], [1, 58]], ends: [0.7, 0.25],
};
const tall = [
  shot('train', 1, { ...DAWN, shadow: { at: [-14, 1170, 108], half: 90 }, pos: [[-8.6, 1204.5, 108.5], [-9.3, 1202, 108.65]], look: [[-24, 1130, 111.5], [-26, 1130, 111.5]], fov: 46, train: { second: 24531.5, rate: 2.4 } }),
  ...year(0.5, { pos: [[-150, -30, 141], [-160, -31, 150], [-172, -32, 160]], look: [[-98, -68, 140], [-98, -62, 136]], fov: 56, ends: [0.7, 0.6] }),
  shot('storm', 1, { ...STORM, pos: [[-190.6, -115.8, 129.8], [-189.6, -116.6, 129.75]], look: [[-186.1, -112.2, 132.3], [-186.1, -112.2, 132.3]], fov: 56, flash: { at: BEAT, bearing: 40, top: 0.5, shape: 0.3 } }),
  shot('clock', 1, { ...TOWER, weather: { ...TOWER.weather, from: 150 }, pos: [[-95, 240, 164], [-92, 243, 168]], look: [[-124, 284, 171], [-124, 284, 171]], fov: 52 }),
  shot('reveal', 2, { ...GOLD, move: LAND_UP, span: [0, 0.5] }),
  shot('end', 2, { ...NIGHT, move: LAND_UP, span: [0.5, 1] }),
];

const word = (text, from, to, more = {}) => ({ from, to, fade: BEAT, fadeOut: BEAT, x: 0.07, y: 0.8, align: 'left', lines: [{ text, size: 0.115, weight: 'Light' }], ...more });
const NAME = 'Montclair State University', WHAT = 'Walk and fly through the campus in 3D', WHERE = 'jamditis.github.io/campus-explorer';
// the end title: the university's crest as it is (capture.mjs takes it from the site), its name, what this is, the address
const last = (from, fade, end, more) => ({ from, to: end, fade, fadeOut: 0.01, ...more });
export const storyboard = {
  fps: FPS, shots: wide,
  // for the score: thunder on the strike, the tower's bell on the last beat of the time lapse
  markers: [{ name: 'flash', frame: 740 }, { name: 'bell', frame: 1180 }],
  cuts: {
    wide: {
      width: 1920, height: 804, fall: 3, shots: wide,
      titles: [
        word('Every season.', at(7), at(10) - BEAT / 2), word('Every hour.', at(14, 2), at(16) - BEAT / 4, { y: 0.92 }), word('Every train.', at(16), at(17)),
        last(at(22, 2.5), 1.5 * BEAT, at(24), { crest: { x: 0.1747, y: 0.08, size: 0.28 } }),
        last(at(22, 2.5), 1.5 * BEAT, at(24), { x: 0.2573, y: 0.1786, align: 'left', lines: [{ text: NAME, size: 0.135, weight: 'Light' }, { text: WHAT, size: 0.062, weight: 'Regular', gap: -0.046 }] }),
        last(at(22, 4), 1.5 * BEAT, at(24), { x: 0.2573, y: 0.352, align: 'left', lines: [{ text: WHERE, size: 0.058, weight: 'Regular' }] }),
      ],
    },
    tall: {
      width: 1080, height: 1920, fall: 3, shots: tall,
      titles: [
        word('Every season.', at(2, 2), at(4) - BEAT / 4, { x: 0.08, y: 0.78, lines: [{ text: 'Every season.', size: 0.056, weight: 'Light' }] }),
        word('Every hour.', at(5, 1.5), at(6) - BEAT / 4, { x: 0.08, y: 0.17, lines: [{ text: 'Every hour.', size: 0.056, weight: 'Light' }] }),
        last(at(8, 3.5), 1.5 * BEAT, at(10), { crest: { x: 0.5, y: 0.055, size: 0.09 } }),
        last(at(8, 3.5), 1.5 * BEAT, at(10), { x: 0.5, y: 0.211, align: 'center', lines: [{ text: 'Montclair State', size: 0.064, weight: 'Light' }, { text: 'University', size: 0.064, weight: 'Light' }] }),
        last(at(8, 4.5), 0.85 * BEAT, at(10), { x: 0.5, y: 0.3225, align: 'center', lines: [{ text: WHAT, size: 0.0255, weight: 'Regular' }, { text: WHERE, size: 0.0255, weight: 'Regular', gap: 0.0085 }] }),
      ],
    },
  },
};
