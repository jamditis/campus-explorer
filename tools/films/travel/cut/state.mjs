// Pure: what a picture of the travel film is made of, from its number and shots.json. Picture p of 18 a second is made for film frame 4 p / 3.
import { splineOf, travel } from '../../../../viewer/shot-math.js';
const V = ([e, n, u]) => [e, u, 0 - n], lerp = (a, b, t) => a + (b - a) * t, clamp = t => Math.min(1, Math.max(0, t));
// a hand on a zoom ring: a quarter of the way to get going, a quarter to stop, steady between
const soft = (t, r = .25) => { t = clamp(t); const v = 1 / (1 - r); return t < r ? v * t * t / (2 * r) : t > 1 - r ? 1 - v * (1 - t) ** 2 / (2 * r) : v * (t - r / 2); };
export const pictureOf = f => Math.floor(f * 3 / 4);
export function pictures(s) { const l = new Set(); for (let f = s.first; f <= s.last; f++) l.add(pictureOf(f)); return [...l]; }
export function cameraOf(s, q) { // q: film frames into the shot
  const f = s.first + q, [fa, fb] = s.fov, L = s.look_at; let k = 0, fov = fa;
  if (s.zoom) { // the lens changes by equal shares in equal times; the tripod head turns with it so that one point of the picture stands still
    fov = Math.exp(lerp(Math.log(fa), Math.log(fb), soft((f - s.zoom[0]) / (s.zoom[1] - s.zoom[0]))));
    const T = d => Math.tan(d * Math.PI / 360); k = (T(fov) - T(fa)) / (T(fb) - T(fa));
  } else if (L.length > 1) k = travel(clamp(q / (s.frames - 1)), ...(s.ease ?? [.7, .7]));
  return { pos: s.pos[0], look: L.length > 1 ? (s.zoom ? L[0].map((v, i) => lerp(v, L[1][i], k)) : splineOf(L).at(k)) : L[0], fov };
}
export function stageOf(s) {
  const w = s.weather, [x, y] = s.pos[0], l = s.look_at[0];
  return { name: s.name, hold: V(s.hold ?? l), weather: { set: w.set ?? 'clear', amount: w.amount ?? 1, after: w.after ?? null }, shadow: { focus: V(s.shadow.at), half: s.shadow.half }, shadowPx: s.shadowPx ?? 2048,
    shadowLive: !!s.train, spots: s.high ? [] : [[x, -y], [s.shadow.at[0], -s.shadow.at[1]]], grass: s.grass ? [V(s.pos[0])] : null, lapse: s.time_end && !s.train ? [Date.parse(s.time), Date.parse(s.time_end)] : null };
}
export function stateOf(s, p) {
  const q = Math.max(0, p * 4 / 3 - s.first), sec = q / 24, last = pictureOf(s.last) * 4 / 3 - s.first, k = last > 0 ? clamp(q / last) : 0, c = cameraOf(s, q), w = s.weather, a = Date.parse(s.time), b = Date.parse(s.time_end ?? s.time);
  return { pos: V(c.pos), look: V(c.look), fov: c.fov, near: s.near ?? 0.3, time: Math.round(lerp(a, b, k)), clock: (w.from ?? 5) + (w.rate ?? 1) * sec, sway: 40 + (w.wind ?? 1) * sec, train: s.train ? lerp(s.train.second, s.train.second_end, k) : null, flash: null };
}
/** A pan or a zoom from one tripod needs only a few larger pictures ("plates"), cut out again for every picture of the film: `plates` { fov: [...], aspect, height }. */
export function platesOf(s) {
  const { fov, aspect = 4 / 3, height } = s.plates, T = d => Math.tan(d * Math.PI / 360), [fa, fb] = s.fov, [a, b] = s.look_at;
  return fov.map((v, i) => { const k = fa === fb ? .5 : (T(Math.min(Math.max(v, Math.min(fa, fb)), Math.max(fa, fb))) - T(fa)) / (T(fb) - T(fa)); return { i, pos: s.pos[0], look: a.map((x, j) => lerp(x, b[j], k)), fov: v, w: 2 * Math.round(height * aspect / 2), h: height }; });
}
export function plateState(s, c) { return { ...stateOf(s, pictureOf(s.first)), pos: V(c.pos), look: V(c.look), fov: c.fov }; }
