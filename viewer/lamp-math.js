// The campus lamps after dark: which glass is a lamp, where its light falls, and which lamps are nearest the view (what
// falls shines in their light, precip.js). Pure: no imports, no DOM.

/**
 * The `n` lamps nearest a point, each with a weight from 0 to 1 for its light. A lamp's weight falls to 0 as it
 * nears the next lamp left out (so a light that moves to another lamp fades out first instead of popping) and as
 * it nears `reach` metres.
 * @param {ArrayLike<number>} xyz lamp positions, x, y, z, ...
 * @returns {{ i: number, w: number }[]} lamp index (position / 3) and weight, nearest first
 */
export function nearestLamps(xyz, x, y, z, n, reach = 60, fade = 8) {
  const near = [];
  for (let i = 0; i < xyz.length / 3; i++) {
    const d = Math.hypot(xyz[3 * i] - x, xyz[3 * i + 1] - y, xyz[3 * i + 2] - z);
    if (d >= reach || (near.length > n && d >= near[n].d)) continue;
    let k = near.length; near.push(null);
    while (k > 0 && near[k - 1].d > d) { near[k] = near[k - 1]; k--; }
    near[k] = { i, d };
    if (near.length > n + 1) near.pop();
  }
  const next = near.length > n ? near[n].d : reach;
  return near.slice(0, n).map(({ i, d }) => ({ i, w: Math.min(1, (next - d) / fade, (reach - d) / fade) }));
}

/**
 * One point per lamp post. A post exported as several parts (post, glass) gives one point per part at the same
 * place: keep the highest within `r` metres across (the head).
 * @param {number[]} xyz x, y, z, ...
 * @returns {number[]} x, y, z, ...
 */
export function onePerPost(xyz, r = 0.6) {
  const out = [];
  for (let i = 0; i < xyz.length; i += 3) {
    let j = 0;
    while (j < out.length && Math.hypot(out[j] - xyz[i], out[j + 2] - xyz[i + 2]) > r) j += 3;
    if (j === out.length) out.push(xyz[i], xyz[i + 1], xyz[i + 2]);
    else if (xyz[i + 1] > out[j + 1]) out[j + 1] = xyz[i + 1];
  }
  return out;
}

