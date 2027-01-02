// Weather for looks, not data (UNVERIFIED numbers, set by eye): the states, how one eases into the next, the light,
// the ground's memory of rain and snow, the falling and the storm. Pure: no three, no clock, no random of its own.

import { domeShape } from './sky-math.js';
import { SURFACES } from './surfaces.js';

export const NAMES = ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog'];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const fract = v => v - Math.floor(v);

// One flat record of numbers per state, so that any two blend field by field.
//   sky     cover 0 to 1; zr zg zb and hr hg hb: the sheet's zenith and horizon (linear, at full daylight), tex how rough its underside is;
//           cu0 cu1: thresholds of the fair-weather cumulus, cug its cores' grey, cua its opacity; disc: pale sun in fog;
//           low: the sheet is fog, which covers no sky over an eye above it
//   light   sun, top: shares of 3.5 for the sun and for the sky overhead (one of the two at a time); shadow: how dark a
//           shadow is; shade: cloud shade on the ground; fill: added to the hemisphere light; env: to environmentIntensity
//   haze    near (1/m), far (share), len (m): FogExp2 density and HAZE.shape; fog (1/m) at 95 m, thinning by e every FOG_H
//   ground  wet, white: what this weather makes of the ground when it lasts
//           lift: how much more of it falls on what looks up than the sky picture gives; dull: how dark the day is: lit rooms show, lamps come on sooner
//   fall    rain, snow: share of the drops and flakes that fall (1 = RAIN.n, SNOW.n); slant: tangent of the rain's lean; bolts: lightning
//   wind    sway: strength of the tree sway, gust: speed of its clock, drift: cloud speed over the ground (m/s); blow, puff: the wind
//           near the ground and its gusts (m/s), in which the flags fly: a report's own numbers take their place (weather-now.js)
//   sound   rainS, windS, birdS, bugS, roadS: gains on sound-math.js layerGains
const CLEAR = {
  cover: 0, zr: 0, zg: 0, zb: 0, hr: 0, hg: 0, hb: 0, tex: 0, cu0: 0.6, cu1: 0.86, cug: 0.15, cua: 0.8, disc: 0, low: 0,
  sun: 1, top: 0, shadow: 1, shade: 0, fill: 0, env: 0, lift: 0, dull: 0,
  near: 0.00012, far: 0.95, len: 60000, fog: 0,
  wet: 0, white: 0, rain: 0, snow: 0, slant: 0, bolts: 0,
  sway: 1, gust: 1, drift: 0, blow: 3.5, puff: 5.5,
  rainS: 0, windS: 1, birdS: 1, bugS: 1, roadS: 1,
};
const sheet = (z, h, tex) => ({ cover: 1, zr: z[0], zg: z[1], zb: z[2], hr: h[0], hg: h[1], hb: h[2], tex });
export const STATES = {
  clear: CLEAR,
  cloudy: { ...CLEAR, cu0: 0.42, cu1: 0.68, cug: 0.32, cua: 0.92, shadow: 0.9, shade: 0.72, fill: 0.10, env: 0.02, near: 0.00018, far: 0.8, len: 28000, sway: 1.3, blow: 5, puff: 8, gust: 1.1, drift: 9, windS: 1.2 },
  overcast: { ...CLEAR, ...sheet([0.62, 0.655, 0.70], [0.44, 0.47, 0.51], 0.32), sun: 0, top: 0.30, fill: 0.60, env: 0.16, dull: 0.06, near: 0.00034, far: 0.5, len: 13000, sway: 1.1, blow: 4, puff: 6.5, drift: 6, birdS: 0.7, bugS: 0.5 },
  rain: { ...CLEAR, ...sheet([0.40, 0.435, 0.48], [0.30, 0.33, 0.365], 0.38), sun: 0, top: 0.18, fill: 0.45, env: 0.16, lift: 0.5, dull: 0.16, near: 0.0006, far: 0.3, len: 3500, wet: 1, rain: 1, slant: 0.10, sway: 1.6, blow: 6, puff: 10, gust: 1.3, drift: 8, rainS: 1, windS: 1.5, birdS: 0.1, bugS: 0 },
  storm: { ...CLEAR, ...sheet([0.058, 0.067, 0.078], [0.205, 0.238, 0.246], 0.80), sun: 0, top: 0.05, fill: 0.10, env: 0.02, lift: 3.4, dull: 0.4, near: 0.00045, far: 0.45, len: 18000, wet: 1, rain: 1.6, slant: 0.36, bolts: 1, sway: 2.2, blow: 13, puff: 20, gust: 1.7, drift: 14, rainS: 1.5, windS: 2.5, birdS: 0, bugS: 0 },
  snow: { ...CLEAR, ...sheet([0.57, 0.605, 0.66], [0.55, 0.585, 0.64], 0.12), sun: 0, top: 0.35, fill: 0.80, env: 0.16, dull: 0.08, near: 0.0009, far: 0.15, len: 2500, white: 1, snow: 1, slant: 0.4, sway: 0.8, blow: 3, puff: 5, drift: 4, windS: 0.6, birdS: 0, bugS: 0, roadS: 0.5 },
  fog: { ...CLEAR, ...sheet([0.66, 0.685, 0.72], [0.66, 0.685, 0.72], 0), low: 1, disc: 0.35, sun: 0.25, shadow: 0.4, fill: 0.75, env: 0.11, dull: 0.12, fog: 0.020, sway: 0.2, blow: 0.5, puff: 1, gust: 0.6, drift: 0, windS: 0.4, birdS: 0.5, bugS: 0.3, roadS: 0.7 },
};
export const FIELDS = Object.keys(CLEAR);
/**
 * The weather `name` at a strength, for what a report calls light or heavy: under 1 that share of the way from an
 * overcast sky to it, over 1 that much of the way on: heavy rain toward the storm without its lightning, heavy snow
 * into air one sees half as far through. What the ground makes of it does not change. Only rain and snow have strengths.
 */
