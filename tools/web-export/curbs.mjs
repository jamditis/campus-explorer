// Pure geometry of the curbs for level_curbs.mjs and curb_check.mjs: what is a curb's top, its two long edges and its ends,
// and the ground beside them. Model frame: x east, y north, z up, metres. No dependencies but pave.mjs; unit-tested.
import { Places } from './cells.mjs';
import { DEPTH, FLUSH, upness } from './pave.mjs';

// the scripted builds' curbs (blender/scripted/ground.py `curbs`), by their material: --join merges one material of an area
// into one mesh, so the mesh's name does not say it
export const CURB = /(^|_)curb_(concrete|stone)$/;
// iron covers, grates and plates in the ground (details.py `cover`)
export const COVER = /^SW_metal_cover_[0-9a-f]{6}$/;
export const WIDTH = 0.15; // of a curb (ground.py CURB_W)

const place = (id, p) => id.id(Math.round(p[0] * 500), Math.round(p[1] * 500), Math.round(p[2] * 500));

/** The connected parts of a triangle list, as lists of triangles ([a, b, c] of points); corners within 2 mm are one. */
export function parts(tris) {
  const id = new Places(tris.length), up = [];
  const find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  const at = p => { const i = place(id, p); if (i === up.length) up.push(i); return i; };
  const first = tris.map(([a, b, c]) => { const i = at(a), j = at(b), k = at(c); up[find(j)] = find(i); up[find(k)] = find(i); return i; });
  const out = new Map();
  tris.forEach((t, n) => { const r = find(first[n]), l = out.get(r); if (l) l.push(t); else out.set(r, [t]); });
  return [...out.values()];
}

/** The rim of a curb's top: the edges that one near-level triangle uses, as { a, b, n }: `n` the unit vector in plan that
 * points away from the top. */
export function rim(tris) {
  const edges = new Map(), id = new Places();
  for (const t of tris) {
    if (upness(...t) < 0.8) continue;
    const s = (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]);
    if (Math.abs(s) < 1e-7) continue;
    for (let i = 0; i < 3; i++) {
      const a = t[i], b = t[(i + 1) % 3], c = t[(i + 2) % 3], ka = place(id, a), kb = place(id, b), k = ka < kb ? ka * 2 ** 26 + kb : kb * 2 ** 26 + ka;
      if (ka === kb) continue;
      if (edges.has(k)) edges.set(k, null); else edges.set(k, { a, b, c });
    }
  }
  const out = [];
  for (const e of edges.values()) {
    if (!e) continue;
    const { a, b, c } = e, l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1e-4) continue;
    let n = [(b[1] - a[1]) / l, (a[0] - b[0]) / l];
    if (n[0] * (c[0] - a[0]) + n[1] * (c[1] - a[1]) > 0) n = [-n[0], -n[1]];
    out.push({ a, b, n, l });
  }
  return out;
}

/** Points along edge a, b, `step` apart, as [point, share of the length in metres]. */
export function along(a, b, step) {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(l / step));
  return Array.from({ length: n }, (_, i) => { const t = (i + 0.5) / n; return [[0, 1, 2].map(k => a[k] + (b[k] - a[k]) * t), l / n]; });
}

/** The plane z = p + q x + r y closest to points [x, y, z] (about their mean), as [mean x, mean y, height there, q, r]; level
 * where the points do not span a plane. */
export function plane(pts) {
  const n = pts.length, m = [0, 1, 2].map(k => pts.reduce((s, p) => s + p[k], 0) / n);
  let xx = 0, xy = 0, yy = 0, xz = 0, yz = 0;
  for (const p of pts) { const x = p[0] - m[0], y = p[1] - m[1], z = p[2] - m[2]; xx += x * x; xy += x * y; yy += y * y; xz += x * z; yz += y * z; }
  const d = xx * yy - xy * xy;
  return d < 1e-9 ? [...m, 0, 0] : [...m, (xz * yy - yz * xy) / d, (yz * xx - xz * xy) / d];
}

// --- the ground behind a curb comes up to its top (level_curbs.mjs) ---
export const LIP = 0.008; // metres: the ground ends this far under the curb's top, so the two do not flicker
export const OVER = 0.05; // metres: paving that reaches this far past a curb's road edge still belongs behind it
export const LEVEL = 1.5, EASE = 9; // metres from the curb: the ground is up in full to LEVEL and as it was from EASE on (13 cm over 7.5 m: a walk away from the road gets less than 2 % steeper)
export const JOIN = { level: 0, ease: 2 }; // where a road sheet's rim lies over the next sheet, that one comes up to it over 2 m
export const RAMP = 2.5; // metres (13 cm at 1 in 12 at the steepest, as a ramp may be: UNVERIFIED for each place) over which curb and ground come down to an open end, an open road edge or a door
const smooth = t => { const u = Math.min(1, Math.max(0, t)); return u * u * (3 - 2 * u); };