// What each light's glass does after dark, by its material: the size of its glow in metres, its colour (times the
// glow's own warm white), the share of a full lamp's light it throws on the ground and how high it hangs (`h`, m). The
// scripted build names the glass (blender/scripted/furniture.py, fixtures.py, details.py); the other names are older
// lamps. UNVERIFIED looks, set by eye.
const POST = { id: 'post', size: 2.5, rgb: [1, 1, 1], light: 1, h: 4 };
const KINDS = [
  [/lamp_blue/i, { id: 'blue', size: 1.8, rgb: [0.25, 0.5, 1.6], light: 0.35, h: 2.8, tint: true }], // emergency phone
  [/lamp_bulb/i, { id: 'bulb', size: 0.55, rgb: [1, 0.9, 0.75], light: 0.06, h: 3.6, strung: true }], // festoon lights: one bulb of a string
  [/lamp_slot/i, { id: 'slot', size: 0.9, rgb: [1, 0.95, 0.85], light: 0.25, h: 0.9 }], // bollard
  [/lamp_uplight/i, { id: 'uplight', size: 0.7, rgb: [1, 0.92, 0.78], light: 0.15, h: 1.2 }], // let into a floor before a wall
  // the masts of the sports fields: dark until a game is on (look.js setFloods). `h`: from the top lamp to the foot, by the mast
  ...[[/Yogi_Stadium/i, 'stadium', 32, 0.08], [/light_mast/i, 'mast', 19, 0.33], [/./, 'flood', 25, 0.36]]
    .map(([of, id, h, light]) => [/flood_lens|floodlight_glass/i, { id, size: 2.6, rgb: [1, 1, 1], light, h, of, field: true }]),
  [/lamp_beacon/i, { id: 'beacon', size: 3, rgb: [1, 0.02, 0.01], light: 0, h: 40, beacon: true }], // a tower's red obstruction lamp: drawn by beacons.js, lights nothing
  [/lamp_canopy/i, { id: 'canopy', size: 1.1, rgb: [1, 1, 1], light: 0.55, h: 4.5, strung: true }], // let into the roof over a gas station's pumps
  [/lamp_downlight/i, { id: 'downlight', size: 0.4, rgb: [1, 0.82, 0.55], light: 0.08, h: 3.4, strung: true }], // small lights let into a soffit
  [/lamp_lens/i, { ...POST, id: 'roof', h: 13, light: 1.2, of: /Student_Center_front_lamps/i }], // floodlights on a roof's edge that light the plaza before it
  [/lamp_lens/i, { ...POST, id: 'lens', h: 7.2 }], // car parks and streets
  [/lamp_wall/i, { id: 'wall', size: 0.9, rgb: [1, 0.95, 0.85], light: 0.3, h: 3 }], // a small lamp at a building: the same glass as in the streets, told by its size (lampsOf)
  [/lamp_globe|globeglass_opal|North_Feliciano_glass_dark/i, POST], // the last: two posts of the Science Quad, whose globes got the glass of a window
  // the neon of the Red Hawk Diner round its eave: a soft glow all along each tube, and its colour in a wet road. `tint`: the map of the
  // light on the ground holds one colour, so they light none there. `mirror`: the colour of both in a wet road, where few lights have a place
  [/diner_blue_tube/i, { id: 'neonblue', size: 1.7, rgb: [0.02, 0.07, 0.5], light: 3.5, mirror: [0.3, 0.07, 0.5], h: 3.4, tint: true, tube: true }],
  [/diner_red_tube/i, { id: 'neonred', size: 1.3, rgb: [0.34, 0.03, 0.055], light: 0, h: 3.1, tint: true, tube: true }],
  [/lamp_frosted/i, { id: 'frosted', size: 0.9, rgb: [1, 0.95, 0.85], light: 0.12, h: 3, strung: true, named: true }], // canopy lights; the same glass is in windows
];
export const LAMP_POST = POST;
const MAST_LOW = 8.5; // metres over its foot at which a mast's light stands in the lamp map
const SMALL = 0.42; // metres: a street lamp's glass is longer (0.45 m and more), most lamps on a wall, in a porch or a soffit are not
const SMALL_GLOBE = 0.41; // metres: the globes of the campus's posts are 0.51 m high, its wall lanterns 0.23 to 0.40 m
const POLES = /^prop_|Montclair_Heights/; // on poles all the same: the street kit's lamps are marks of no size (`prop_lens`, props.js), and two at the station have a short lens
const TUBE_STEP = 0.5; // metres from glow to glow along a neon tube
const LONG = 3; // metres: longer glass is a pane or a strip, not a lamp
const WALL = KINDS.find(([, k]) => k.id === 'wall')[1];

/** The kind of light whose glass has this material name, in an object of this name; null when it is no lamp. */
export function lampKind(name, object = '') {
  const kind = KINDS.find(([re, k]) => re.test(name ?? '') && (!k.of || k.of.test(object || '-')))?.[1] ?? null;
  return kind?.named && !/lamp/i.test(object) ? null : kind;
}

// Surfaces that a parking deck's or a gas station's own lamps light after dark, by the material the build gives them
// (redhawkdeck/materials.py, route46/materials.py: names with `deck_lit`, `station_lit`): how bright each shows, in shares of its own colour. The tubes and signs are the light
// itself; walls, slabs and ceilings show the light that falls on them. UNVERIFIED looks, set by eye.
const LIT = [[/deck_lit_tube/i, 5], [/deck_lit_(emergency|exit)/i, 2.5], [/deck_lit_/i, 0.45],
  [/station_lit_board|burger_(golden_arch|sign_red|lit_letters)/i, 1.1], [/station_lit_/i, 0.6], // the lit signs of the places on US 46, and what stands under the station's lit roof
  [/diner_blue_tube/i, 3.5], [/diner_(red|orange)_tube/i, 1.6], [/diner_word_blue/i, 1.6], [/diner_sign_(cream|white)/i, 0.3], [/diner_(sign_(pink|sky)|hawk_)/i, 0.7], [/diner_sign_yellow/i, 0.35], // the diner's neon and sign; the sign's yellow is also on two bollards
  [/sprague_lit_cafe_sign|_interior_f6f7fb/i, 0.1]]; // over what it has all day (alwaysLit)

