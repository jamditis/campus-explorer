// The leaves of a grown tree (tree-grow-math.js): sprays of leaves on its last twigs, how open to the sky and to the sun each of
// them stands in the crown, and their cards as triangles. Pure and the same every time;
// leaves.js draws them with the pictures of leaf-math.js.
import { random } from './weather-math.js';
import { CELLS, LINES, KITE, cellsOf } from './leaf-math.js';

const TAU = Math.PI * 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k;
const norm = (x, y, z) => { const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]; };

/**
 * The leaves of each habit (tree-grow-math.js HABIT, EVERGREENS). kind: the picture (leaf-math.js). card: how long a spray is on a
 * grown tree, a share of its height (SIZE for the other ages). level: how level the sprays lie, 0 every way to 1 flat. hang: how much they hang (under 0: they
 * point up). shade: a spray that stands less open than this has died of shade, so the inside of the crown is hollow. cover: how
 * much of its card a spray covers. tuft: how much its leaves stand in tufts with air between them, 0 (not at all) to 1 (an open crown, as of an oak). through: how much of the sun's light passes a leaf, against what it throws back. UNVERIFIED: set by eye beside photographs of the campus.
 */
export const LEAVES = {
  AmericanBeech: { kind: 'beech', card: 0.052, level: 0.60, hang: 0.16, shade: 0.11, cover: 0.59, tuft: 0.5, through: 1.05 },
  HoneyLocust: { kind: 'locust', card: 0.056, level: 0.60, hang: 0.15, shade: 0.14, cover: 0.47, tuft: 0.8, through: 0.9 },
  LondonPlane: { kind: 'plane', card: 0.056, level: 0.45, hang: 0.20, shade: 0.34, cover: 0.52, tuft: 0.7, through: 1 },
  PinOak: { kind: 'oak', card: 0.050, level: 0.55, hang: 0.05, shade: 0.12, cover: 0.49, tuft: 1, through: 0.8 },
  RedMaple: { kind: 'redmaple', card: 0.058, level: 0.52, hang: 0.26, shade: 0.14, cover: 0.56, tuft: 0.35, through: 1 },
  SugarMaple: { kind: 'sugarmaple', card: 0.057, level: 0.55, hang: 0.22, shade: 0.14, cover: 0.59, tuft: 0.35, through: 1 },
  Sweetgum: { kind: 'sweetgum', card: 0.052, level: 0.40, hang: 0.20, shade: 0.25, cover: 0.53, tuft: 0.5, through: 1 },
  TulipPoplar: { kind: 'tulip', card: 0.054, level: 0.40, hang: 0.20, shade: 0.27, cover: 0.48, tuft: 0.6, through: 1.05 },
  Cherry: { kind: 'cherry', card: 0.062, level: 0.30, hang: 0.55, shade: 0.12, cover: 0.48, tuft: 0.5, through: 0.95 },
  WhitePine: { kind: 'pine', card: 0.050, level: 0.68, hang: -0.18, shade: 0.06, cover: 0.42, tuft: 0.25, through: 0.5 },
  NorwaySpruce: { kind: 'spruce', card: 0.044, level: 0.0, hang: 1.8, shade: 0.05, cover: 0.50, tuft: 0, through: 0.3 },
  BlueSpruce: { kind: 'spruce', card: 0.044, level: 0.3, hang: 0.2, shade: 0.05, cover: 0.50, tuft: 0, through: 0.25 },
  OldCedar: { kind: 'cedar', card: 0.038, level: 0.50, hang: -0.12, shade: 0.28, cover: 0.43, tuft: 0, through: 0.35 },
};
/** A spray against the tree's height: a small tree's leaves are not small ones. And how many sprays the last twigs of an old tree bear. */
const SIZE = { young: 1.5, grown: 1, old: 0.85 }, MORE = 0.45;

// ---- tufts ----
const TUFT = 0.22, FLAT = 1.6, PULL = 0.3, AIR = 0.15; // from the middle of one tuft to the next, a share of the height; how much flatter than wide one is; how far its sprays move toward its middle and how much air stands between two of them where `tuft` is 1
/**
 * Stand the sprays of `s` in tufts, each round the nearest of some middles. Those inside the crown move toward it, the outermost stay, so that the crown keeps its outline; and where the kind is an open one the few between two tufts go.
 * `late`, one number for a tuft, 0..1: when it turns in fall, those outside and high up first. As many sprays have a number under 0.3, say, as 0.3 of them all. A generator.
 */
