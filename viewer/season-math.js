// Pure. The trees through the year: for a day and a kind of tree, the share of its leaves that is down and the colour of the rest (trees.js setSeason), and the same for the woods
// of the land beyond, which are painted and not planted (look.js setWoods). viewer/scenery.js has both follow the day that the Explorer shows, unless a visitor wants summer trees.
//
// The days are those of northern New Jersey. Dated photographs of the campus set the frame: on 17 April (2023, an early spring) the maples stand in young leaf and
// the oaks are bare; on 8 October (2024) most crowns are dark green and about one in five has begun to turn; on 27 October (2020) the woods are gold and
// orange, with green among it and most leaves still on; on 10 December (2020) all is bare. The days of each kind, and all tones: UNVERIFIED.

import { GREEN, gapsOf } from './treecards-math.js';
import { CROWN_GREEN } from './farview-math.js';
import { SURFACES } from './surfaces.js';

/** Day of the year, 1 to 366, of a date in the campus's own time (the caller gives its month from 1 and its day). */
export const dayOf = (month, day) => [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month - 1] + day;
/**
 * By kind: `leaf`, the days on which its first leaves open and the last; `turn`, on which its colour begins and is at its height; `fall`, on which the first leaves come down and the
 * last. `tones`: colours at the height (linear albedo), each tree somewhere on the way from the first to the last. A kind that is not here keeps its needles.
 */
export const YEAR = {
  RedMaple: { leaf: [101, 126], turn: [274, 294], fall: [291, 316], tones: [[0.240, 0.026, 0.020], [0.330, 0.054, 0.018], [0.380, 0.112, 0.020]] },
  SugarMaple: { leaf: [104, 128], turn: [276, 297], fall: [296, 319], tones: [[0.400, 0.120, 0.018], [0.420, 0.190, 0.020], [0.410, 0.255, 0.026]] },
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

/** The gold that a leaf goes through between its green and its tone at the height (linear albedo), for a tone as light as a maple's; a darker one has a darker gold. */
const GOLD = [0.300, 0.200, 0.022];
/** A crown turns tuft by tuft (crown-math.js `late`, 0..1), each from green to gold to its tone. In times of the kind's own `turn` days: how far apart the first tuft and the last are, how long one is gold, and how long a change takes. */
const TUFTS = { apart: 1.2, gold: 0.25, over: 0.1 };
export const goldOf = tone => GOLD.map(v => v * Math.min(1, Math.max(0.6, tone[0] / 0.23)));
/** How much of the tufts is [gold, at its tone] on the mean, `on` of the way. */
function sharesOf(on) { const n = 32, out = [0, 0]; for (let i = 0; i < n; i++) { const x = on - TUFTS.apart * (i + 0.5) / n, tone = smooth(TUFTS.gold, TUFTS.gold + TUFTS.over, x); out[1] += tone / n; out[0] += (smooth(0, TUFTS.over, x) - tone) / n; } return out; }
/** The same in a shader: the colour of a tuft in a crown whose summer colour is `green`; `turn`: the tone at the height, and how far on the crown is. */
export const TURN_GLSL = `vec3 treeTurn(vec3 green, vec4 turn, float late) {
  float x = turn.w - ${TUFTS.apart.toFixed(3)} * late; if (x <= 0.0) return green;
  vec3 gold = vec3(${GOLD.map(v => v.toFixed(3)).join(', ')}) * clamp(turn.r / 0.23, 0.6, 1.0);
  return mix(mix(green, gold, smoothstep(0.0, ${TUFTS.over.toFixed(3)}, x)), turn.rgb, smoothstep(${TUFTS.gold.toFixed(3)}, ${(TUFTS.gold + TUFTS.over).toFixed(3)}, x));
}`;

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/**
 * One tree on `day` of the year: `a` and `b`, two numbers of its own from 0 to 1 (its day in its kind's, its tone), `green` its leaves in summer.
 * { down: the share of its leaves that is not on, colour: that of the crown on the mean, green: that of a tuft that has not turned, turn: [its tone at the height, how far on it is] as treeTurn takes it }.
 */
export function seasonOf(day, name, a, b, green) {
  const S = YEAR[name]; if (!S) return { down: 0, colour: green, green, turn: STILL };
  const d = day - OWN * (a - 0.5), spring = d < 200, down = spring ? 1 - smooth(S.leaf[0], S.leaf[1], d) : smooth(S.fall[0], S.fall[1], d);
  const young = spring ? 1 - smooth(S.leaf[1] - GROWS / 2, S.leaf[1] + GROWS, d) : 0, on = spring ? 0 : Math.min(2, Math.max(0, (d - S.turn[0]) / (S.turn[1] - S.turn[0]))), at = b * (S.tones.length - 1), n = Math.min(S.tones.length - 2, Math.floor(at)), p = S.tones[n], q = S.tones[n + 1];
  const own = green.map((v, i) => v * (1 + (YOUNG[i] - 1) * young)), tone = p.map((v, i) => v + (q[i] - v) * (at - n)), gold = goldOf(tone), [g, t] = sharesOf(on);
  return { down, colour: own.map((v, i) => v * (1 - g - t) + gold[i] * g + tone[i] * t), green: own, turn: [...tone, on] };
}
/** Of the trees of a kind on `day`: [the least, the most] of their leaves that is down. */
export function reachOf(day, name) { const [p, q] = [0, 1].map(a => seasonOf(day, name, a, 0.5, NONE).down); return p < q ? [p, q] : [q, p]; }
const NONE = [0, 0, 0], STILL = [0, 0, 0, 0];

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
/** The days on which the lawns take their winter colour (`winter` of the grass, viewer/surfaces.js), and those on which the soil is warm enough and they green up. UNVERIFIED. */
export const LAWN_DAYS = { fade: [322, 356], green: [72, 108] };
/** The factor on the colour of every lawn on `day` (null: summer). */
export function lawnOn(day) {
  const { fade, green } = LAWN_DAYS, dull = day === null ? 0 : day < 200 ? 1 - smooth(green[0], green[1], day) : smooth(fade[0], fade[1], day);
  return Float32Array.from(SURFACES.grass.winter, v => 1 + (v - 1) * dull);
}

/** What trees.js setSeason takes, for a day: `of`, one tree as seasonOf gives it; `reach`, reachOf by kind; `most`, the most that any tree has lost; `woods`, woodsOn; `lawn`, lawnOn. */
export const seasonAt = day => {
  const by = Object.fromEntries(Object.keys(YEAR).map(name => [name, reachOf(day, name)]));
  return { day, of: (name, a, b, green) => seasonOf(day, name, a, b, green), reach: name => by[name] ?? [0, 0], most: Math.max(...Object.values(by).map(r => r[1])), woods: woodsOn(day), lawn: lawnOn(day) };
};
/** Whether the trees follow the date: what the address asks (?season=), else what a share link holds (permalink.js `summer`), else yes. */
export const followsDate = (asked, summer) => (asked === '0' || asked === '1' ? asked === '1' : !summer);