/** How bright a surface with this material shows at night by the building's own lamps; 0: no such surface. */
export const litSurface = name => LIT.find(([re]) => re.test(name ?? ''))?.[1] ?? 0;

/**
 * How bright a ceiling under an open roof shows by day, in shares of its own colour: the sunlit ground round and under it lights
 * it from below, and no light of the scene does. Set by eye beside photographs of a white one at 10:45 in December (UNVERIFIED).
 */
export const groundLit = name => (/station_lit_ceiling/i.test(name ?? '') ? 0.34 : 0);

/** How bright a sign that is on all day shines by day and by night, in shares of its own colour; more turns red to pink. The light panels in the ceilings of the rooms have one colour that nothing else has. UNVERIFIED, set by eye. */
export const alwaysLit = name => (/sprague_lit_cafe_sign/i.test(name ?? '') ? 0.5 : /_interior_f6f7fb/i.test(name ?? '') ? 0.9 : 0);

/**
 * The separate bodies of a mesh: the export joins the glass of all the lamps of a tile into one mesh, and each lamp's
 * glass is a body of its own in it. Vertices at one place (split at a crease) belong together.
 * @param {ArrayLike<number>} xyz vertex positions, x, y, z, ...
 * @param {ArrayLike<number> | null} index three vertices per triangle; null: the vertices in order
 * @returns {{ list: { box: number[], at: number[], size: number }[], of: Int32Array }} each body's box (low corner, high
 *   corner), its middle and longest side, in vertex order; and the body of each vertex, -1 for one no triangle uses
 */
export function parts(xyz, index) {
  const n = xyz.length / 3, count = index ? index.length : n, up = new Int32Array(n).fill(-1), seen = new Map();
  const find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  const corner = t => {
    const i = index ? index[t] : t;
    if (up[i] < 0) {
      const key = `${Math.round(xyz[3 * i] * 500)},${Math.round(xyz[3 * i + 1] * 500)},${Math.round(xyz[3 * i + 2] * 500)}`;
      up[i] = seen.has(key) ? find(seen.get(key)) : i;
      seen.set(key, i);
    }
    return find(i);
  };
  for (let t = 0; t + 2 < count; t += 3) {
    const r = Math.min(corner(t), corner(t + 1), corner(t + 2));
    for (let k = 0; k < 3; k++) up[corner(t + k)] = r;
  }
  const nr = new Map(), boxes = [], of = new Int32Array(n).fill(-1);
  for (let i = 0; i < n; i++) {
    if (up[i] < 0) continue;
    const r = find(i);
    if (!nr.has(r)) { nr.set(r, boxes.length); boxes.push([Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]); }
    const b = boxes[of[i] = nr.get(r)];
    for (let k = 0; k < 3; k++) { b[k] = Math.min(b[k], xyz[3 * i + k]); b[k + 3] = Math.max(b[k + 3], xyz[3 * i + k]); }
  }
  return { list: boxes.map(b => ({ box: b, at: [0, 1, 2].map(k => (b[k] + b[k + 3]) / 2), size: Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) })), of };
}
export const bodies = (xyz, index) => parts(xyz, index).list;

/**
 * Points gathered into groups no wider than about 2 `r`: a string of bulbs lights the ground as a few lights.
 * @returns {{ at: number[], n: number }[]} each group's middle and how many points it has
 */
export function clusters(xyz, r) {
  const out = [];
  for (let i = 0; i < xyz.length; i += 3) {
    const c = out.find(({ at }) => Math.hypot(at[0] - xyz[i], at[1] - xyz[i + 1], at[2] - xyz[i + 2]) < r);
    if (!c) { out.push({ at: [xyz[i], xyz[i + 1], xyz[i + 2]], n: 1 }); continue; }
    c.n++;
    for (let k = 0; k < 3; k++) c.at[k] += (xyz[i + k] - c.at[k]) / c.n;
  }
  return out;
}

