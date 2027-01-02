// Pure. The traffic lights of a place (viewer/signals.js): which lenses are lit, where they are and where they look, read from the shapes themselves.
import { parts } from './lamp-math.js';

/** The lit glass of the kit's signals by its colour in the file, linear (tools/kit/kinds/poles.py RED, GREEN, HAND and the amber of `beacon`). */
const PAINT = { red: [0.808, 0.051, 0.024], green: [0.035, 0.769, 0.373], amber: [1, 0.678, 0.114], hand: [0.855, 0.196, 0.024] };
/** What `rgb` is lit as: 'red', 'green', 'amber', 'hand', or null for paint and for glass that is off. */
export const litAs = rgb => Object.keys(PAINT).find(k => PAINT[k].every((v, i) => Math.abs(v - rgb[i]) < 0.03)) ?? null;
/** The kinds of the kit that have such glass. */
export const SIGNAL = /^(signal_mast|beacon_head)/;

/**
 * The lenses among some triangles of one colour.
 * @param {ArrayLike<number>} xyz @param {number[]} index
 * @param {boolean} whole all of it is one thing (a hand has a palm and five fingers)
 * @returns {{ at: number[], way: number[], r: number, twin?: true }[]} the middle of each one's front, the unit vector it looks along, half its height; `twin`: one side of a box, of which one is hidden
 */
export function lensesOf(xyz, index, whole = false) {
  const { of } = parts(xyz, index), found = new Map();
  for (let t = 0; t + 2 < index.length; t += 3) {
    const q = [0, 1, 2].map(k => [0, 1, 2].map(c => xyz[3 * index[t + k] + c])), u = q[1].map((v, c) => v - q[0][c]), w = q[2].map((v, c) => v - q[0][c]);
    const key = whole ? 0 : of[index[t]]; if (!found.has(key)) found.set(key, { points: [], faces: [] });
    const one = found.get(key); one.points.push(...q); one.faces.push([u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]);
  }
  return [...found.values()].flatMap(({ points, faces }) => {
    // a disc looks where all its faces do together; a thin box (a hand in the town's own models) has two broad sides, and the one at the back stands in its housing
    const sum = [0, 1, 2].map(c => faces.reduce((n, f) => n + f[c], 0)), broad = faces.reduce((a, b) => (Math.hypot(...b) > Math.hypot(...a) ? b : a)), disc = Math.hypot(sum[0], sum[2]) > Math.abs(sum[1]) && Math.hypot(...sum) > Math.hypot(...broad) * 0.5;
    return (disc ? [sum] : [broad, broad.map(v => -v)]).map(n => {
      const long = Math.hypot(...n), way = n.map(v => v / long), lo = [0, 1, 2].map(c => Math.min(...points.map(p => p[c]))), hi = [0, 1, 2].map(c => Math.max(...points.map(p => p[c]))), mid = lo.map((v, c) => (v + hi[c]) / 2);
      const ahead = Math.max(...points.map(p => p.reduce((s, v, c) => s + (v - mid[c]) * way[c], 0)));
      return { at: mid.map((v, c) => v + way[c] * ahead), way, r: (hi[1] - lo[1]) / 2, ...(!disc && { twin: true }) };
    });
  });
}

/** A lens of the kit where its prop stands: `m`, the prop's matrix (props-math.js matrixOf). */
export function placed({ at, way, r, ...rest }, m) {
  const s = Math.hypot(m[0], m[1], m[2]), turn = (v, w) => [0, 1, 2].map(k => m[k] * v[0] + m[4 + k] * v[1] + m[8 + k] * v[2] + m[12 + k] * w);
  return { at: turn(at, 1), way: turn(way, 0).map(v => v / s), r: r * s, ...rest };
}

const CROSSING = 60, ALONG = 0.8; // metres: the lights of one crossing; how alike two ways are (cosine) that have green together
/**
 * The heads that stand in the town's own models have a green lens and a red one each, all alike. At a crossing the street that most of them look along has green, the others red.
 * @param {{ at: number[], way: number[], r: number }[]} greens @param {{ at: number[], way: number[], r: number }[]} reds
 * @returns {{ at: number[], way: number[], r: number, lit: string }[]} the lit lenses, and as 'off' the green ones that are out
 */
