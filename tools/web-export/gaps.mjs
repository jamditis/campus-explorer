// Narrow gaps between two road surfaces (road_gaps.mjs), or between ground and what it should reach (ground_seams.mjs). Pure, model frame (x east, y north, z up), unit tested in
// tests/gaps.test.mjs.
import { Places } from './cells.mjs';

/** metres: a gap this narrow is a fault between two sources' asphalt; a real verge or median is wider. UNVERIFIED: a choice */
export const WIDE = 0.6;
export const LEVEL = 0.15; // metres: the two surfaces' heights at a gap agree within this, or it is a step, not a gap
const ALONG = 0.1, ACROSS = 0.05; // metres between two looks across a gap, and between two points of one look
const HAIR = 0.004; // metres: the first point of a look, so a slit as thin as this counts
const LAP = 0.05, UNDER = 0.008; // metres the fill runs on under each surface, and how far under it
const FLUSH = 0.003; // metres: a straight fill that rises this little in its laps still lies under both (UNDER)
const SPECK = 0.4; // metres: the shortest gap worth filling

/** The edges [a, b] that only one triangle has, with the surface on their left. Points at one place (to `weld` metres) count as one. */
export function openEdges(P, ix, weld = 0.005) {
  const at = new Places(P.length), id = Int32Array.from(P, ([x, y, z]) => at.id(Math.round(x / weld), Math.round(y / weld), Math.round(z / weld)));
  const seen = new Map();
  for (let t = 0; t < ix.length; t += 3) {
    const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
    const left = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0; // else it is wound the other way
    for (let k = 0; k < 3; k++) {
      let i = ix[t + k], j = ix[t + (k + 1) % 3];
      if (!left) [i, j] = [j, i];
      if (id[i] === id[j]) continue;
      const key = id[i] < id[j] ? id[i] * at.size + id[j] : id[j] * at.size + id[i];
      seen.set(key, seen.has(key) ? null : [P[i], P[j]]);
    }
  }
  return [...seen.values()].filter(Boolean);
}

/**
 * Quads [p, q, r, s], facing up, over the gaps between the surfaces in `top` (pave.mjs TopIndex): from every open edge
 * straight across to the next surface. `blocked(x, y, z)`: something else stands there (a curb, a bank).
 * `meets(x, y, z)`: the height at which the fill from an edge at height z ends there, null where the gap goes on, false
 * where nothing may be laid; without it, another surface at the edge's own height (LEVEL). `least` and `speck`: the narrowest
 * and the shortest gap.
 */
export function gapQuads(edges, top, blocked = () => false, { meets = level(top), least = HAIR, speck = SPECK } = {}) {
  const out = [], done = covers();
  const lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  for (const [a, b] of edges) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1e-6) continue;
    const out2 = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l]; // away from the surface
    const look = t => {
      const p = lerp(a, b, t), pts = [];
      for (let d = least; d <= WIDE + ACROSS; d = d === least ? ACROSS / 2 : d + ACROSS) {
        const x = p[0] + out2[0] * d, y = p[1] + out2[1] * d, z = meets(x, y, p[2]);
        if (z !== null) {
          if (!pts.length || z === false) return null; // another surface joins here, or a step
          if (pts.some(q => blocked(...q, p[2]))) return null;
          let lo = pts.length > 1 ? d - ACROSS : least, hi = d; // back to where the other surface starts
          for (let i = 0; i < 5; i++) { const m = (lo + hi) / 2; if (meets(p[0] + out2[0] * m, p[1] + out2[1] * m, p[2]) === null) lo = m; else hi = m; }
          const at = (s, h) => [p[0] + out2[0] * s, p[1] + out2[1] * s, h - UNDER];
          return { line: [at(-LAP, p[2]), at(0, p[2]), at(hi, z), at(hi + LAP, z)], rise: Math.abs(z - p[2]) * LAP / (hi + 2 * LAP), mid: at(hi / 2, z) };
        }
        pts.push([x, y]);
      }
      return null;
    };
    const n = Math.max(1, Math.ceil(l / ALONG));
    let last = look(1e-3 / l);
    for (let i = 1; i <= n; i++) {
      const next = look(i === n ? 1 - 1e-3 / l : i / n);
      if (last && next) {
        // the edge across the gap looks back at the same place: only the first of the two fills it
        if (!(done.has(last.mid, out2) && done.has(next.mid, out2))) {
          const [p, q] = [last.line, next.line], cuts = Math.max(last.rise, next.rise) > FLUSH ? [0, 1, 2, 3] : [0, 3]; // level in the laps where the two differ
          done.add([p[0], p[3], q[3], q[0]], out2);
          for (let c = 1; c < cuts.length; c++) out.push([p[cuts[c - 1]], p[cuts[c]], q[cuts[c]], q[cuts[c - 1]]]);
        }
      }
      last = next;
    }
  }
  return long(out, speck);
}