/** Points along the long edges of a thin tube's triangles, about `step` metres apart. */
export function along(xyz, index, step) {
  const out = [], n = index ? index.length : xyz.length / 3;
  for (let t = 0; t + 2 < n; t += 3) {
    const [a, b, c] = [0, 1, 2].map(k => { const i = 3 * (index ? index[t + k] : t + k); return [xyz[i], xyz[i + 1], xyz[i + 2]]; });
    const [d, p, q] = [[a, b], [b, c], [c, a]].map(([p, q]) => [Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), p, q]).reduce((m, e) => e[0] > m[0] ? e : m);
    for (let i = 0, k = Math.ceil(d / step); i < k; i++) { const f = (i + 0.5) / k; out.push(...p.map((v, j) => v + (q[j] - v) * f)); }
  }
  return clusters(out, step * 0.6).map(c => c.at);
}

/** Where the head of an instanced lamp post is in its own space, from its box: near its top. The site build and the viewer take the same place. */
export const postHead = (lo, hi) => [(lo[0] + hi[0]) / 2, hi[1] - (hi[1] - lo[1]) * 0.08, (lo[2] + hi[2]) / 2];

/** Heads of one mesh within `r` metres of each other are the letters of a lit sign: their glass shines, but they are no lamps. */
const apart = (xyz, r = 1) => xyz.filter((_, k) => {
  const i = k - k % 3;
  for (let j = 0; j < xyz.length; j += 3) if (j !== i && Math.hypot(xyz[j] - xyz[i], xyz[j + 2] - xyz[i + 2]) < r) return false;
  return true;
});

/**
 * How far the lamps are on, 0 to 1, by the sun's height in degrees. A sensor switches them round sunset, at full strength
 * (a photograph of the campus three minutes before sunset shows them lit); how much their light shows is up to the dark.
 */
export const lampsUp = elevation => { const t = Math.min(1, Math.max(0, (1.5 - elevation) / 3)); return t * t * (3 - 2 * t); };

// A tall tower's red obstruction lamps, by a lamp maker's summaries of the FAA's circular AC 70/7460-1: the lamps on the
// top and at the middle flash together, 30 times a minute (the rate in the edition of 2015); before that edition those
// between burn steadily on a tower of this height, since then there need be none. Which edition the TV tower follows is
// not known, and no photograph shows its lamps: UNVERIFIED.
export const FLASH_S = 2; // seconds from one flash to the next
const FADE_S = 0.5, STEPS = 4; // on and off again in half a second each, in so many steps: each step is one frame of a still view
const LEVEL = 1.5, MAST_R = 20; // metres: lamps of one height, lamps of one tower

/** How bright a flashing lamp is at `t` seconds, 0 to 1. */
export function flashAt(t) {
  const s = t - Math.floor(t / FLASH_S) * FLASH_S, up = s < FLASH_S / 2 ? s / FADE_S : (FLASH_S / 2 + FADE_S - s) / FADE_S;
  return Math.round(Math.min(1, Math.max(0, up)) * STEPS) / STEPS;
}

/** Which of these lamps ([x, y, z] each) flash: on each tower those at the top, and those at the middle height of three or more. */
export function flashing(places) {
  const out = places.map(() => false), left = new Set(places.keys());
  while (left.size) {
    const [i] = left, mast = [...left].filter(j => Math.hypot(places[j][0] - places[i][0], places[j][2] - places[i][2]) < MAST_R).sort((a, b) => places[a][1] - places[b][1]), levels = [];
    for (const j of mast) { left.delete(j); if (levels.length && places[j][1] - places[levels.at(-1)[0]][1] < LEVEL) levels.at(-1).push(j); else levels.push([j]); }
    for (const j of [...levels.at(-1), ...(levels.length > 2 ? levels[Math.floor((levels.length - 1) / 2)] : [])]) out[j] = true;
  }
  return out;
}

/**
 * How far a tower's red lamps are on, 0 to 1: a light sensor switches them, with the campus's lamps round sunset, and by
 * day when the weather is as dark and thick as rain. `near` and `fog`: the haze of a weather state (weather-math.js).
 */
