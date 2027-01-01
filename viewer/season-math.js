// Pure. The trees through the year: for a day and a kind of tree, the share of its leaves that is down and the colour of the rest (trees.js setSeason), and the same for the woods
// of the land beyond, which are painted and not planted (look.js setWoods). viewer/scenery.js has both follow the day that the Explorer shows, unless a visitor wants summer trees.
//
// The days are those of northern New Jersey. Dated photographs of the campus set the frame: on 17 April (2023, an early spring) the maples stand in young leaf and
// the oaks are bare; on 8 October (2024) most crowns are dark green and about one in five has begun to turn; on 27 October (2020) the woods are gold and
// orange, with green among it and most leaves still on; on 10 December (2020) all is bare. The days of each kind, and all tones: UNVERIFIED.

import { GREEN, gapsOf } from './treecards-math.js';
import { CROWN_GREEN } from './farview-math.js';

/** Day of the year, 1 to 366, of a date in the campus's own time (the caller gives its month from 1 and its day). */
export const dayOf = (month, day) => [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month - 1] + day;
/**
 * By kind: `leaf`, the days on which its first leaves open and the last; `turn`, on which its colour begins and is at its height; `fall`, on which the first leaves come down and the
 * last. `tones`: two colours at the height (linear albedo), each tree somewhere between them. A kind that is not here keeps its needles.
 */
export const YEAR = {
  RedMaple: { leaf: [101, 126], turn: [274, 294], fall: [291, 316], tones: [[0.230, 0.040, 0.018], [0.260, 0.085, 0.020]] },
  SugarMaple: { leaf: [104, 128], turn: [276, 297], fall: [296, 319], tones: [[0.300, 0.110, 0.018], [0.320, 0.170, 0.022]] },
  TulipPoplar: { leaf: [104, 128], turn: [272, 295], fall: [288, 315], tones: [[0.300, 0.210, 0.024], [0.270, 0.190, 0.030]] },
  HoneyLocust: { leaf: [120, 142], turn: [272, 291], fall: [287, 309], tones: [[0.330, 0.240, 0.028], [0.300, 0.220, 0.034]] },
  Sweetgum: { leaf: [110, 134], turn: [280, 303], fall: [301, 325], tones: [[0.190, 0.050, 0.030], [0.280, 0.140, 0.024]] },
  LondonPlane: { leaf: [118, 140], turn: [282, 305], fall: [302, 327], tones: [[0.200, 0.140, 0.034], [0.170, 0.110, 0.038]] },
  AmericanBeech: { leaf: [114, 136], turn: [282, 306], fall: [306, 329], tones: [[0.220, 0.120, 0.030], [0.190, 0.090, 0.028]] },
  PinOak: { leaf: [114, 138], turn: [284, 308], fall: [308, 329], tones: [[0.180, 0.070, 0.024], [0.160, 0.085, 0.030]] },
  Cherry: { leaf: [100, 120], turn: [270, 291], fall: [287, 312], tones: [[0.260, 0.100, 0.024], [0.240, 0.075, 0.022]] },
};
const OWN = 9; // the days between the first tree of a kind and the last
const YOUNG = [1.5, 1.32, 0.95], GROWS = 20; // a leaf that has just opened, against its summer green, and the days until it is as dark

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/**
 * One tree on `day` of the year: `a` and `b`, two numbers of its own from 0 to 1 (its day in its kind's, its tone), `green` its leaves in summer.
 * { down: the share of its leaves that is not on, colour }.
 */
export function seasonOf(day, name, a, b, green) {
  const S = YEAR[name]; if (!S) return { down: 0, colour: green };
  const d = day - OWN * (a - 0.5), spring = d < 200, down = spring ? 1 - smooth(S.leaf[0], S.leaf[1], d) : smooth(S.fall[0], S.fall[1], d);
  const young = spring ? 1 - smooth(S.leaf[1] - GROWS / 2, S.leaf[1] + GROWS, d) : 0, turned = spring ? 0 : smooth(S.turn[0], S.turn[1], d), [p, q] = S.tones;
  return { down, colour: green.map((v, i) => { const g = v * (1 + (YOUNG[i] - 1) * young); return g + (p[i] + (q[i] - p[i]) * b - g) * turned; }) };
}
/** Of the trees of a kind on `day`: [the least, the most] of their leaves that is down. */
export function reachOf(day, name) { const [p, q] = [0, 1].map(a => seasonOf(day, name, a, 0.5, NONE).down); return p < q ? [p, q] : [q, p]; }
const NONE = [0, 0, 0];

// ---- the woods ----
/**
 * The crowns of a wood that is painted on the land: so many sorts, each as common as the next, a kind of tree with two numbers of its own as in seasonOf. The last keeps its needles. What grows in
 * the woods round the campus and how much of it, evergreens above all: UNVERIFIED, by eye beside the photographs of 27 October and 10 December 2020.
 */
