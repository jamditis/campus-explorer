// Pure. The trees through the year: for a day and a kind of tree, the share of its leaves that is down and the colour of the rest. trees.js wears it
// (setSeason) only while `app.season` is on (viewer/scenery.js), which it is not by default: the campus stands in its summer green all year but for snow.
//
// The days are those of northern New Jersey. Dated photographs of the campus set the frame: on 17 April (2023, an early spring) the maples stand in young leaf and
// the oaks are bare; on 8 October (2024) most crowns are dark green and about one in five has begun to turn; on 27 October (2020) the woods are gold and
// orange, with green among it and most leaves still on; on 10 December (2020) all is bare. The days of each kind, and all tones: UNVERIFIED.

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
/** What trees.js setSeason takes, for a day. */
export const seasonAt = day => (name, a, b, green) => seasonOf(day, name, a, b, green);