export function beaconsUp(elevation, { near, fog }) {
  const t = Math.min(1, Math.max((near - 0.00034) / 0.0001, fog / 0.004, 0));
  return Math.max(lampsUp(elevation), t * t * (3 - 2 * t));
}

/**
 * The lamps among a model's meshes: a tile's in the viewer, all tiles' in the site build (tools/web-export/lamps.mjs).
 * @param {{ name: string, glass?: string, xyz?: ArrayLike<number>, index?: ArrayLike<number> | null, posts?: number[] }[]} meshes
 *   object and material names and world positions; `posts`: of an instanced post, one place per instance near its head
 * @returns {{ glows: { at: number[], kind: object }[], lights: { at: number[], kind: object, k: number }[] }} every head or
 *   bulb, and the lights they throw on the ground
 */
export function lampsOf(meshes) {
  const glows = [], posts = meshes.flatMap(m => m.posts ?? []), strung = new Map(), masts = new Map(), tubes = []; // kind -> its bulbs, its masts' lamps; the lights of neon tubes
  for (const { name, glass, xyz, index = null, own = null } of meshes) { // own: its bodies, when they are known
    const kind = (xyz || own) && lampKind(glass, name); if (!kind) continue;
    if (kind.tube) { // it shines along all its length, and a wet road shows a piece of it each 8 m or so
      const on = xyz ? along(xyz, index, TUBE_STEP) : []; for (const at of on) glows.push({ at, kind });
      if (kind.light) for (const { at } of clusters(on.flat(), 4)) tubes.push({ at: on.reduce((m, p) => Math.hypot(p[0] - at[0], p[2] - at[2]) < Math.hypot(m[0] - at[0], m[2] - at[2]) ? p : m), kind, k: kind.light }); // on the tube: the middle of a corner is in the house
      continue;
    }
    const found = (own ?? bodies(xyz, index)).filter(b => b.size <= LONG), least = kind === POST ? SMALL_GLOBE : SMALL, street = (kind === POST || /^(lens|roof)$/.test(kind.id)) && !POLES.test(name) ? found.filter(b => b.size >= least) : found, heads = street.flatMap(b => b.at);
    const each = kind.strung || kind.beacon || kind.field ? heads : apart(onePerPost(heads)); // a globe and its collar are one lamp; a tower's lamps hang over each other
    const small = street === found ? [] : apart(onePerPost(found.filter(b => b.size < least && !street.some(({ at }) => Math.hypot(at[0] - b.at[0], at[2] - b.at[2]) < 0.6)).flatMap(b => b.at))); // none that is a part of a bigger one
    if (kind.field) masts.set(kind, (masts.get(kind) ?? []).concat(heads));
    if (kind.strung) strung.set(kind, (strung.get(kind) ?? []).concat(heads));
    for (let i = 0; i < each.length; i += 3) glows.push({ at: each.slice(i, i + 3), kind });
    for (let i = 0; i < small.length; i += 3) glows.push({ at: small.slice(i, i + 3), kind: WALL });
  }
  const own = onePerPost(posts); for (let i = 0; i < own.length; i += 3) glows.push({ at: own.slice(i, i + 3), kind: POST });
  const lights = glows.filter(l => !l.kind.strung && !l.kind.tube && !l.kind.field && l.kind.light).map(l => ({ ...l, k: l.kind.light }));
  for (const [kind, bulbs] of strung) for (const c of clusters(bulbs, 1.6)) lights.push({ at: c.at, kind, k: Math.min(1, kind.light * c.n) });
  // a mast's lamps are one light. The lamp map holds the light of what hangs up to 9 m over the ground (lamp-glsl.js): it
  // stands that low there, with the reach of its real height
  for (const [kind, heads] of masts) {
    const tops = onePerPost(heads, 6), n = tops.length / 3, share = Math.min(7, kind.light * heads.length / 3 / n);
    for (let i = 0; i < tops.length; i += 3) lights.push({ at: [tops[i], tops[i + 1] - kind.h + MAST_LOW, tops[i + 2]], kind, k: share });
  }
  return { glows, lights: lights.concat(tubes) };
}