function* tufts(s, age, rnd) {
  const k = s.L.tuft; if (!k) return;
  const far = TUFT * (age === 'young' ? 1.2 : age === 'old' ? 0.8 : 1), M = [], own = new Uint8Array(s.n), air = new Float32Array(s.n);
  const off = (m, i) => Math.sqrt((m.x - s.x[i]) ** 2 + FLAT * (m.y - s.y[i]) ** 2 + (m.z - s.z[i]) ** 2);
  for (let q = 0; q < s.n; q++) { const i = (q * 7919) % s.n; if (M.every(m => off(m, i) > far)) M.push({ x: s.x[i], y: s.y[i], z: s.z[i], sum: [0, 0, 0], n: 0 }); if (q % 500 === 499) yield; }
  const all = [0, 0, 0]; let low = 9, high = 0, wide = 0;
  for (let i = 0; i < s.n; i++) {
    let a = 9, b = 9; for (const [j, m] of M.entries()) { const e = off(m, i); if (e < a) { b = a; a = e; own[i] = j; } else if (e < b) b = e; }
    air[i] = (b - a) / far; const m = M[own[i]], at = [s.x[i], s.y[i], s.z[i]]; m.n++; for (let c = 0; c < 3; c++) { m.sum[c] += at[c]; all[c] += at[c]; }
    low = Math.min(low, at[1]); high = Math.max(high, at[1]); wide = Math.max(wide, Math.hypot(at[0], at[2])); if (i % 500 === 499) yield;
  }
  const mid = all.map(v => v / s.n), rim = new Float32Array(8 * 5), wayOf = ([x, y, z]) => Math.min(4, Math.floor((y / Math.hypot(x, y, z) + 1) * 2.5)) * 8 + (Math.floor(Math.atan2(z, x) / TAU * 8) + 8) % 8, from = i => [s.x[i] - mid[0], s.y[i] - mid[1], s.z[i] - mid[2]]; let past = 0;
  for (let i = 0; i < s.n; i++) { const v = from(i), c = wayOf(v); rim[c] = Math.max(rim[c], Math.hypot(...v)); } // how far the crown goes, by the way from its middle
  for (const m of M) { m.at = m.sum.map(v => v / m.n); m.late = 0.9 * (1 - Math.hypot(m.at[0], m.at[2]) / wide) + 0.9 * (1 - (m.at[1] - low) / (high - low)) + 0.4 * rnd(); }
  for (const m of [...M].sort((a, b) => a.late - b.late)) { m.late = (past + m.n / 2) / s.n; past += m.n; }
  let n = 0; for (let i = 0; i < s.n; i++) {
    const m = M[own[i]]; if (air[i] < k * AIR * (0.4 + 1.2 * rnd())) continue;
    const at = [s.x[i], s.y[i], s.z[i]], v = from(i), go = k * PULL * clamp((1 - Math.hypot(...v) / rim[wayOf(v)]) * 4, 0, 1); // all of it in from a quarter under the outline
    for (const c of ['size', 'low', 'tint']) s[c][n] = s[c][i]; for (let c = 0; c < 3; c++) s.d[n * 3 + c] = s.d[i * 3 + c];
    [s.x[n], s.y[n], s.z[n]] = at.map((p, c) => p + (m.at[c] - p) * go); s.late[n++] = m.late; if (i % 500 === 499) yield;
  }
  s.n = n;
}

// ---- how open the crown is ----
const C = 1 / 28, NX = 38, NY = 34, OX = NX / 2 * C, OY = 1.5 * C; // cells of the crown, and where the first one begins
/** 26 ways out of a cell and how much each counts (Lebedev's points for a sphere). */
const WAYS = []; for (const i of [-1, 0, 1]) for (const j of [-1, 0, 1]) for (const k of [-1, 0, 1]) { const n = i * i + j * j + k * k; if (n) WAYS.push({ i, j, k, l: Math.sqrt(n), w: [0, 1 / 21, 4 / 105, 27 / 840][n] }); }
/**
 * How open each place in a crown is, for sprays at `x`, `y`, `z` that each cover the area `a`: light comes in from every way through
 * the leaves that stand there. Returns at(x, y, z, out): out[3] the share of the light that gets there on the mean over all ways, and out[0..2]
 * the way it is more open than that, as long as the difference is: a point sees the share out[3] + out[0..2] . w of the light from
 * a way w. A generator.
 */