const level = top => (x, y, z) => { const h = top.top(x, y); return h === null || Math.abs(h - z) <= LEVEL ? h : false; };

export const STEP = 1; // metres: ground this much higher or lower is met with a slope; past it the fill stays level
/**
 * `meets` for ground that stops short of what stands beside it. `ground(x, y)`: every height of the campus ground there;
 * `built(x, y)`: whether anything built lies there, at any height. The gap goes on where there is neither.
 */
export const reaches = (ground, built) => (x, y, z) => {
  const h = ground(x, y);
  if (!h.length) return built(x, y) ? z : null;
  const near = h.reduce((a, b) => Math.abs(b - z) < Math.abs(a - z) ? b : a);
  return Math.abs(near - z) <= STEP ? near : z;
};

const BY_IT = 0.02, TIP = 0.005, THIN = 0.003, BRIEF = 0.1, SAG = 0.002; // metres: how far from an edge a neighbour's corner belongs to it, and is the edge's own end; the narrowest and the shortest crack closed (choices: UNVERIFIED); how far under the ground its strip lies
/**
 * Strips [a, b, c, d] (facing up) under the cracks where a corner of one sheet lies up to BY_IT beside an edge of another, and not on it:
 * the two sheets do not share that corner, and the sky shows between. `edges`: open edges with the surface on their left;
 * `covered(x, y, z)`: whether ground lies there, about as high. Where no other sheet's edge runs along, the ground simply ends, and no strip lies there.
 */
