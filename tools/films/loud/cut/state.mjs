// Pure: what a raw picture of the "loud" film is made of, from its shot in shots.json and its number. World metres x east, y north, z up.
import { lerp, clamp01, splineOf, travel } from '../../../../viewer/shot-math.js';
const V = ([e, n, u]) => [e, u, 0 - n], RAD = Math.PI / 180, at = (v, k) => (Array.isArray(v) ? lerp(v[0], v[1], k) : v);
/** The light of a strike `sec` after it (0 to 1): one hard flash, a dark moment, a second one that dies away. */
const flashLight = sec => { const p = (a, power, fade) => (sec < a ? 0 : power * Math.exp(-(sec - a) / fade)); return sec < 0 || sec > 1.2 ? 0 : Math.min(1, Math.max(p(0, 1, .06), p(.16, .85, .16))); };
export function cameraOf(s, i) {
  const t = s.raw > 1 ? i / (s.raw - 1) : 0, k = clamp01(travel(t, ...(s.ends ?? [1, 1])));
  return { pos: splineOf(s.pos).at(k), look: splineOf(s.look).at(k), fov: at(s.fov, s.lensEven ? t : k), up: s.up == null ? null : at(s.up, k) * RAD, roll: (at(s.roll, k) ?? 0) * RAD, t };
}
export function stateOf(s, i, fps = 24) {
  const c = cameraOf(s, i), sec = i / fps, w = s.wx ?? {}, a = Date.parse(s.time), b = Date.parse(s.time2 ?? s.time), f = s.flash, since = f ? sec - f.at : -1;
  return { pos: V(c.pos), look: V(c.look), fov: c.fov, near: s.near ?? .3, up: c.up, roll: c.roll, beat: s.beat ?? 1, time: Math.round(lerp(a, b, c.t)), clock: (w.from ?? 20) + (w.rate ?? 1) * sec, sway: 40 + sec,
    train: s.train ? s.train.second + (s.train.rate ?? 1) * sec : null, flash: f && since >= 0 && since < 1.2 ? { light: flashLight(since) * (f.power ?? 1), strike: since < .5 ? { bearing: f.bearing, top: f.top, shape: f.shape } : null } : null };
}
export function stageOf(s) {
  const n = s.pos.length - 1, m = cameraOf(s, (s.raw - 1) >> 1), xz = ([x, y]) => [x, -y], g = s.shadow;
  return { name: s.name, weather: { set: s.weather ?? 'clear', amount: s.wx?.amount ?? 1, after: s.after ?? null }, shadow: { focus: V(g.at), half: g.half, slack: g.slack ?? 0 }, shadowPx: g.px ?? 2048, shadowLive: !!s.train && s.train.rate !== 0,
    spots: s.high ? [] : [xz(s.pos[0]), xz(s.pos[n]), xz(g.at)], hold: V(s.hold ?? (s.high ? g.at : m.look)), grass: s.grass ? s.pos.map(V) : null, lapse: s.time2 ? [Date.parse(s.time), Date.parse(s.time2)] : null };
}
