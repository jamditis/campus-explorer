// The plants of the detail levels of a square (levels.mjs). A shrub of the full tiles is some hundred leaf cards of a few
// centimetres, too small for a simplifier: it drops them all and the bed is bare. A level draws each plant as one small dome
// as wide and as high as its leaves, in the colour one sees of them. Pure.
import { Places, grid, hull, normal } from './level_geom.mjs';

const SIDES = [0, 6, 5, 4]; // by level
// height and width of each ring of a dome, the last one a point
const BALL = [[0, 0.62], [0.4, 1], [0.78, 0.74], [1, 0]], ROUND = [[0, 0.9], [0.65, 0.92], [1, 0]], POINTED = [[0, 1.05], [1, 0]];
const LARGE = [0, 0.5, 0.9, 3]; // metres, by level: a plant of this size is a round dome, a smaller one a plain point
const ROOMY = [0, 1.4, 2.2, Infinity]; // metres, by level: a plant of this size, some eight pixels where the level starts, has a round outline
const LEAST = [0, 0.18, 0.4, 1]; // metres, by level: a smaller plant has no dome
const BED = [0, 1.25, 2.5, 5], CLOSE = 0.2; // metres, by level: small plants are one block for each square of this size, where they cover this share of it
const AIR = 1.6; // plants that cover a share of their bed in plan cover this many times as much of it as one sees it from the air, for they stand up
const OVER = [0, 0.02, 0.04, 0.15]; // metres, by level: a block is this much higher than its plants, for the ground under it moved
const WIDE = 0.95; // half of a plant is wider than this share of its leaves: a few reach out farther
const UP = 0.65; // how far a leaf's light is bent to the sky (look.js LEAF_UP)
const CLUMP = 1.5; // metres: the leaves of a hedge that is one mesh, in lengths of this

const share = (sorted, f) => sorted[Math.min(sorted.length - 1, Math.floor(f * sorted.length))];
/** The room that some leaves take: their middle, the way they lie, half of their width both ways, foot and top. `points` is a flat list x, y, z. */
export function extentOf(points) {
  const n = points.length / 3, m = [0, 0]; for (let i = 0; i < n; i++) { m[0] += points[i * 3] / n; m[1] += points[i * 3 + 2] / n; }
  let xx = 0, xz = 0, zz = 0;
  for (let i = 0; i < n; i++) { const x = points[i * 3] - m[0], z = points[i * 3 + 2] - m[1]; xx += x * x; xz += x * z; zz += z * z; }
  const turn = Math.atan2(2 * xz, xx - zz) / 2, u = [Math.cos(turn), Math.sin(turn)], along = [], across = [], high = [];
  for (let i = 0; i < n; i++) {
    const x = points[i * 3] - m[0], z = points[i * 3 + 2] - m[1]; high.push(points[i * 3 + 1]);
    along.push(Math.abs(x * u[0] + z * u[1])); across.push(Math.abs(z * u[0] - x * u[1]));
  }
  for (const l of [along, across, high]) l.sort((a, b) => a - b);
  return { middle: m, u, half: [share(along, WIDE), share(across, WIDE)], foot: share(high, 0.01), top: share(high, 0.97) };
}
const REACH = 0.8, FARTHEST = 0.5; // the share of the leaves of a hedge that its body takes in, and metres that it grows at most
/** How far the leaves of a hedge stand out from its body, for most of them. `leaves`: places on them; `way(place, far)`: how far one is from the body. */
export function reachOf(leaves, way) {
  return leaves.length ? share(leaves.map(p => way(p, FARTHEST)).sort((a, b) => a - b), REACH) : 0;
}
/** The places of a body that is `by` metres larger: each corner goes out along every way that its faces look, so that an edge stays an edge. */
export function grown({ P, I }, by) {
  const places = new Places(), ways = [], out = P.slice(), at = v => places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2]));
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t], I[t + 1], I[t + 2]], n = normal(...v.map(i => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]])), l = Math.hypot(...n); if (!l) continue;
    const way = n.map(c => c / l), same = w => w[0] * way[0] + w[1] * way[1] + w[2] * way[2] > 0.9;
    for (const i of v) { const own = ways[at(i)] ??= []; if (!own.some(same)) own.push(way); }
  }
  for (const v of new Set(I)) for (const way of ways[at(v)] ?? []) for (let k = 0; k < 3; k++) out[v * 3 + k] += way[k] * by;
  return out;
}
/** Dressed surfaces (level_geom.mjs) in which the normals of plants are bent to the sky, as the viewer bends those of leaves. */
export function bent(skins) {
  for (const [kind, s] of skins) if (kind === 'plant') {
    for (let i = 0; i < s.N.length; i += 3) {
      const n = [0, 1, 2].map(k => s.N[i + k] * (1 - UP) + (k === 1 ? UP : 0)), l = Math.hypot(...n) || 1; n.forEach((v, k) => { s.N[i + k] = v / l; });
    }
  }
  return skins;
}
const SEEN = 24, MOST = 400, FINEST = 0.03; // cells of the view of a plant along its side, at least and at most, and metres of a cell that is fine enough
const FROM = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([x, z]) => [x * Math.SQRT1_2, Math.SQRT1_2, z * Math.SQRT1_2]); // half way up the sky, from four sides
/**
 * The tone of a plant as one sees it from the air. A bed of flowers has more leaf than petal, but its petals lie on top: a mean by area would paint it
 * brown. `parts`: { P, I, T, tone, solid }, places in metres; `solid(u, v)`, null for a part without holes, says whether a leaf's picture is opaque there.
 */