export function stateAt(name, amount = 1) {
  const to = STATES[name]; if (amount === 1 || !(name === 'rain' || name === 'snow')) return to;
  const more = name === 'rain' ? STATES.storm : { ...to, near: to.near * 2, len: to.len / 2 }, [a, b, k] = amount < 1 ? [STATES.overcast, to, Math.max(0, amount)] : [to, more, Math.min(1, amount - 1)];
  return { ...Object.fromEntries(FIELDS.map(n => [n, lerp(a[n], b[n], k)])), wet: to.wet, white: to.white, slant: to.slant, bolts: 0 };
}

// ---- one weather into the next: `k` 0 to 1 is the share of the change's time that has passed ----
// Order of the eye: the wind first, then the cloud, the light with it, the distance, and the rain last. When the rain
// stops, it stops first and the cloud leaves last.
const PART = { wind: [0, 0.2], up: [0, 0.7], down: [0.1, 1], plain: [0.1, 0.6], out: [0.05, 0.45], in: [0.5, 0.9], haze: [0.2, 1], fall: [0.55, 1], stop: [0, 0.35], sound: [0, 0.6] };
const GROUP = {};
for (const [g, names] of Object.entries({ wind: 'sway gust drift windS blow puff', haze: 'near far len fog', sound: 'birdS bugS roadS', plain: 'shadow fill env lift dull disc bolts shade cu0 cu1 cug cua' })) for (const n of names.split(' ')) GROUP[n] = g;
/**
 * How strong the wind in the trees is. Outside the film they move only in a storm, from a sway of 1.7 on (rain has
 * 1.6), and full from the storm's own 2.2: a still view in calm weather then needs no new picture.
 */
export const treeWind = (sway, film) => (film ? sway : sway * smooth(1.7, STATES.storm.sway, sway));
const part = (k, [a, b]) => smooth(a, b, k);
/** The state between `a` and `b` at share `k`, into `out`. `a` may itself be a half-way state. */
export function between(a, b, k, out = {}) {
  if (k >= 1) return Object.assign(out, b);
  const swap = (a.top > 0 && b.sun > 0) || (a.sun > 0 && b.top > 0); // the sun gives way to the sky overhead, or back
  for (const n of FIELDS) {
    let s;
    if (n === 'cover') s = part(k, b.cover >= a.cover ? PART.up : PART.down);
    else if (n[0] === 'z' || n === 'tex' || n === 'low' || (n[0] === 'h' && n.length === 2)) { out[n] = a.cover === 0 ? b[n] : b.cover === 0 ? a[n] : lerp(a[n], b[n], part(k, PART.up)); continue; } // no sheet yet: the coming one's colour; leaving: its own
    else if (n === 'sun' || n === 'top') { if (swap) { out[n] = a[n] * (1 - part(k, PART.out)) + b[n] * part(k, PART.in); continue; } s = part(k, PART.plain); }
    else if (n === 'rain' || n === 'snow' || n === 'rainS') s = part(k, b[n] >= a[n] ? PART.fall : PART.stop);
    else if (n === 'slant') { out[n] = b.rain + b.snow > 0 ? (a.rain + a.snow > 0 ? lerp(a[n], b[n], k) : b[n]) : a[n]; continue; }
    else if (n === 'wet' || n === 'white') { out[n] = b[n]; continue; } // targets: stepGround takes its time
    else s = part(k, PART[GROUP[n]]);
    out[n] = lerp(a[n], b[n], s);
  }
  return out;
}