export function* opening({ x, y, z, n }, a) {
  const thick = new Float32Array(NX * NY * NX), k = 0.5 * a / C ** 3; // half of a leaf's area faces any way
  const spot = (px, py, pz, f) => { // the eight cells round a point
    const u = clamp((px + OX) / C - 0.5, 0, NX - 1.001), v = clamp((py + OY) / C - 0.5, 0, NY - 1.001), w = clamp((pz + OX) / C - 0.5, 0, NX - 1.001), i = Math.floor(u), j = Math.floor(v), l = Math.floor(w), fu = u - i, fv = v - j, fw = w - l;
    for (let c = 0; c < 8; c++) f(((l + (c >> 2)) * NY + j + ((c >> 1) & 1)) * NX + i + (c & 1), (c & 1 ? fu : 1 - fu) * (c & 2 ? fv : 1 - fv) * (c & 4 ? fw : 1 - fw));
  };
  for (let i = 0; i < n; i++) { spot(x[i], y[i], z[i], (c, w) => { thick[c] += w * k; }); if (i % 1000 === 999) yield; }
  const F = new Float32Array(NX * NY * NX * 4), T = new Float32Array(NX * NY * NX);
  for (const { i, j, k: m, l, w } of WAYS) { // from the far side in: what a cell gets is what the next one out got, less what that one keeps
    const hop = (m * NY + j) * NX + i, s = 0.5 * C * l, seq = (d, N) => (d > 0 ? [N - 1, -1, -1] : [0, N, 1]), [x0, x1, dx] = seq(i, NX), [y0, y1, dy] = seq(j, NY), [z0, z1, dz] = seq(m, NX);
    for (let c = z0; c !== z1; c += dz) for (let b = y0; b !== y1; b += dy) for (let e = x0; e !== x1; e += dx) {
      const at = (c * NY + b) * NX + e, inside = c + m >= 0 && c + m < NX && b + j >= 0 && b + j < NY && e + i >= 0 && e + i < NX;
      const t = T[at] = inside ? T[at + hop] + s * (thick[at + hop] + thick[at]) : 0, v = w * Math.exp(-t), o = at * 4;
      F[o] += 3 * v * i / l; F[o + 1] += 3 * v * j / l; F[o + 2] += 3 * v * m / l; F[o + 3] += v;
    }
    yield;
  }
  return (px, py, pz, out = [0, 0, 0, 0]) => { out[0] = out[1] = out[2] = out[3] = 0; spot(px, py, pz, (c, w) => { for (let q = 0; q < 4; q++) out[q] += w * F[c * 4 + q]; }); return out; };
}

/** The part of its card's square that a kite fills. */
const AREA = KITE.reduce((s, [x, y], i) => { const [u, v] = KITE[(i + 1) % 4]; return s + (x * v - u * y) / 2; }, 0);
/**
 * The leaves of a tree from grow(): where a spray sits, which way it points and lies, its size, and how open the crown is there. Returns
 * { L, n, x, y, z (its foot), d (the way it points), up (its upper side), size, low, rank, tint, late, flip, open }: typed arrays,
 * and `open` as opening() gives it, for the wood too. `rank` 0..1: in which order the leaves fall, and which ones a tree some way off keeps;
 * spread evenly over the crown. A generator.
 */