export function seenTone(parts) {
  const [first] = parts; if (parts.every(p => p.tone.every((v, k) => Math.abs(v - first.tone[k]) < 1e-3))) return first.tone;
  const lo = [Infinity, Infinity, Infinity], hi = lo.map(v => -v), sum = [0, 0, 0]; let all = 0;
  for (const { P } of parts) for (let i = 0; i < P.length; i++) { lo[i % 3] = Math.min(lo[i % 3], P[i]); hi[i % 3] = Math.max(hi[i % 3], P[i]); }
  const mid = lo.map((v, k) => (v + hi[k]) / 2), wide = Math.hypot(...lo.map((v, k) => hi[k] - v)) || 1;
  const n = Math.min(MOST, Math.max(SEEN, Math.ceil(wide / FINEST)));
  for (const to of FROM) {
    const side = to[0] ? [0, 0, 1] : [1, 0, 0], up = [-to[0], Math.SQRT1_2, -to[2]];
    const depth = new Float32Array(n * n).fill(-Infinity), tone = new Int16Array(n * n).fill(-1);
    const seen = p => [side, up, to].map(a => a.reduce((s, v, k) => s + v * (p[k] - mid[k]), 0));
    const cell = v => Math.floor((v / wide + 0.5) * (n - 1));
    parts.forEach((part, i) => eachPlace(part, wide / n, seen, ([x, y, d]) => {
      const c = cell(y) * n + cell(x); if (d > depth[c]) { depth[c] = d; tone[c] = i; }
    }));
    for (const i of tone) if (i >= 0) { all++; for (let k = 0; k < 3; k++) sum[k] += parts[i].tone[k]; }
  }
  return all ? sum.map(v => v / all) : first.tone;
}
/** Calls `back` with places on every triangle of a part, no farther apart than `step`, as `seen` puts them; not where its picture has a hole. */
function eachPlace({ P, I, T, solid }, step, seen, back) {
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t], I[t + 1], I[t + 2]], [a, b, c] = v.map(i => seen([P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]));
    const n = Math.ceil(Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(b[0] - c[0], b[1] - c[1]), Math.hypot(c[0] - a[0], c[1] - a[1])) / step) + 1;
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) {
      const f = [i / n, j / n, (n - i - j) / n], mix = (X, w, k) => X[v[0] * w + k] * f[0] + X[v[1] * w + k] * f[1] + X[v[2] * w + k] * f[2];
      if (!solid || solid(mix(T, 2, 0), mix(T, 2, 1))) back([0, 1, 2].map(k => a[k] * f[0] + b[k] * f[1] + c[k] * f[2]));
    }
  }
}
/** A plant's dome at a level, { P, N, I }, or null for one that is too small there. */
export function dome({ middle, u, half, foot, top }, level) {
  const size = longest({ half, foot, top }); if (size < LEAST[level]) return null;
  // a ring of few sides covers less than the round one through its corners, so it is wider by as much: a row of shrubs would get gaps
  const sides = SIDES[level], wider = Math.sqrt(2 * Math.PI / (sides * Math.sin(2 * Math.PI / sides)));
  const rings = size < LARGE[level] ? POINTED : size < ROOMY[level] ? ROUND : BALL, P = [], N = [], I = [];
  rings.forEach(([h, w], r) => {
    for (let s = 0; s < (w ? sides : 1); s++) {
      const a = (s + r / 2) / sides * 2 * Math.PI, x = Math.cos(a) * w * wider, z = Math.sin(a) * w * wider, X = x * half[0], Z = z * half[1];
      P.push(middle[0] + X * u[0] - Z * u[1], foot + (top - foot) * h, middle[1] + X * u[1] + Z * u[0]);
      const n = [(x * u[0] - z * u[1]) * (1 - UP), UP + (1 - UP) * h, (x * u[1] + z * u[0]) * (1 - UP)], l = Math.hypot(...n); N.push(...n.map(v => v / l));
    }
  });
  let low = 0;
  for (let r = 1; r < rings.length; r++) {
    const next = low + sides;
    for (let s = 0; s < sides; s++) {
      const a = low + s, b = low + (s + 1) % sides;
      if (rings[r][1]) I.push(a, next + s, b, b, next + s, next + (s + 1) % sides); else I.push(a, next, b);
    }
    low = next;
  }
  return { P, N, I };
}
/** The leaves of a mesh in lumps of about CLUMP metres, a flat list of places each: a single shrub is one, a hedge a row of them. `P` in world places. */
export function lumps(P, I) {
  const lo = [Infinity, Infinity], hi = [-Infinity, -Infinity], all = new Map(), side = [0, 2];
  for (const v of I) side.forEach((k, j) => { lo[j] = Math.min(lo[j], P[v * 3 + k]); hi[j] = Math.max(hi[j], P[v * 3 + k]); });
  const n = side.map((_, j) => Math.max(1, Math.round((hi[j] - lo[j]) / CLUMP)));
  for (let t = 0; t < I.length; t += 3) {
    const part = (k, j) => ((P[I[t] * 3 + k] + P[I[t + 1] * 3 + k] + P[I[t + 2] * 3 + k]) / 3 - lo[j]) / Math.max(hi[j] - lo[j], 1e-6);
    const c = side.map((k, j) => Math.min(n[j] - 1, Math.floor(part(k, j) * n[j]))), key = c[0] * 4096 + c[1];
    const l = all.get(key) ?? all.set(key, []).get(key); for (let k = 0; k < 3; k++) { const v = I[t + k] * 3; l.push(P[v], P[v + 1], P[v + 2]); }
  }
  return [...all.values()].filter(l => l.length >= 36); // four cards at least: a stray leaf is no plant
}