// ---- light ----
const rad = Math.PI / 180;
/** How bright an overcast sky is at this sun height, 1 at 41.5 degrees (the viewer's default afternoon). */
export const daylight = el => Math.max(0.18 * smooth(-9, 2, el), el > 0 ? Math.min(1.15, 0.04 + 0.96 * (Math.sin(el * rad) / Math.sin(41.5 * rad)) ** 0.6) : 0);
/** The sun of a clear sky (look.js, unchanged). */
export const sunClear = el => 3.5 * smooth(-1.5, 10, el);
/** The least height of the key light, as a share of its length (1.15 degrees): from lower its shadows would run for ever. */
export const LOW_SUN = 0.02;
// One key light lights the campus at every hour, so the set of lights never changes and nothing compiles at dusk. When the
// sun has gone (at SUNSET its light is 0) it turns to the light of the night: a cool one from high toward the light dome
// over New York (bearing 124 degrees), so that after dark walls, lawns and trees keep their shape. UNVERIFIED, by eye
const SUNSET = -1.5, NIGHT_KEY = 0.3, NIGHT_FROM = [Math.sin(124 * rad), 1.2, -Math.cos(124 * rad)];
/** Where the key light comes from (a unit vector, viewer space), with the sun toward `sun`, `el` degrees up; `top`: a grey sky lights from overhead. */
export function keyDirection([x, y, z], el, top) {
  const d = top ? [x * 0.25, 1, z * 0.25] : el > SUNSET ? [x, Math.max(y, LOW_SUN), z] : NIGHT_FROM, n = Math.hypot(...d);
  return d.map(v => v / n);
}
const LOW_SKY = 3.6;
/** Light numbers for state `s` with the sun `el` degrees up. `top`: the key light comes from the sky overhead; `dark`: how far it is the night's; `up`: what the sky's half of the hemisphere light is multiplied by, and the ground's half is not. */
export function light(s, el) {
  const day = smooth(-5, 8, el), night = 1 - smooth(-8, 0, el), d = daylight(el), dark = 1 - smooth(-8, SUNSET, el);
  const dusk = 1.2 * smooth(-9, -2.5, el) * (1 - smooth(-4, 1.5, el)) * (1 - 0.6 * s.cover); // the blue hour: the sky still lights the ground when the sun has gone
  // a low sun leaves the sky bright: what looks up gets most of its light from there, and a street under it is no black hole. 1 by a high sun and at night. UNVERIFIED, by eye and by what a surface under such a sky can show
  const up = 1 + LOW_SKY * smooth(-3.5, 5, el) * (1 - smooth(8, 38, el)) * (1 - s.cover) + s.lift * smooth(-4, 6, el);
  return {
    key: sunClear(el) * s.sun + 3.5 * s.top * d + NIGHT_KEY * dark * Math.min(1, s.sun + 4 * s.top), top: s.top > 0, dark,
    hemi: 0.32 + 0.38 * (1 - day) + 0.4 * night + dusk + s.fill * d, env: 0.34 + s.env, daylight: d, up,
  };
}

/** The height of the sun (degrees) by which lamps and lit windows go: dark clouds bring the evening on sooner. UNVERIFIED, by eye. */
export const duskAt = (s, el) => el - 14 * s.dull;

// ---- the sheet of cloud ----
export const WIND = 290; // the bearing the weather comes from, but for a report that names another
/** The way the air goes when it comes from the bearing `from`: a unit vector, viewer x and z. */
export const downwind = from => [Math.sin((from - 180) * rad), -Math.cos((from - 180) * rad)];
export const DOWNWIND = downwind(WIND);
/** The bearing at share `k` of the way from one to another, round the shorter side. */
export const veer = (from, to, k) => from + (((to - from) % 360 + 540) % 360 - 180) * k;
/**
 * The wind at `t` seconds, for a mean of `blow` and gusts of `puff` m/s: { speed, turn } with `turn` in degrees to a side. It swells toward the gusts and falls off
 * under the mean in slow beats that do not come round in time with each other. UNVERIFIED: how long they are.
 */