export const SORTS = [['PinOak', 0.25, 0.3], ['RedMaple', 0.6, 0.3], ['TulipPoplar', 0.4, 0.4], ['PinOak', 0.85, 0.8], ['SugarMaple', 0.5, 0.4], ['AmericanBeech', 0.6, 0.5], ['RedMaple', 0.15, 0.9], ['Sweetgum', 0.7, 0.8], ['TulipPoplar', 0.9, 0.9], ['WhitePine', 0.5, 0.5]];
const TREES = SORTS.filter(([n]) => YEAR[n]).length, mean = list => list[0].map((_, i) => list.reduce((a, v) => a + v[i], 0) / list.length);
const LEAF = mean(SORTS.filter(([n]) => YEAR[n]).map(([n]) => GREEN[n])), PAINT = mean([CROWN_GREEN[0], CROWN_GREEN[1]]).map((v, i) => v / LEAF[i]); // a painted crown is so much of the light of a leaf (farview-math.js CROWN_GREEN)
const NEEDLE = GREEN.WhitePine.map((v, i) => v / LEAF[i]);
/**
 * The woods on `day` (null: summer) as the shaders take them (weather-glsl.js WOOD): for each of SORTS and then for all of them together eight numbers: what is added to the crown's own green, the share of it
 * that shows bare wood (gapsOf), what its green is taken times, and whether it loses its leaves at all (of all together: how many do). A wood that is far off has the mean of its crowns. Among bare crowns the evergreens are as
 * dark as pines are; in summer they are not told from the rest.
 */
export function woodsOn(day) {
  const at = SORTS.map(([name, a, b]) => {
    if (day === null || !YEAR[name]) return { add: NONE, down: 0, times: [1, 1, 1], sheds: +!!YEAR[name] };
    const { down, colour } = seasonOf(day, name, a, b, NONE), one = seasonOf(day, name, a, b, [1, 1, 1]).colour; // colour = green x times + add
    return { add: colour.map((v, i) => v * PAINT[i]), down: gapsOf(down), times: one.map((v, i) => v - colour[i]), sheds: 1 };
  });
  const bare = at.reduce((n, s) => n + s.down, 0) / TREES; for (const s of at) if (!s.sheds) s.times = NEEDLE.map(v => 1 + (v - 1) * bare);
  const on = at.reduce((n, s) => n + 1 - s.down, 0), all = k => [0, 1, 2].map(i => at.reduce((n, s) => n + s[k][i] * (1 - s.down), 0) / on);
  at.push({ add: all('add'), down: 1 - on / at.length, times: all('times'), sheds: TREES / at.length });
  return Float32Array.from(at.flatMap(s => [...s.add, s.down, ...s.times, s.sheds]));
}
/** How bare the woods are on the whole, of what woodsOn gives. */
export const woodsBare = woods => woods[SORTS.length * 8 + 3];

// ---- the lawns ----
/**
 * What a lawn's summer colour (linear albedo) is taken times at the height of winter: olive, a little darker, as the drone photographs of December show the campus lawns (docs/viewer/light.md). It goes over on the days `fade`,
 * and the grass greens up on the days `green`, when the soil is warm enough for it to grow. The factor and the days: UNVERIFIED, by eye.
 */
export const WINTER_LAWN = { times: [1.08, 0.81, 1.2], fade: [322, 356], green: [72, 108] };
/** The factor on the colour of every lawn on `day` (null: summer). */
export function lawnOn(day) {
  const { times, fade, green } = WINTER_LAWN, dull = day === null ? 0 : day < 200 ? 1 - smooth(green[0], green[1], day) : smooth(fade[0], fade[1], day);
  return Float32Array.from(times, v => 1 + (v - 1) * dull);
}

/** What trees.js setSeason takes, for a day: `of`, one tree as seasonOf gives it; `reach`, reachOf by kind; `most`, the most that any tree has lost; `woods`, woodsOn; `lawn`, lawnOn. */
export const seasonAt = day => {
  const by = Object.fromEntries(Object.keys(YEAR).map(name => [name, reachOf(day, name)]));
  return { day, of: (name, a, b, green) => seasonOf(day, name, a, b, green), reach: name => by[name] ?? [0, 0], most: Math.max(...Object.values(by).map(r => r[1])), woods: woodsOn(day), lawn: lawnOn(day) };
};
/** Whether the trees follow the date: what the address asks (?season=), else what a share link holds (permalink.js `summer`), else yes. */
export const followsDate = (asked, summer) => (asked === '0' || asked === '1' ? asked === '1' : !summer);