export function* leavesOf(tree, L = LEAVES[tree.name]) {
  const rnd = random(tree.axes.length * 31 + 7), g = () => rnd() + rnd() - 1, all = tree.axes.filter(a => a.lv >= 3), card = L.card * SIZE[tree.age];
  if (tree.age === 'old') all.push(...all.filter(a => a.lv === 5 && rnd() < MORE).map(a => ({ ...a, tip: true }))); // a second spray, on the twig's end
  const leader = tree.axes.find(a => a.lv === 1 && a.at === 1), hung = L.hang > 1; // the last fifth of a single trunk bears short shoots all round: from the air there is no hole in the top of a beech, and a spruce's tip is no bare wire
  if (leader) for (const a of [tree.trunk, leader]) for (let i = 1, w = rnd() * TAU; i < a.x.length; i++) if (a.y[i] > (hung ? 0.97 : 0.78)) for (let k = 0; k < 4; k++) {
    w += TAU * 0.382; all.push({ lv: 1, parent: tree.trunk, tip: true, x: [a.x[i]], y: [a.y[i]], z: [a.z[i]], low: [a.low[i]], dir: [hung ? [0.35 * Math.cos(w), 1, 0.35 * Math.sin(w)] : [Math.cos(w), 0.5, Math.sin(w)]] });
  }
  const cap = all.length;
  const s = { L, age: tree.age, n: 0, x: new Float32Array(cap), y: new Float32Array(cap), z: new Float32Array(cap), d: new Float32Array(cap * 3), up: new Float32Array(cap * 3), size: new Float32Array(cap), low: new Float32Array(cap), rank: new Float32Array(cap), tint: new Float32Array(cap), late: new Float32Array(cap), flip: new Uint8Array(cap), open: null };
  const hue = new Map(), hueOf = a => { let h = hue.get(a); if (h === undefined) hue.set(a, h = rnd()); return h; }; // each limb a little lighter or darker, and each of its branches
  yield;
  for (const a of all) {
    const e = a.x.length - 1, i = a.tip ? e : a.lv === 5 ? 0 : e - 1, n = s.n++; // a last twig bears leaves from its foot on, a branch at its end
    let b = a; while (b.lv > 3) b = b.parent;
    s.x[n] = a.x[i]; s.y[n] = a.y[i]; s.z[n] = a.z[i]; s.low[n] = a.low[e]; s.tint[n] = 0.5 * hueOf(b) + 0.5 * hueOf(b.parent);
    const [dx, dy, dz] = a.tip ? a.dir.at(-1) : norm(a.x[e] - a.x[i], a.y[e] - a.y[i], a.z[e] - a.z[i]), d = norm(dx + 0.25 * g(), dy - L.hang + 0.25 * g(), dz + 0.25 * g());
    s.d.set(d, n * 3); s.size[n] = card * (0.85 + 0.3 * rnd());
    if (n % 500 === 499) yield;
  }
  yield* tufts(s, tree.age, rnd); const mean = card ** 2 * AREA * L.cover; let open = yield* opening(s, mean); const o = [0, 0, 0, 0];
  let n = 0; for (let i = 0; i < s.n; i++) { // the ones in deep shade go
    open(s.x[i] + s.d[i * 3] * card / 2, s.y[i] + s.d[i * 3 + 1] * card / 2, s.z[i] + s.d[i * 3 + 2] * card / 2, o); if (o[3] < L.shade * (0.7 + 0.6 * rnd())) continue;
    for (const k of ['x', 'y', 'z', 'size', 'low', 'tint', 'late']) s[k][n] = s[k][i];
    for (let k = 0; k < 3; k++) s.d[n * 3 + k] = s.d[i * 3 + k];
    n++; if (n % 500 === 499) yield;
  }
  s.n = n; open = s.open = yield* opening(s, mean); yield;
  for (let i = 0; i < n; i++) {
    const d = s.d.subarray(i * 3, i * 3 + 3), f = 1 - L.level; open(s.x[i], s.y[i], s.z[i], o); const l = Math.hypot(o[0], o[1], o[2]) || 1;
    let u = [o[0] / l * f * 0.6 + g() * f * 1.2, L.level + 0.25 * f + o[1] / l * f * 0.6 + g() * f * 1.2, o[2] / l * f * 0.6 + g() * f * 1.2]; const k = u[0] * d[0] + u[1] * d[1] + u[2] * d[2]; // its upper side: up, out of the crown, or any way
    u = norm(u[0] - k * d[0], u[1] - k * d[1], u[2] - k * d[2]); s.up.set(u, i * 3); s.rank[i] = (i * 0.618034) % 1; s.flip[i] = rnd() < 0.5 ? 1 : 0;
    if (i % 500 === 499) yield;
  }
  return s;
}

/** In how many steps the cards say when a tuft turns. */
export const LATES = 16;
/** What the numbers of cards() are shares of: a place, and how far a card's corner stands from its middle. */
export const SPAN = 1.25, REACH = 0.0625;
/**
 * A tree some way off keeps this share of its sprays, each this much larger, so that its crown covers the same area (measured: within 3 % at 60 m).
 * The way from one to the other is even: thin() says it, and the shader does the same (leaves.js), so there is no step where a tree changes.
 */