export function cracks(edges, covered) {
  const cell = 0.5, at = new Map(), out = [], key = (x, y) => Math.floor(x / cell) * 1e6 + Math.floor(y / cell);
  for (const p of edges.flat()) { const k = key(p[0], p[1]); at.has(k) ? at.get(k).push(p) : at.set(k, [p]); }
  const along = new Map(); // the cells that each edge runs through
  for (const e of edges) {
    const [a, b] = e, n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / cell * 2) || 1, seen = new Set();
    for (let i = 0; i <= n; i++) seen.add(key(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n));
    for (const k of seen) along.has(k) ? along.get(k).push(e) : along.set(k, [e]);
  }
  /** Whether an edge other than `own` runs past `p`, as near as a crack is wide. */
  const met = (own, p) => {
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const e of along.get(key(p[0] + i * cell / 2, p[1] + j * cell / 2)) ?? []) {
      if (e === own) continue;
      const [a, b] = e, w = [b[0] - a[0], b[1] - a[1]], t = Math.min(1, Math.max(0, ((p[0] - a[0]) * w[0] + (p[1] - a[1]) * w[1]) / (w[0] ** 2 + w[1] ** 2 || 1)));
      if (Math.hypot(a[0] + w[0] * t - p[0], a[1] + w[1] * t - p[1]) <= BY_IT + TIP && Math.abs(a[2] + (b[2] - a[2]) * t - p[2]) <= LEVEL) return true;
    }
    return false;
  };
  for (const edge of edges) {
    const [a, b] = edge, l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < BRIEF) continue;
    const n = Math.ceil(l / cell * 2), cells = new Set(), beside = new Map();
    const u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], out2 = [u[1], -u[0]], on = s => a.map((v, k) => v + (b[k] - v) * s / l), off = (p, d, z = p[2]) => [p[0] + out2[0] * d, p[1] + out2[1] * d, z - SAG];
    for (let i = 0; i <= n; i++) for (const x of [-BY_IT, BY_IT]) for (const y of [-BY_IT, BY_IT]) cells.add(key(a[0] + (b[0] - a[0]) * i / n + x, a[1] + (b[1] - a[1]) * i / n + y));
    for (const c of cells) for (const p of at.get(c) ?? []) {
      const x = p[0] - a[0], y = p[1] - a[1], s = x * u[0] + y * u[1], d = x * out2[0] + y * out2[1];
      if (d < THIN || d > BY_IT || s < 0 || s > l) continue;
      const e = on(s); if (Math.abs(p[2] - e[2]) > LEVEL / 2 || covered(...off(e, d / 2), e[2])) continue;
      const k = Math.round(s / TIP); if (!(beside.get(k)?.d >= d)) beside.set(k, { s, d, z: p[2] });
    }
    if (!beside.size) continue;
    const near = []; // corners less than BRIEF apart count as one: as far out as the farthest, as low as the lowest
    for (const p of [...beside.values()].sort((p, q) => p.s - q.s)) { const o = near.at(-1); if (o && p.s - o.from < BRIEF) { o.d = Math.max(o.d, p.d); o.z = Math.min(o.z, p.z); o.s = p.s; } else near.push({ ...p, from: p.s }); }
    const line = near.flatMap(({ from, s, d, z }) => s - from > TIP ? [{ s: from, d, z }, { s, d, z }] : [{ s, d, z }]);
    if (line[0].s > TIP) line.unshift({ s: 0, d: 0, z: a[2] });
    if (line.at(-1).s < l - TIP) line.push({ s: l, d: 0, z: b[2] });
    for (let i = 1; i < line.length; i++) line[i].bare = !met(edge, on((line[i - 1].s + line[i].s) / 2)); // no sheet beside it since the corner before
    for (let i = 1; i < line.length - 1;) { // a corner that the strip between its neighbours covers needs none of its own
      const [p, c, q] = line.slice(i - 1, i + 2), t = (c.s - p.s) / (q.s - p.s || 1), d = p.d + (q.d - p.d) * t, z = p.z + (q.z - p.z) * t;
      if (c.bare === q.bare && d >= c.d - TIP / 2 && d <= c.d + TIP && Math.abs(z - c.z) < SAG) line.splice(i, 1); else i++;
    }
    for (let i = 1; i < line.length; i++) {
      if (line[i].bare) continue;
      const [p, q] = [line[i - 1], line[i]].map(({ s, d, z }) => { const e = on(s); return [off(e, -TIP), off(e, d + TIP, z)]; });
      out.push([p[0], p[1], q[1], q[0]]);
    }
  }
  return out;
}

const BESIDE = 0.03, DEEP = 0.05; // metres in plan between two edges that face each other, and how far a lip goes under the lower one
/**
 * Lips [a, b, c, d], facing away from the surface, down from the parts of open edges that face another one lower by more than `least`
 * metres: two sheets of one surface that meet in plan and not in height show what is behind them through the step.
 */
export function lips(edges, least = 0.01) {
  const cell = 4, at = new Map(), out = [], line = ([a, b]) => [b[0] - a[0], b[1] - a[1]];
  const cells = ([a, b], f) => {
    for (let x = Math.floor((Math.min(a[0], b[0]) - BESIDE) / cell); x <= Math.floor((Math.max(a[0], b[0]) + BESIDE) / cell); x++)
      for (let y = Math.floor((Math.min(a[1], b[1]) - BESIDE) / cell); y <= Math.floor((Math.max(a[1], b[1]) + BESIDE) / cell); y++) f(`${x} ${y}`);
  };
  for (const e of edges) cells(e, k => at.has(k) ? at.get(k).push(e) : at.set(k, [e]));
  for (const e of edges) {
    const [a, b] = e, l = Math.hypot(...line(e)), beside = new Set();
    if (l < 1e-3) continue;
    const u = line(e).map(v => v / l), parts = [];
    cells(e, k => { for (const o of at.get(k) ?? []) if (o !== e) beside.add(o); });
    for (const o of beside) {
      const w = line(o), m = Math.hypot(...w);
      if (m < 1e-3 || u[0] * w[0] + u[1] * w[1] > -0.9 * m) continue; // it does not face this one
      // both ends of o as metres along e and beside it: between `from` and `to` the two face each other
      const [p, q] = [o[1], o[0]].map(c => ({ s: (c[0] - a[0]) * u[0] + (c[1] - a[1]) * u[1], d: (c[0] - a[0]) * u[1] - (c[1] - a[1]) * u[0], z: c[2] })), k = (q.d - p.d) / (q.s - p.s);
      let from = Math.max(0, p.s), to = Math.min(l, q.s);
      if (Math.abs(k) > 1e-9) { const [x, y] = [-BESIDE, BESIDE].map(d => p.s + (d - p.d) / k).sort((x, y) => x - y); from = Math.max(from, x); to = Math.min(to, y); } else if (Math.abs(p.d) > BESIDE) continue;
      if (to - from < 0.01) continue;
      const [c, d] = [from, to].map(s => { const t = a.map((v, i) => v + (b[i] - v) * s / l); return { t, drop: t[2] - (p.z + (q.z - p.z) * (s - p.s) / (q.s - p.s)) }; });
      if (Math.max(c.drop, d.drop) <= least) continue;
      const foot = ({ t, drop }) => [t[0], t[1], t[2] - Math.max(0, drop) - DEEP];
      parts.push([from, [c.t, foot(c), foot(d), d.t]]);
    }
    out.push(...parts.sort(([x], [y]) => x - y).map(([, q]) => q));
  }
  return out;
}