/** Things found by plan position, on a grid: a Map of rows, each a Map of cells, for small whole numbers are the keys that a Map finds fastest. */
export class Near {
  constructor(cell) { this.cell = cell; this.rows = new Map(); this.n = 0; }
  add(x, y, v) {
    const i = Math.floor(x / this.cell), j = Math.floor(y / this.cell);
    let row = this.rows.get(i); if (!row) this.rows.set(i, row = new Map());
    const l = row.get(j), e = [x, y, v];
    if (l) l.push(e); else row.set(j, [e]);
    this.n++;
  }
  /** Calls `tell(distance, [x, y, value])` for what lies within r of (x, y). */
  each(x, y, r, tell) {
    const c = this.cell, rr = r * r * 1.000001, i1 = Math.floor((x + r) / c), j0 = Math.floor((y - r) / c), j1 = Math.floor((y + r) / c);
    for (let i = Math.floor((x - r) / c); i <= i1; i++) {
      const row = this.rows.get(i); if (!row) continue;
      for (let j = j0; j <= j1; j++) {
        const l = row.get(j); if (!l) continue;
        for (let k = 0; k < l.length; k++) {
          const e = l[k], u = e[0] - x, v = e[1] - y;
          if (u * u + v * v > rr) continue; // a little over r, for the exact length is slower to take
          const d = Math.hypot(u, v);
          if (d <= r) tell(d, e);
        }
      }
    }
  }
  /** [distance, x, y, value] of what lies within r of (x, y). */
  within(x, y, r) { const out = []; this.each(x, y, r, (d, e) => { out.push([d, e[0], e[1], e[2]]); }); return out; }
  /** The least distance to (x, y), up to r (r when nothing is nearer). */
  least(x, y, r, test = () => true) {
    let best = r;
    this.each(x, y, r, (d, e) => { if (d < best && test(e[2])) best = d; });
    return best;
  }
}

/** How much of its height a curb keeps, 0 to 1, `d` metres from an open end. */
export const keeps = d => smooth(d / RAMP);

/** How far the ground at (x, y, z) goes up. `curbs`: a Near of { n: unit vector to the road, z: the ground there, up: how far
 * it goes up }, at the curb's road edge; `held`: a Near of heights that must stay (open road edges, stairs, doors). Ground on the
 * road's side of a curb does not move. `sheet`: only sources of that sheet count (the rims of road sheets). */
export function lift(curbs, held, x, y, z, { level = LEVEL, ease = EASE, sheet } = {}) {
  let sum = 0, weight = 0, first = ease;
  curbs.each(x, y, ease, (d, [a, b, c]) => {
    if (sheet !== c.sheet || (x - a) * c.n[0] + (y - b) * c.n[1] > OVER || Math.abs(z - c.z) > 0.3 + 0.25 * d) return;
    const w = 1 / (d + 0.02) ** 4;
    sum += w * c.up; weight += w;
    if (d < first) first = d;
  });
  if (!weight) return 0;
  return sum / weight * (1 - smooth((first - level) / (ease - level))) * smooth(held.least(x, y, RAMP, h => Math.abs(h - z) < 0.5) / RAMP);
}

/** How far the ground at (x, y, z) can go up under things with a top of their own, such as a platform: to pave.DEPTH under the
 * lowest top over it, up to 1 m over it, and not at all where it is flush with one (pave.FLUSH); Infinity where there is none. `tops`: a TopIndex. The ground is cut at a platform's
 * outline, so a point 2 cm beside one counts as under it. */
export function room(tops, x, y, z) {
  let best = Infinity;
  for (const u of [0, -0.02, 0.02]) for (const v of [0, -0.02, 0.02])
    for (const [h] of tops.all(x + u, y + v)) if (h > z - FLUSH && h < z + 1) best = Math.min(best, Math.max(0, h - DEPTH - z));
  return best;
}

/** The heights that lay a flat plate on the ground: points [x, y, z] of a plate (its top level, its sides down from it) and
 * the ground under them (null: none) give each point's rise, so that the top follows the ground's slope `over` above it. */
export function lay(pts, under, over = 0.004) {
  const top = Math.max(...pts.map(p => p[2])), at = pts.map((p, i) => [p[0], p[1], under[i]]).filter(p => p[2] !== null);
  if (at.length < 3) return null;
  const [x, y, z, q, r] = plane(at), h = (a, b) => z + q * (a - x) + r * (b - y);
  const most = Math.min(0.02, Math.max(...at.map(p => p[2] - h(p[0], p[1])))); // a hump in the ground, not another surface
  return pts.map(p => h(p[0], p[1]) + most + over - top);
}