export function turns(greens, reds) {
  const far = (a, b) => Math.hypot(a.at[0] - b.at[0], a.at[2] - b.at[2]), same = (a, b) => Math.abs(a.way[0] * b.way[0] + a.way[2] * b.way[2]) > ALONG, out = [];
  let left = [...greens];
  while (left.length) {
    const here = left.filter(g => far(g, left[0]) < CROSSING), count = g => here.filter(o => same(o, g)).length, main = here.reduce((a, b) => (count(b) > count(a) ? b : a));
    left = left.filter(g => !here.includes(g));
    for (const g of here) {
      const red = !same(g, main) && reds.find(r => far(r, g) < 0.1 && r.at[1] > g.at[1] && r.at[1] - g.at[1] < 1);
      out.push(...(red ? [{ ...red, lit: 'red' }, { ...g, lit: 'off' }] : [{ ...g, lit: 'green' }]));
    }
  }
  return out;
}

// What is drawn, in multiples of a lens's radius from its middle: [right, up], and the triangles between them
const ring = (n, r) => Array.from({ length: n }, (_, i) => [r * Math.cos(2 * Math.PI * i / n), r * Math.sin(2 * Math.PI * i / n)]);
const fan = (from, n) => Array.from({ length: n - 2 }, (_, i) => [from, from + i + 1, from + i + 2]).flat();
const DISC = { at: ring(14, 1), index: fan(0, 14) };
const HAND = [[[-0.55, -0.1], [-0.3, -0.95], [0.3, -0.95], [0.5, -0.4], [0.5, 0.15], [-0.55, 0.15]], ...[0.8, 1, 0.95, 0.7].map((top, i) => [[-0.53 + 0.26 * i, 0.2], [-0.31 + 0.26 * i, 0.2], [-0.31 + 0.26 * i, top], [-0.53 + 0.26 * i, top]]), [[0.55, -0.4], [0.9, 0.2], [0.76, 0.32], [0.55, 0]]]
  .reduce((o, shape) => ({ at: [...o.at, ...shape], index: [...o.index, ...fan(o.at.length, shape.length)] }), { at: [], index: [] });
const HALO = [[1, 0.5], [1.8, 0.2], [3.2, 0.06], [5.5, 0]], SIDES = 10; // how far out, how much of the light

/** Light of each, linear. More than this and the tone mapping turns it white. UNVERIFIED, set by eye. */
export const SHINE = { red: [0.95, 0.012, 0.008], green: [0.004, 0.6, 0.27], amber: [0.95, 0.4, 0.01], hand: [0.95, 0.2, 0.008], off: [0.004, 0.012, 0.009] };

/** The lit lenses that look toward `eye`, each with its colour and how far it does, 0 to 1. No sides of a box: one of them looks into its housing, and only the picture knows which. */
export const facing = (lenses, { x, y, z }) => lenses.flatMap(({ at, way, lit, twin }) => {
  const to = [x - at[0], y - at[1], z - at[2]], k = Math.min(1, (to.reduce((s, v, c) => s + v * way[c], 0) / (Math.hypot(...to) || 1) - 0.2) * 2.5);
  return lit !== 'off' && !twin && k > 0 ? [{ at, rgb: SHINE[lit], k }] : [];
});

/** All lenses as one body. `position`: the middle of the lens; `spread`: from there to the point; `way`: where it looks, and its radius; `color` with its share of the light. */
export function lensBody(lenses) {
  const out = { position: [], spread: [], way: [], color: [], index: [] };
  for (const { at, way, r, lit } of lenses) {
    const flat = Math.hypot(way[0], way[2]) || 1, right = [way[2] / flat, 0, -way[0] / flat], up = [way[1] * right[2] - way[2] * right[1], way[2] * right[0] - way[0] * right[2], way[0] * right[1] - way[1] * right[0]];
    const put = ([a, b], share) => { out.position.push(...at); out.spread.push(...right.map((v, c) => (v * a + up[c] * b) * r)); out.way.push(...way, r); out.color.push(...SHINE[lit], share); };
    if (lit !== 'off') {
      const from = out.position.length / 3; put([0, 0], 0.5); for (const [far, share] of HALO) ring(SIDES, far).forEach(p => put(p, share));
      for (let i = 0; i < SIDES; i++) {
        const j = (i + 1) % SIDES; out.index.push(from, from + 1 + i, from + 1 + j);
        for (let k = 0; k + 1 < HALO.length; k++) { const a = from + 1 + k * SIDES, b = a + SIDES; out.index.push(a + i, b + i, b + j, a + i, b + j, a + j); }
      }
    }
    const shape = lit === 'hand' ? HAND : DISC, from = out.position.length / 3; shape.at.forEach(p => put(p, 1)); out.index.push(...shape.index.map(i => from + i)); // over its own halo
  }
  return out;
}