export const FEW = 0.3, GROWN = 0.965 / Math.sqrt(FEW);
/** The sizes of the sprays that stay and of those that go, `k` of the way (0 near, 1 far): together they cover as much all the way. */
export function thin(k) { const stay = lerp(1, GROWN, k); return { stay, go: Math.sqrt(Math.max(0, (lerp(1, FEW * GROWN ** 2, k) - FEW * stay ** 2) / (1 - FEW))) }; }
/**
 * The sprays of leavesOf() as cards: kites of two triangles, bent across the middle, four points each: foot, side, tip, side. The sprays that a tree some
 * way off keeps come first: `few`, how much of `index` they take. Returns typed arrays, all but the last two normalized: position (Int16 x 4: the
 * card's middle over SPAN, and `low`, the lowest point of the way from the trunk), spray (Int8 x 4: the corner from the middle over REACH, and
 * LATES steps of `late` with 8 of the tint in each), normal (Int8 x 4: what opening() says of the corner), leaf (Uint8 x 4, whole numbers: its place in the atlas in 256ths, the rank, and
 * `through` in 96ths, 128 more where the picture to the right is a finer one of the kind, for the grown card), index (Uint16). A generator.
 */
export function* cards(s) {
  const { n, open } = s, at = [], cells = cellsOf(s.L.kind), old = s.age === 'old', [cx, cy] = cells[old ? cells.length - 1 : 0]; // a large card has more and smaller leaves
  for (const far of [true, false]) for (let i = 0; i < n; i++) if (s.rank[i] < FEW === far) at.push(i);
  const P = new Int16Array(n * 16), O = new Int8Array(n * 16), N = new Int8Array(n * 16), U = new Uint8Array(n * 16), I = new Uint16Array(n * 6), o = [0, 0, 0, 0], last = Math.round(s.L.through * 96) + (cells.length > 1 && !old ? 128 : 0); yield;
  for (const [q, i] of at.entries()) {
    const c = s.size[i], [dx, dy, dz] = s.d.subarray(i * 3, i * 3 + 3), [ux, uy, uz] = s.up.subarray(i * 3, i * 3 + 3), sx = dy * uz - dz * uy, sy = dz * ux - dx * uz, sz = dx * uy - dy * ux;
    const mx = s.x[i] + dx * c / 2, my = s.y[i] + dy * c / 2, mz = s.z[i] + dz * c / 2;
    for (const [j, [u, v]] of KITE.entries()) {
      // past the bend it dips 35 degrees; its sides hang a little
      const f = Math.min(v, KITE[1][1]), t = v - f, w = (u - 0.5) * c, a = (f + t * 0.82 - 0.5) * c, b = -(t * 0.57 + (u === 0.5 ? 0 : 0.07)) * c, x = dx * a + ux * b + sx * w, y = dy * a + uy * b + sy * w, z = dz * a + uz * b + sz * w, k = (q * 4 + j) * 4;
      P[k] = Math.round(mx / SPAN * 32767); P[k + 1] = Math.round(my / SPAN * 32767); P[k + 2] = Math.round(mz / SPAN * 32767); P[k + 3] = Math.round(clamp(s.low[i], 0, 1) * 32767);
      O[k] = Math.round(clamp(x / REACH, -1, 1) * 127); O[k + 1] = Math.round(clamp(y / REACH, -1, 1) * 127); O[k + 2] = Math.round(clamp(z / REACH, -1, 1) * 127); O[k + 3] = Math.round(s.late[i] * (LATES - 1)) * 8 + Math.round(s.tint[i] * 7);
      open(mx + x, my + y, mz + z, o); for (let e = 0; e < 4; e++) N[k + e] = Math.round(clamp(o[e], -1, 1) * 127);
      U[k] = Math.round((cx + (s.flip[i] ? 1 - u : u)) * 256 / CELLS) || 0; U[k + 1] = Math.min(255, Math.round((cy + v) * 256 / LINES)); U[k + 2] = Math.round(s.rank[i] * 255); U[k + 3] = last;
    }
    I.set([q * 4, q * 4 + 1, q * 4 + 3, q * 4 + 3, q * 4 + 1, q * 4 + 2], q * 6);
    if (q % 300 === 299) yield;
  }
  return { position: P, spray: O, normal: N, leaf: U, index: I, few: at.findIndex(i => s.rank[i] >= FEW) * 6 };
}