const OFF = 0.02; // metres beside an edge where what lies lower is looked for; a lower step is not seen
const BY = [OFF, 0.07, 0.12]; // and further out while nothing lies there: a wall may start a little off
/**
 * Faces [a, b, c, d] down from the edges [a, b] of lying ground (on their left) that end over something lower with nothing upright between the two:
 * a visitor beside it looks in under the ground. `under(x, y, z)`: the height of what lies there below z, null where something reaches z or
 * lies too low, undefined where nothing lies at all; `shut(p, q)`: whether something stands between p, beside the edge, and q, a metre in under the ground.
 */
export function risers(edges, under, shut) {
  const out = [];
  for (const [a, b] of edges) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(l / (2 * ALONG))), u = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l], end = Math.min(0.5, 1e-3 / l);
    /** The face's line down at share t of the edge, or null where nothing is open. */
    const line = t => {
      const m = a.map((v, k) => v + (b[k] - v) * t);
      let low;
      for (const d of BY) if ((low = under(m[0] + u[0] * d, m[1] + u[1] * d, m[2])) !== undefined) break;
      if (low === null || low === undefined || m[2] - low < OFF) return null;
      const [p, q] = [OFF, -1].map(d => [m[0] + u[0] * d, m[1] + u[1] * d, (m[2] + low) / 2]);
      return shut(p, q) ? null : [m, [m[0], m[1], low - DEEP]];
    };
    let t = end, last = line(t);
    for (let i = 1; i <= n; i++) {
      const to = i === n ? 1 - end : i / n, next = line(to);
      let [from, till] = [last, next];
      if (!last !== !next) { // the face starts or ends between the two
        let open = last ? t : to, no = last ? to : t, edge = last ?? next;
        while (Math.abs(open - no) * l > 0.01) { const m = (open + no) / 2, at = line(m); if (at) { open = m; edge = at; } else no = m; }
        if (last) till = edge; else from = edge;
      }
      if (from && till && from !== till) out.push([from[0], from[1], till[1], till[0]]);
      t = to; last = next;
    }
  }
  return out;
}

export const EYE = 1.65; // metres: a visitor's eye over the ground
const BACK = 3, TURNS = [-0.6, -0.3, 0, 0.3, 0.6]; // metres from a gap; the looks from each side, in radians
/** The looks { from, dir } of a visitor into an open place at (x, y, z), from both sides of it across (nx, ny); `dir` ends at the place. */
export function looks(x, y, z, nx, ny) {
  return [1, -1].flatMap(side => TURNS.map(t => {
    const u = [side * (nx * Math.cos(t) - ny * Math.sin(t)), side * (nx * Math.sin(t) + ny * Math.cos(t))];
    return { from: [x + u[0] * BACK, y + u[1] * BACK, z + EYE], dir: [-u[0] * BACK, -u[1] * BACK, -EYE] };
  }));
}
/** Where along a look (1: at the open place) triangle a, b, c stands in it; null where it does not. */
export function meetsLook({ from, dir }, a, b, c) {
  const e = b.map((v, k) => v - a[k]), f = c.map((v, k) => v - a[k]), s = from.map((v, k) => v - a[k]);
  const cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
  const h = cross(dir, f), d = dot(e, h);
  if (Math.abs(d) < 1e-12) return null;
  const u = dot(s, h) / d, q = cross(s, e), v = dot(dir, q) / d, t = dot(f, q) / d;
  return u >= 0 && v >= 0 && u + v <= 1 && t > 1e-6 ? t : null;
}