export function windAt(t, blow, puff) {
  const n = (Math.sin(0.41 * t) + 0.7 * Math.sin(0.73 * t + 1.9) + 0.5 * Math.sin(1.37 * t + 4.1)) / 2.2;
  return { speed: n > 0 ? blow + Math.max(0, puff - blow) * n : blow * (1 + 0.35 * n), turn: 7 * Math.sin(0.23 * t + 0.6) + 4 * Math.sin(0.61 * t) };
}
/** The sheet's share at a place `s` across the sky (0 upwind, 1 downwind): the front moves over as the cover grows. */
export const front = (cover, s) => clamp(1.8 * cover - 0.8 * s, 0, 1);
/** Cover to draw: rain's last cloud leaves with the drying ground, behind the rainbow; fog closes over an eye below it, and hides that cloud from one. */
export const coverOf = (s, air, eyeY) => { const over = smooth(160, 300, eyeY); return Math.max(s.cover * (1 - over * s.low), 0.45 * air * (1 - over * s.fog / STATES.fog.fog)); };
/** What the baked sky light depends on: the cover, the white ground, and the sheet's own light (one closed sky may be ten times as bright as another). */
export const skyOf = w => [w.cover, w.white, w.cover * (w.zen[1] + w.hor[1]) / 1.4];
/** The sheet 1 degree over the horizon toward `bearing` (linear), as weather-glsl.js draws it: by day its own colour, at night the towns' light. */
export function sheetHorizon(hor, { daylight: d, nightK = 0, white = 0 }, bearing) {
  const e = Math.sin(rad), g = (0.35 + 1.3 * domeShape(bearing)) * Math.exp(-e / 0.5), n = nightK * (1 + 2.2 * white);
  return [hor[0] * d + n * (0.018 + 0.030 * g), hor[1] * d + n * (0.015 + 0.021 * g), hor[2] * d + n * (0.0125 + 0.014 * g)];
}
/** The three horizon colours the haze takes (toward the sun, square to it, away): the clear sky's with the sheet's over them. */
export const hazeUnder = (clear, sheets, cover) => clear.map((c, j) => c.map((v, i) => lerp(v, sheets[j][i], front(cover, 0.5))));

/** How blue the far haze is under the `cover` that is drawn, 1 as on a clear day: under cloud the light in the air is grey, and drops and flakes scatter every
 *  colour alike, so a ridge in rain is grey (haze-math.js HAZE_RGB). */
export const hazeBlue = (s, cover = s.cover) => (1 - smooth(STATES.cloudy.near, STATES.rain.near, s.near)) * (1 - 0.65 * cover);

// ---- the layer ----
export const FOG_Y = 95, FOG_H = 45, MIST = { d: 0.0035, y: 85, h: 14 };
/** The layer to draw, one at a time: the fog, or the mist in the valley after rain. `land`: the usual height of the ground there (app.land); the numbers above are for the campus's. Fog grows out of a mist: the layer rises, nothing is swapped. */
export function layerOf(s, air, land = FOG_Y) {
  const mist = MIST.d * air * (1 - 0.65 * Math.min(1, s.rain)); // it rises when the rain has stopped
  const k = mist > 0 ? smooth(0, 2 * mist, s.fog) : 1; return { d: lerp(mist, s.fog, k), y: lerp(MIST.y, FOG_Y, k) + land - FOG_Y, h: lerp(MIST.h, FOG_H, k) };
}
/** Optical depth of `dist` metres of the layer between heights ya and yb (weather-glsl.js wxLayer). */
export function layerDepth(ya, yb, dist, { d, y, h }) {
  const a = clamp((ya - y) / h, -2, 60), b = clamp((yb - y) / h, -2, 60), t = b - a;
  return d * Math.exp(-a) * dist * (Math.abs(t) < 0.01 ? 1 - 0.5 * t : (1 - Math.exp(-t)) / t);
}

// ---- the ground remembers: seconds at a change time of 6 s; `rate` 1 for that, 2 for one of 3 s ----
export const GROUND = { wetIn: 8, dry: 90, whiteIn: 20, lie: 60, melt: 60, meltRain: 12 };
/**
 * Step { wet, white, lie, air } toward what the weather `s` makes of it. Snow lies a minute before it melts, and melts wet.
 * `air` is what rain leaves behind over the ground: the last clouds, the mist in the valley and the rainbow go with it.
 */