/** What lampsOf found as plain numbers by kind, to a centimetre, for the manifest; unpackLamps turns them back. */
export function packLamps({ glows, lights }) {
  const out = {}, r = v => Math.round(v * 100) / 100, of = kind => out[kind.id] ??= { glows: [], lights: [] };
  for (const { at, kind } of glows) of(kind).glows.push(...at.map(r));
  for (const { at, kind, k } of lights) of(kind).lights.push(...at.map(r), r(k));
  return out;
}
export function unpackLamps(packed) {
  const glows = [], lights = [];
  for (const kind of KINDS.map(([, k]) => k)) {
    const p = packed[kind.id]; if (!p) continue;
    for (let i = 0; i < p.glows.length; i += 3) glows.push({ at: p.glows.slice(i, i + 3), kind });
    for (let i = 0; i < p.lights.length; i += 4) lights.push({ at: p.lights.slice(i, i + 3), kind, k: p.lights[i + 3] });
  }
  return { glows, lights };
}

/** How far from its foot a lamp `h` metres high lights level ground, in metres. */
export const reachOf = h => 4.5 * h;
/** The light on level ground `r` metres from the foot of a lamp `h` metres high; 1 at its foot, 0 at its reach. */
export function poolAt(r, h) {
  const a = r / (1.25 * h), b = r / reachOf(h); // a globe spreads its light: a little wider than a bare point would
  return b >= 1 ? 0 : (1 + a * a) ** -1.5 * (1 - b * b) ** 2;
}

/**
 * The light of all lamps as one map seen from straight above, so that every lamp lights its ground and none costs a
 * light of its own. A texel holds four numbers: the way to the lamp that lights it (metres in x and z; between lamps
 * their mean, the brighter counting more), that lamp's height, and what level ground gets from all of them together.
 * @param {{ at: number[], k: number, h: number }[]} lamps heads (x, y, z), strength, height over the ground
 * @param {{ x: number, z: number, size: number, px: number }} map its middle, metres and texels across
 * @param {Float32Array | Uint16Array} out 4 px px numbers, rows from low z to high
 * @param {(v: number) => number} half turns a number into the texture's own (half floats)
 */
export function paintLamps(lamps, { x, z, size, px }, out, half = v => v) {
  out.fill(0);
  if (sums?.length !== 5 * px * px) sums = new Float32Array(5 * px * px); else sums.fill(0);
  const m = size / px, middle = px / 2 - 0.5;
  // lamp by lamp onto the texels it reaches (a mast reaches 100 m and more, over many others), then each texel's mean
  for (const { at, k, h } of lamps) {
    const u = (at[0] - x) / m + middle, v = (at[2] - z) / m + middle, r = reachOf(h) / m;
    for (let j = Math.max(0, Math.ceil(v - r)); j <= Math.min(px - 1, v + r); j++) for (let i = Math.max(0, Math.ceil(u - r)); i <= Math.min(px - 1, u + r); i++) {
      const a = u - i, b = v - j, e = k * poolAt(Math.hypot(a, b) * m, h), w = e * e; if (!w) continue;
      const s = 5 * (j * px + i); sums[s] += e; sums[s + 1] += w; sums[s + 2] += w * a; sums[s + 3] += w * b; sums[s + 4] += w * at[1];
    }
  }
  for (let n = 0; n < px * px; n++) {
    const s = 5 * n, t = 4 * n, w = sums[s + 1]; if (!w) continue;
    out[t] = half(sums[s + 2] / w * m); out[t + 1] = half(sums[s + 3] / w * m); out[t + 2] = half(sums[s + 4] / w); out[t + 3] = half(evenLight(sums[s]));
  }
  return out;
}
/** Light that many lamps add up to on one place. Floodlights are aimed so that the light lies even on the field: what
 *  stands at the foot of a mast (the seats, a walk) gets little more than the field, and never twice what one lamp gives.
 *  UNVERIFIED: the numbers are set by eye. */
export const evenLight = e => e <= 1.2 ? e : 1.2 + (e - 1.2) / (1 + (e - 1.2) / 0.9);
let sums = null; // of each texel: the light, its weights, and by weight the way to the lamp (texels) and the lamp's height