/** The fills so far: whether one laid from the other side (its look the opposite way) covers a point, at its height: a cellar's floor fills nothing at the top of its stairs. */
function covers() {
  const cell = 0.5, at = new Map(), k = (x, y) => `${Math.floor(x / cell)} ${Math.floor(y / cell)}`;
  return {
    add(q, look) {
      const xs = q.map(p => p[0]), ys = q.map(p => p[1]), seen = new Set();
      for (const x of [Math.min(...xs), (Math.min(...xs) + Math.max(...xs)) / 2, Math.max(...xs)]) for (const y of [Math.min(...ys), (Math.min(...ys) + Math.max(...ys)) / 2, Math.max(...ys)]) seen.add(k(x, y));
      for (const s of seen) at.has(s) ? at.get(s).push([q, look]) : at.set(s, [[q, look]]);
    },
    has: ([x, y, z], look) => (at.get(k(x, y)) ?? []).some(([q, l]) => l[0] * look[0] + l[1] * look[1] < 0 && q.some(p => z < p[2] + LEVEL) && q.some(p => z > p[2] - LEVEL) && q.every((a, i) => {
      const b = q[(i + 1) % 4], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
      return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -2e-3 * d; // on its edge counts as in it
    })),
  };
}

/** The quads of gaps at least `speck` long: groups of quads whose middles lie within two steps of each other. */
function long(quads, speck) {
  const mid = quads.map(q => [0, 1].map(k => q.reduce((s, p) => s + p[k], 0) / 4)), cell = 0.3, at = new Map();
  mid.forEach(([x, y], i) => { const k = `${Math.floor(x / cell)} ${Math.floor(y / cell)}`; at.has(k) ? at.get(k).push(i) : at.set(k, [i]); });
  const seen = new Uint8Array(quads.length), out = [];
  for (let s = 0; s < quads.length; s++) {
    if (seen[s]) continue;
    const group = [s]; seen[s] = 1;
    for (let g = 0; g < group.length; g++) {
      const [x, y] = mid[group[g]].map(v => Math.floor(v / cell));
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const o of at.get(`${x + i} ${y + j}`) ?? []) if (!seen[o]) { seen[o] = 1; group.push(o); }
    }
    const xs = group.map(i => mid[i][0]), ys = group.map(i => mid[i][1]);
    if (Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) > speck - ALONG - 1e-9) out.push(...group.map(i => quads[i]));
  }
  return out;
}

const BEND = 0.002; // metres a joined piece may lie off the pieces it is made of
/** Pieces that follow each other in one plane as one piece. */
export function joined(quads) {
  const out = [], ends = new Map(), key = (a, b) => `${a.map(v => v.toFixed(5))} ${b.map(v => v.toFixed(5))}`;
  const straight = (a, b, c) => {
    const l = Math.hypot(...c.map((v, k) => v - a[k])), t = l && b.reduce((s, v, k) => s + (v - a[k]) * (c[k] - a[k]), 0) / l ** 2;
    return Math.hypot(...b.map((v, k) => v - a[k] - t * (c[k] - a[k]))) < BEND;
  };
  for (const q of quads) {
    const k = key(q[0], q[1]), last = ends.get(k);
    if (last && last.mids.every(([m, n]) => straight(last.q[0], m, q[3]) && straight(last.q[1], n, q[2])) && straight(last.q[0], q[0], q[3]) && straight(last.q[1], q[1], q[2])) {
      last.mids.push([q[0], q[1]]); last.q[2] = q[2]; last.q[3] = q[3]; ends.delete(k); ends.set(key(q[3], q[2]), last);
      continue;
    }
    const end = { q: [...q], mids: [] }; out.push(end.q); ends.set(key(q[3], q[2]), end);
  }
  return out;
}