export function stepGround(g, s, dt, rate = 1) {
  const t = dt * rate, toward = (v, to, up, down) => (v < to ? Math.min(to, v + t / up) : Math.max(to, v - t / down));
  const snowing = s.white > 0, before = g.white;
  if (snowing) g.lie = GROUND.lie; else if (s.wet > 0) g.lie = 0; else g.lie = Math.max(0, g.lie - t);
  const falls = s.rain > 0.02 || s.snow > 0.02;
  g.air = toward(g.air, s.rain > 0.02 ? 1 : 0, GROUND.wetIn, GROUND.dry);
  if (snowing) { if (falls) g.white = toward(g.white, s.white, GROUND.whiteIn, GROUND.melt); }
  else if (g.lie === 0) g.white = toward(g.white, 0, GROUND.whiteIn, s.wet > 0 ? GROUND.meltRain : GROUND.melt);
  const melting = g.white < before ? 0.8 : 0;
  if (s.wet === 0 || falls) g.wet = toward(g.wet, Math.max(s.wet, melting), GROUND.wetIn, snowing ? 20 : GROUND.dry);
  return g;
}
/** Bare share of the deciduous trees: they lose their leaves as the snow settles, and have them back when it has gone. */
export const bareOf = white => smooth(0.1, 0.5, white);
/** The step in which the shadow map holds the crowns: it is drawn once more when this changes (look.js setWeather), a few times while the leaves fall. */
export const shadeStep = bare => (bare <= 0 ? 0 : bare >= 1 ? 5 : 1 + Math.floor(bare * 4));

// ---- what falls ----
// Two boxes round the eye each: a small one with drops you can follow, and behind it a wide one that makes the curtain.
export const RAIN = { n: 4000, lite: 1600, box: [22, 14, 22], speed: 7.5, len: 0.60, width: 0.005, px: 1.3, color: [0.80, 0.85, 0.93], alpha: 0.42 };
export const CURTAIN = { ...RAIN, n: 10000, lite: 4000, box: [76, 28, 76], len: 1.1, width: 0.006, px: 1.1, alpha: 0.24 };
export const SNOW = { n: 7000, lite: 2600, box: [22, 14, 22], speed: 1.1, len: 0, width: 0.026, px: 2.2, color: [1.50, 1.56, 1.64], alpha: 0.95 };
export const FLURRY = { ...SNOW, n: 18000, lite: 7000, box: [70, 28, 70], width: 0.045, px: 2, alpha: 0.85 };
export const SPLASH = { n: 900, lite: 250, box: [40, 1, 40], color: [0.85, 0.90, 0.97], alpha: 0.35 };
export const HEAVY = 1.6; // the most rain a state asks for (storm)
/** Velocity (m/s, viewer axes) of a drop that falls at `speed` leaning by `slant` the `way` the air goes. */
export const fallVelocity = (speed, slant, way = DOWNWIND) => [way[0] * speed * slant, -speed, way[1] * speed * slant];
/** What the shader adds to a seed, so a drop keeps its place in the world while the box moves with the eye. */
export const shiftOf = (gone, eye, box) => box.map((b, i) => fract((gone[i] - eye[i]) / b));
/** Where the drop with `seed` is, as the shader has it. */
export const dropAt = (seed, shift, eye, box) => box.map((b, i) => eye[i] + (fract(seed[i] + shift[i]) - 0.5) * b);

// ---- how often to draw while the view is still (frames a second; 0: nothing moves) ----
/** Whether the state `s` is one soft sheet over the whole sky. A storm's is torn, and fast. */
export const closedSheet = s => s.cover > 0.98 && s.tex < 0.5;
// Clouds are slow: from one draw to the next a loose one (4 a second) changes a pixel at its edge by 3 to 5 of 255, and a
// closed `sheet` in a whole second by 1 or 2, about the grain on it. More draws would show the same. The film keeps its own, and
// so does a night view of New York, whose red lights pulse with the frames that are drawn (`pulses`): with few they would jump.
export function drawRate({ falls, clouds, sheet = false, pulses = false, ground, rests, lite, owner }) {
  if (rests) return ground ? 2 : 0;
  if (falls) return lite ? 15 : 30;
  if (clouds && (owner === 'film' || pulses)) return lite ? 4 : 8;
  if (clouds) return !sheet ? 4 : ground ? 2 : 1;
  return ground ? 2 : 0; // drying and melting go on until they are done
}