const longest = ({ half, foot, top }) => Math.max(half[0] * 2, half[1] * 2, top - foot);
/** The outline of a plant in plan, six places [x, z, top, foot] on it. */
const roundOf = ({ middle, u, half, foot, top }) => [0, 1, 2, 3, 4, 5].map(i => {
  const x = Math.cos(i * Math.PI / 3) * half[0], z = Math.sin(i * Math.PI / 3) * half[1];
  return [middle[0] + x * u[0] - z * u[1], middle[1] + x * u[1] + z * u[0], top, foot];
});
/**
 * Low blocks for the plants that are too small for a dome at a level, { P, N, I, group, bare } each: a bed of flowers is wide though each of its plants
 * is not, and it would lose its colour all at once. Plants of one look that stand in one square of the ground are a block round them, as high as they
 * are, where they cover enough of it; one that stands alone is a pixel and goes. `bare`: the share of the ground that shows between them.
 */
export function beds(plants, level) {
  const squares = new Map(), out = [];
  for (const p of plants) {
    if (longest(p.extent) >= LEAST[level]) continue;
    const key = [p.group, ...p.extent.middle.map(v => Math.floor(v / BED[level]))].join(); squares.set(key, [...(squares.get(key) ?? []), p]);
  }
  for (const list of squares.values()) {
    const at = list.flatMap(p => roundOf(p.extent)), ring = hull(at.map(([x, z], i) => [x, z, i])).map(q => at[q[2]]), n = ring.length;
    const wide = ring.reduce((s, [x, z], i) => s + (x * ring[(i + 1) % n][1] - z * ring[(i + 1) % n][0]) / 2, 0);
    const covered = list.reduce((s, { extent: e }) => s + Math.PI * e.half[0] * e.half[1], 0); if (list.length < 3 || covered < CLOSE * wide) continue;
    const mid = [0, 1].map(k => ring.reduce((s, p) => s + p[k] / n, 0)), far = ({ extent: { middle: [x, z] } }) => Math.hypot(x - mid[0], z - mid[1]);
    const centre = list.reduce((a, b) => (far(b) < far(a) ? b : a)), P = [mid[0], centre.extent.top + OVER[level], mid[1]], N = [0, 1, 0], I = [];
    for (const [x, z, top] of ring) { P.push(x, top + OVER[level], z); N.push(0, 1, 0); }
    for (const [x, z, top, foot] of ring) {
      const l = Math.hypot(x - mid[0], z - mid[1]) || 1, way = [(x - mid[0]) / l * (1 - UP), UP, (z - mid[1]) / l * (1 - UP)], size = Math.hypot(...way);
      for (const y of [top + OVER[level], foot]) { P.push(x, y, z); N.push(...way.map(v => v / size)); }
    }
    for (let i = 0; i < n; i++) {
      const k = (i + 1) % n, a = n + 1 + i * 2, b = n + 1 + k * 2; I.push(0, k + 1, i + 1, a, b, a + 1, b, b + 1, a + 1); // the top, and one side of two
    }
    out.push({ P, N, I, group: list[0].group, under: list[0].under, bare: Math.max(0, 1 - AIR * covered / wide) });
  }
  return out;
}

/**
 * The domes of some plants { extent, group, under } and the blocks of their beds as one mesh, with the normals `N` of its vertices. `drawn(group)` is the
 * tone of a plant, `under` that of the ground it stands on, or null.
 */
export function planted(plants, drawn, level) {
  const out = { P: [], A: [], T: [], G: [], I: [], N: [] };
  const domes = plants.flatMap(({ extent, group }) => { const d = dome(extent, level); return d ? [{ ...d, group }] : []; });
  for (const { group, under, bare = 0, ...d } of [...domes, ...beds(plants, level)]) {
    const first = out.G.length, tone = drawn(group).map((v, k) => v + ((under?.[k] ?? v) - v) * bare);
    for (const v of d.P) out.P.push(v); for (const n of d.N) out.N.push(n); for (const i of d.I) out.I.push(first + i);
    for (let i = 0; i < d.P.length / 3; i++) { out.A.push(...tone); out.T.push(0, 0); out.G.push(group); }
  }
  return { ...out, P: Float32Array.from(out.P) };
}