// ---- the height map ----
// metres across and pixels (lite: phones), its top over the focus, and how far down it sees: 16 bits over 400 m are 6 mm
export const MAP = { size: 240, px: 1024, liteSize: 128, litePx: 512, wide: 4, top: 100, deep: 400 };
/** How wide a map round the view is (this one, the lamps'): `near` for an eye near the ground, `far` for one `up` in the air, which sees more of the campus and less of each metre. */
export const mapSize = (up, was, near, far) => (up > 260 ? far : up < 200 ? near : was);
/** The map's centre for a view on (x, z): kept until the focus is an eighth of the map away, on whole texels. */
export function mapCentre(x, z, last, size, px) {
  if (last && Math.max(Math.abs(x - last[0]), Math.abs(z - last[1])) < size / 8) return last;
  const t = size / px; return [Math.round(x / t) * t, Math.round(z / t) * t];
}

/** Where the map lies: on what is looked at, but never so far ahead that an eye near the ground stands off it. */
export function mapFocus(eye, focus, size) {
  const dx = focus.x - eye.x, dz = focus.z - eye.z, d = Math.hypot(dx, dz), reach = size / 2 - 40;
  return eye.y - focus.y > 60 || d <= reach ? [focus.x, focus.z] : [eye.x + dx * reach / d, eye.z + dz * reach / d];
}

// ---- the storm ----
export const random = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** Strikes from second `from` of a storm on, made one after the other from a seed. */
export function storm(seed = 1, from = 5) {
  const r = random(seed), list = [];
  let t = from;
  const add = () => {
    const far = r() < 2 / 3, km = far ? 8 + 10 * r() : 1.2 + 2.8 * r();
    const bearing = far ? 90 + 70 * r() : 360 * r();
    list.push({ at: t, km, bearing, top: Math.atan((far ? 3.2 : 1.6) / km), shape: 1 + 500 * r(), second: 0.35 + 0.25 * r(), power: r() < 0.6 ? 1 : 0.6 });
    t += 7 + Math.min(23, -7 * Math.log(1 - r())); // 7 to 30 s, 14 on average
  };
  const upTo = s => { while (!list.length || list.at(-1).at < s) add(); };
  const pulse = d => (d < 0 ? 0 : d < 0.08 ? d / 0.08 : Math.exp(-(d - 0.08) / 0.13));
  return {
    list, upTo,
    /** The flash at second `s`: { light 0 to 1, strike }. */
    at(s) { upTo(s); let best = { light: 0, strike: null }; for (const k of list) { if (k.at > s || s - k.at > 1.5) continue; const light = k.power * Math.max(pulse(s - k.at), 0.7 * pulse(s - k.at - k.second)); if (light > best.light) best = { light, strike: k }; } return best.light > 0.01 ? best : { light: 0, strike: null }; },
    /** Strikes that began in (a, b]: their thunder is due after km / 0.343 seconds. */
    between(a, b) { upTo(b); return list.filter(k => k.at > a && k.at <= b); },
  };
}
/** The rainbow's strength: a low sun, wet air and ground, and no rain falling on the eye any more. */
export const bowOf = (s, air, el) => smooth(0.3, 0.9, s.sun) * smooth(0.15, 0.6, air) * smooth(0.5, 4, el) * (1 - smooth(34, 40, el)) * (1 - smooth(0, 0.4, s.rain + s.snow));

// ---- ground by kind of surface: colour when wet, roughness when wet, puddle threshold (2: none), snow it holds ----
/** The `weather` of each row of surfaces.js, and that of what has no row there. */
export const SURFACE = {
  '': [0.80, 0.50, 2, 0.85], water: [1, 1, 2, 0], leaf: [1, 0.70, 2, 0.5], crown: [1, 0.90, 2, 0.35], needle: [1, 0.70, 2, 0.8],
  ...Object.fromEntries(Object.values(SURFACES).map(({ kind, weather }) => [kind, weather])),
};
/** How much of the snow on its boughs an evergreen shows, by how high the eye is over it (-1 right below, 1 right above): it lies on them, so from below one sees their dark side. UNVERIFIED, by eye. */
export const BOUGH = [0.5, -0.95, -0.15];
export const boughSnow = up => BOUGH[0] + (1 - BOUGH[0]) * smooth(BOUGH[1], BOUGH[2], up);
