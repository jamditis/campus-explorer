// The shapes of the detail levels of a square (levels.mjs): surfaces welded by place, cut at the lines between the cells,
// sorted into sheets, solids and rods, and given new normals (level_simplify.mjs takes their triangles down in between). Pure.
// Places are in metres from the middle of the square, y up, z to the south.
//
// A mesh here is { P, A, T, G, I }: places, tones (level_look.mjs `drawn`) and picture places of its vertices, the group
// (an index into the caller's list of looks) of each vertex, and the triangles. All places lie on one grid of GRID metres,
// the same one for every square, so two meshes that touch have the same numbers there.
export const GRID = 0.005, HALF = 80; // metres: the step of the grid; half the side of a square
// a piece whose surface, both sides, is less than this many times the face of its box, of triangles this many times as long as wide, is a lattice
const AIRY = 1.5, SLIM = 4;
const WHOLE = 12; // metres: a solid no wider than this belongs to one cell whole

/** Numbers for places: `of(x, y, z, group)` gives each set of four whole numbers an index, in the order they come; `fresh` says whether the last was new. */
export class Places {
  constructor(n = 1024) { this.n = 0; this.keys = []; this.fresh = false; this.make(1 << Math.ceil(Math.log2(Math.max(16, n * 2)))); }
  make(size) { this.table = new Int32Array(size).fill(-1); }
  slot(a, b, c, d) {
    let h = Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791) ^ Math.imul(d, -1640531535);
    h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); return (h ^ (h >>> 13)) & (this.table.length - 1);
  }
  find(a, b, c, d) {
    const { table, keys } = this;
    for (let i = this.slot(a, b, c, d); ; i = (i + 1) & (table.length - 1)) {
      const o = table[i] * 4;
      if (o < 0 || (keys[o] === a && keys[o + 1] === b && keys[o + 2] === c && keys[o + 3] === d)) return i;
    }
  }
  grow() {
    this.make(this.table.length * 4); const k = this.keys;
    for (let j = 0; j < this.n; j++) this.table[this.find(k[j * 4], k[j * 4 + 1], k[j * 4 + 2], k[j * 4 + 3])] = j;
  }
  of(a, b, c, d = 0) {
    if (this.n * 2 >= this.table.length) this.grow();
    const i = this.find(a, b, c, d); this.fresh = this.table[i] < 0;
    if (this.fresh) { this.table[i] = this.n++; this.keys.push(a, b, c, d); }
    return this.table[i];
  }
  /** The index of a place that is known, or -1. */
  known(a, b, c, d = 0) { return this.table[this.find(a, b, c, d)]; }
}

const all = (X, Y) => { const Z = new X.constructor(X.length + Y.length); Z.set(X); Z.set(Y, X.length); return Z; }; // one array behind the other
const at = (m, x, y, z, k) => m[k] * x + m[4 + k] * y + m[8 + k] * z + m[12 + k];
const mirrored = m => m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]) < 0;
export const grid = v => Math.round(v / GRID); // the step of the grid that a coordinate lies on
/** Whether a coordinate lies on a line between two cells, or on the outer line of the square. */
const onLine = v => { const a = Math.abs(v); return a < GRID / 2 || Math.abs(a - HALF) < GRID / 2; };
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };

/**
 * One mesh of some parts of tiles, welded where they have the same place and the same group. A part is
 * { P, I, T, m, group, tone, tones }: its own places and triangles, picture places or null, its matrix to the world, and
 * one tone for all of it or one for each vertex. `rooms` (four numbers a vertex, window-math.js) keeps the glass of two rooms apart. `middle` is the
 * middle of the square in the world.
 */
export function joined(parts, middle) {
  const places = new Places(parts.reduce((s, p) => s + p.P.length / 3, 0)), P = [], A = [], T = [], G = [], R = [], I = [];
  for (const { P: own, I: tri, T: uv, m, group, tone, tones, rooms } of parts) {
    const to = new Int32Array(own.length / 3).fill(-1), turn = mirrored(m);
    const vertex = v => {
      if (to[v] >= 0) return to[v];
      const q = [0, 1, 2].map(k => grid(at(m, own[v * 3], own[v * 3 + 1], own[v * 3 + 2], k) - middle[k]));
      const j = places.of(q[0], q[1], q[2], rooms ? group + 1024 * (rooms[v * 4] + 256 * rooms[v * 4 + 1]) : group);
      if (places.fresh) {
        P.push(q[0] * GRID, q[1] * GRID, q[2] * GRID); G.push(group);
        if (tones) A.push(tones[v * 3], tones[v * 3 + 1], tones[v * 3 + 2]); else A.push(tone[0], tone[1], tone[2]);
        T.push(uv ? uv[v * 2] : 0, uv ? uv[v * 2 + 1] : 0); if (rooms) for (let k = 0; k < 4; k++) R.push(rooms[v * 4 + k]);
      }
      return (to[v] = j);
    };
    for (let t = 0; t < tri.length; t += 3) {
      const a = vertex(tri[t]), b = vertex(tri[t + (turn ? 2 : 1)]), c = vertex(tri[t + (turn ? 1 : 2)]);
      if (a !== b && b !== c && a !== c) I.push(a, b, c);
    }
  }
  return { ...meshOf({ P, A, T, G, I: once(I) }), ...(R.length && { R: Uint8Array.from(R) }) };
}
const meshOf = ({ P, A, T, G, I }) => (
  { P: Float32Array.from(P), A: Float32Array.from(A), T: Float32Array.from(T), G: Uint16Array.from(G), I: Uint32Array.from(I) });

/**
 * Cuts a mesh along the plane where the coordinate `axis` (0: x, 2: z) is 0. The two sides have the same vertices there: a new vertex
 * comes from its edge alone, whichever triangle asks and whatever its group is.
 */
export function cutAt(mesh, axis) {
  const { P, A, T, G, I } = mesh, side = v => Math.sign(P[v * 3 + axis]), more = { P: [], A: [], T: [], G: [] }, made = new Map(), n = P.length / 3, out = [];
  const before = (a, b) => { for (let k = 0; k < 3; k++) { const d = P[a * 3 + k] - P[b * 3 + k]; if (d) return d < 0; } return a < b; };
  const between = (u, v) => {
    const [a, b] = before(u, v) ? [u, v] : [v, u], key = a * (n + 1) + b; if (made.has(key)) return made.get(key);
    const f = P[a * 3 + axis] / (P[a * 3 + axis] - P[b * 3 + axis]), mix = (X, w, k) => X[a * w + k] + (X[b * w + k] - X[a * w + k]) * f, j = n + more.G.length;
    for (let k = 0; k < 3; k++) { more.P.push(k === axis ? 0 : grid(mix(P, 3, k)) * GRID); more.A.push(mix(A, 3, k)); }
    more.T.push(mix(T, 2, 0), mix(T, 2, 1)); more.G.push(G[a]); made.set(key, j); return j;
  };
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t], I[t + 1], I[t + 2]], s = v.map(side);
    if (!(s.includes(1) && s.includes(-1))) { out.push(...v); continue; }
    for (const want of [1, -1]) {
      const ring = [];
      for (let k = 0; k < 3; k++) {
        const a = v[k], b = v[(k + 1) % 3], p = s[k], q = s[(k + 1) % 3];
        if (p !== -want) ring.push(a);
        if (p * q < 0) ring.push(between(a, b));
      }
      for (let k = 2; k < ring.length; k++) out.push(ring[0], ring[k - 1], ring[k]);
    }
  }
  return tidied({ P: all(P, more.P), A: all(A, more.A), T: all(T, more.T), G: all(G, more.G), I: Uint32Array.from(out) }, n);
}
/** A cut mesh whose new vertices (from number `n` on) are one where they fell on one step of the grid. Triangles that this left without a surface go. */
function tidied(mesh, n) {
  const { P, G, I } = mesh, at = v => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]], places = new Places();
  const first = [], to = Uint32Array.from(G, (_, v) => v), out = [];
  for (let v = n; v < to.length; v++) {
    const j = places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2]), G[v]); if (places.fresh) first.push(v);
    to[v] = first[j];
  }
  for (let t = 0; t < I.length; t += 3) {
    const v = [to[I[t]], to[I[t + 1]], to[I[t + 2]]]; if (Math.hypot(...normal(...v.map(at))) >= 1e-7) out.push(...v);
  }
  return { ...mesh, I: once(out) };
}
/** Triangles without those that lie on another one of the same corners, whichever way it faces: every surface is drawn from both sides. */
function once(I) {
  const seen = new Places(I.length / 3), out = [];
  for (let t = 0; t < I.length; t += 3) { seen.of(...[I[t], I[t + 1], I[t + 2]].sort((a, b) => a - b)); if (seen.fresh) out.push(I[t], I[t + 1], I[t + 2]); }
  return Uint32Array.from(out);
}
/** A list of numbers that hold together: `find(i)` names the set of i, `join(i, j)` makes one of two. */
export function sets(n) {
  const up = Uint32Array.from({ length: n }, (_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  return { find, join: (i, j) => { up[find(j)] = find(i); } };
}
/** Whether a place in the plane of a triangle lies in it, or on its edge. */
function within(x, a, b, c) {
  const n = normal(a, b, c), all = dot(n, n) * 1.002; let sum = 0;
  for (const [u, v] of [[a, b], [b, c], [c, a]]) sum += Math.abs(dot(normal(u, v, x), n));
  return sum <= all;
}
/**
 * Triangles without the second face of a panel that has two in one plane, front and back (a sign, a skirt under a lawn). The simplifier takes the two for a
 * surface folded flat and eats it from its edge at no cost. Such faces look opposite ways and lie on the same side of an edge they share; a triangle goes
 * where the larger of the two faces covers its middle and the places near its corners.
 */
export function single(mesh) {
  const { P, I } = mesh, nt = I.length / 3, places = new Places(nt), p = v => [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]];
  const at = Uint32Array.from(I, v => places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2])));
  const edges = new Places(I.length), round = [], N = new Float64Array(I.length), area = new Float64Array(nt), flat = sets(nt), folds = [];
  for (let t = 0; t < nt; t++) { const n = normal(p(I[t * 3]), p(I[t * 3 + 1]), p(I[t * 3 + 2])); area[t] = Math.hypot(...n); N.set(unit(n), t * 3); }
  /** How far over the edge from corner i to corner j of a triangle its third corner lies, seen along the normal of the triangle s: over 0 on the left. */
  const left = (s, i, j, k) => {
    const [a, b, c] = [p(I[i]), p(I[j]), p(I[k])], e = b.map((v, q) => v - a[q]), f = c.map((v, q) => v - a[q]), o = s * 3;
    return (e[1] * f[2] - e[2] * f[1]) * N[o] + (e[2] * f[0] - e[0] * f[2]) * N[o + 1] + (e[0] * f[1] - e[1] * f[0]) * N[o + 2];
  };
  for (let k = 0; k < I.length; k++) {
    const t = Math.floor(k / 3), next = t * 3 + (k + 1) % 3, last = t * 3 + (k + 2) % 3, j = edges.of(Math.min(at[k], at[next]), Math.max(at[k], at[next]), 0);
    for (const o of round[j] ??= []) {
      const turn = N[t * 3] * N[o.t * 3] + N[t * 3 + 1] * N[o.t * 3 + 1] + N[t * 3 + 2] * N[o.t * 3 + 2]; if (Math.abs(turn) < 0.9999) continue;
      if (turn > 0) flat.join(o.t, t); else if (left(t, k, next, last) * left(t, k, next, o.last) > 0) folds.push([o.t, t]);
    }
    round[j].push({ t, last });
  }
  const faces = new Map(), sum = new Float64Array(nt), pairs = new Set(), gone = new Set();
  for (const [s, t] of folds) { const [a, b] = [flat.find(s), flat.find(t)]; if (a !== b) { pairs.add(a * nt + b); faces.set(a, []).set(b, []); } }
  if (!pairs.size) return mesh;
  for (let t = 0; t < nt; t++) { const f = flat.find(t); sum[f] += area[t]; faces.get(f)?.push(t); }
  const covered = (t, face) => {
    const c = [0, 1, 2].map(k => p(I[t * 3 + k])), mid = [0, 1, 2].map(k => (c[0][k] + c[1][k] + c[2][k]) / 3);
    const under = x => face.some(f => !gone.has(f) && within(x, p(I[f * 3]), p(I[f * 3 + 1]), p(I[f * 3 + 2])));
    return [mid, ...c.map(v => v.map((x, k) => x + (mid[k] - x) * 0.1))].every(under);
  };
  for (const key of pairs) {
    let [a, b] = [Math.floor(key / nt), key % nt]; if (sum[b] > sum[a] * 1.001) [a, b] = [b, a];
    for (const t of faces.get(b)) if (!gone.has(t) && covered(t, faces.get(a))) gone.add(t);
  }
  return { ...mesh, I: I.filter((_, k) => !gone.has(Math.floor(k / 3))) };
}

/** The cell of a place in the square: qx + 2 qy, qx to the east and qy to the north. */
export const cellAt = (x, z) => (x >= 0 ? 1 : 0) + (z < 0 ? 2 : 0);

/** The triangles of each cell, by their middles: four lists for a mesh that is cut at both lines. */
export function byCell({ P, I }) {
  const out = [[], [], [], []];
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3];
    out[cellAt(P[a] + P[b] + P[c], P[a + 2] + P[b + 2] + P[c + 2])].push(I[t], I[t + 1], I[t + 2]);
  }
  return out.map(l => Uint32Array.from(l));
}

/** Whether a part lies wide and level (ground, paving, a flat roof): there surfaces lie on one another, so it is a sheet. */
export function isSheet({ P, I, m }) {
  let up = 0, all = 0; const lo = [Infinity, Infinity], hi = [-Infinity, -Infinity], p = [[], [], []];
  for (let t = 0; t < I.length; t += 3) {
    for (let k = 0; k < 3; k++) {
      const v = I[t + k] * 3; for (let j = 0; j < 3; j++) p[k][j] = at(m, P[v], P[v + 1], P[v + 2], j);
      for (const [i, j] of [[0, 0], [1, 2]]) { lo[i] = Math.min(lo[i], p[k][j]); hi[i] = Math.max(hi[i], p[k][j]); }
    }
    const n = normal(...p), l = Math.hypot(...n); all += l; if (Math.abs(n[1]) > 0.8 * l) up += l;
  }
  return up > 0.7 * all && Math.max(hi[0] - lo[0], hi[1] - lo[1]) > 5;
}
/** Only the vertices that some triangles use, in the order they come: a mesh of its own. */
export function apart({ P, A, T, G }, I) {
  const to = new Map(), out = { P: [], A: [], T: [], G: [], I: [] };
  for (const v of I) {
    if (!to.has(v)) {
      to.set(v, to.size); out.T.push(T[v * 2], T[v * 2 + 1]); out.G.push(G[v]);
      for (let k = 0; k < 3; k++) { out.P.push(P[v * 3 + k]); out.A.push(A[v * 3 + k]); }
    }
    out.I.push(to.get(v));
  }
  return meshOf(out);
}
/** Two meshes as one, the vertices of the second behind those of the first. */
export function together(a, b) {
  const n = a.P.length / 3;
  return { P: all(a.P, b.P), A: all(a.A, b.A), T: all(a.T, b.T), G: all(a.G, b.G), I: all(a.I, b.I.map(v => v + n)) };
}
/** The triangles of a mesh of sheets in two lists: the pieces that lie level, and those that stand (a window's frame in a part that is mostly floor). */
export function levelOrNot(mesh, stays) {
  const lie = [], stand = [];
  for (const { I } of piecesOf(mesh, mesh.I)) {
    let up = 0, all = 0;
    for (let t = 0; t < I.length; t += 3) {
      const n = normal(...[0, 1, 2].map(k => [0, 1, 2].map(j => mesh.P[I[t + k] * 3 + j]))), l = Math.hypot(...n);
      all += l; if (Math.abs(n[1]) > 0.7 * l) up += l;
    }
    (stays(mesh.G[I[0]]) || up > 0.4 * all ? lie : stand).push(I);
  }
  return [merged(lie), merged(stand)];
}
/** The normal of a triangle, as long as twice its area. */
export function normal(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
}

/**
 * The connected pieces of some triangles of a mesh: { I, size, lo, hi, area, thick, airy, bar }, `size` the longest side of its box, `thick` how thick a
 * closed piece is (twice its volume over its surface; null for an open one). A piece that a line between the cells cut off counts as closed there: seen from a
 * point of the line, the missing end has no volume. `airy`: it covers less than its box, as a lattice of bars or a window's frame does; `bar` is how wide
 * those are.
 */
export function piecesOf({ P }, I) {
  const up = new Map(Array.from(I, v => [v, v]));
  const find = i => {
    let r = i; while (up.get(r) !== r) r = up.get(r);
    while (up.get(i) !== r) { const n = up.get(i); up.set(i, r); i = n; }
    return r;
  };
  for (let t = 0; t < I.length; t += 3) { const r = find(I[t]); up.set(find(I[t + 1]), r); up.set(find(I[t + 2]), r); }
  const list = new Map(), edges = new Places(I.length), first = new Map();
  const end = (a, b) => [0, 2].some(k => onLine(P[a * 3 + k]) && P[a * 3 + k] === P[b * 3 + k]);
  for (const v of I) if (onLine(P[v * 3]) || onLine(P[v * 3 + 2])) first.set(find(v), v);
  for (let t = 0; t < I.length; t += 3) for (let k = 0; k < 3; k++) edges.of(I[t + k], I[t + (k + 1) % 3], 0);
  for (let t = 0; t < I.length; t += 3) {
    const r = find(I[t]), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    if (!list.has(r)) list.set(r, { I: [], open: false, torn: false, area: 0, volume: 0, bar: 0, long: 0, lo, hi });
    const q = list.get(r), p = [0, 1, 2].map(k => { const v = I[t + k] * 3; return [P[v], P[v + 1], P[v + 2]]; }), n = normal(...p);
    const o = (first.get(r) ?? q.I[0]) * 3; q.I.push(I[t], I[t + 1], I[t + 2]);
    for (const c of p) for (let j = 0; j < 3; j++) { q.lo[j] = Math.min(q.lo[j], c[j]); q.hi[j] = Math.max(q.hi[j], c[j]); }
    const area = Math.hypot(...n) / 2, long = Math.max(...p.map((c, k) => Math.hypot(...c.map((v, j) => v - p[(k + 1) % 3][j]))));
    q.area += area; q.long += area * long; q.bar += area * 2 * area / long;
    if (o >= 0) q.volume += ((p[0][0] - P[o]) * n[0] + (p[0][1] - P[o + 1]) * n[1] + (p[0][2] - P[o + 2]) * n[2]) / 6;
    for (let k = 0; k < 3; k++) if (edges.known(I[t + (k + 1) % 3], I[t + k], 0) < 0) { q.open = true; q.torn ||= !end(I[t + k], I[t + (k + 1) % 3]); }
  }
  return [...list.values()].map(q => {
    const side = q.hi.map((v, j) => v - q.lo[j]), face = Math.max(Math.hypot(side[0], side[2]) * side[1], side[0] * side[2]);
    const thick = !q.torn && q.area ? 2 * Math.abs(q.volume) / q.area || null : null;
    return { ...q, size: Math.max(...side), thick, airy: q.area < AIRY * face && q.long > SLIM * q.bar, bar: q.bar / (q.area || 1) };
  });
}

/**
 * The long axis of a piece as a rod (a bar, a wire, a slat): its frame and extent, or null when it is wider than `wide` or not twice as long as wide. The
 * second axis looks to its farthest corner, or along the normal of the `pane` that it holds (then `glass` is that pane).
 */
export function rodOf({ P }, I, wide, pane) {
  const V = [...new Set(I)], middle = [0, 1, 2].map(k => V.reduce((s, v) => s + P[v * 3 + k], 0) / V.length);
  const own = V.map(v => [0, 1, 2].map(k => P[v * 3 + k] - middle[k])), longest = list => list.reduce((s, p) => (dot(p, p) > dot(s, s) ? p : s), [0, 0, 0]);
  // the long axis: from the farthest vertex, turned a few times to where the vertices spread most
  const m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]; for (const p of own) for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) m[i][j] += p[i] * p[j];
  let a = unit(longest(own)); for (let i = 0; i < 12; i++) a = unit(m.map(row => dot(row, a)));
  const across = longest(own.map(p => { const h = dot(p, a); return p.map((x, k) => x - h * a[k]); })), w = Math.hypot(...across);
  if (w > wide || w < 1e-5) return null;
  const out = pane && pane.n.map((v, k) => v - dot(pane.n, a) * a[k]), glass = out && Math.hypot(...out) > 0.5 ? pane : undefined;
  const u = unit(glass ? out : across), axes = [a, u, [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]]];
  const spans = axes.map(e => own.map(p => dot(p, e))), lo = spans.map(l => Math.min(...l)), hi = spans.map(l => Math.max(...l)), long = hi[0] - lo[0];
  return long < 2 * w ? null : { axes, lo, hi, middle, long, width: Math.max(hi[1] - lo[1], hi[2] - lo[2]), vertex: I[0], glass };
}

/**
 * Which rods a level keeps, and how many each one stands for. Of short rods that would show under a quarter of the error wide (pickets, slats) one in
 * `for` stays, that many times as wide, so a fence covers what it covered. A long one (a mast's leg, a rail) always stays, and one that stands alone.
 */
export function thinRods(rods, err) {
  let turn = 0; const out = [];
  for (const r of rods) {
    const k = r.alone || r.long > 4 * err ? 1 : Math.max(1, Math.min(8, Math.round(err / 4 / r.width)));
    if (turn++ % k === 0) out.push({ ...r, for: k });
  }
  return out;
}

const AHEAD = 0.3; // times the error: how far a bar stands before its glass at least, enough for the depth buffer where the level starts
/**
 * The strips of a rod, as [the axis across, half the width, how far the strip is moved along the rod's two short axes]: two crossed ones, or one where it is
 * flat. A bar that holds a pane (`glass`, level_panes.mjs glassIn) has its face before the glass, for a strip in its middle would be inside the pane; one on
 * each side of a glass wall in the open; and its side too where it is deeper than wide.
 */
function stripsOf({ axes: [, out, wide], lo, hi, middle, glass }, err) {
  const mid = [1, 2].map(k => (lo[k] + hi[k]) / 2), [deep, half] = [1, 2].map(k => (hi[k] - lo[k]) / 2), most = Math.max(deep, half) / 4;
  const face = [wide, half, mid], side = [out, deep, mid], crossed = [...(half > most ? [face] : []), ...(deep > most ? [side] : [])];
  if (!glass || half <= most) return crossed;
  const pane = (glass.d - dot(middle, glass.n)) / dot(out, glass.n), before = [wide, half, [Math.max(hi[1], pane + AHEAD * err), mid[1]]];
  return [before, ...(glass.free ? [[wide, half, [Math.min(lo[1], pane - AHEAD * err), mid[1]]]] : []), ...(deep > 1.5 * half ? [side] : [])];
}
/** Rods as strips (stripsOf): a mesh like `mesh`. */
export function strips({ A: tone, G: group }, rods, err) {
  const P = [], A = [], T = [], G = [], I = [];
  for (const rod of rods) {
    const { axes: [a, u, s], lo, hi, middle, vertex: v, for: k } = rod;
    for (const [side, half, [x, y]] of stripsOf(rod, err)) {
      const o = G.length, w = Math.min(half * k, Math.max(half, err / 2));
      for (const [end, turn] of [[lo[0], -1], [hi[0], -1], [hi[0], 1], [lo[0], 1]]) {
        for (let j = 0; j < 3; j++) { P.push(middle[j] + a[j] * end + u[j] * x + s[j] * y + side[j] * turn * w); A.push(tone[v * 3 + j]); }
        T.push(0, 0); G.push(group[v]);
      }
      I.push(o, o + 1, o + 2, o, o + 2, o + 3);
    }
  }
  return meshOf({ P, A, T, G, I });
}

/** The corners of the smallest shape without a hollow round some points [x, y, index], in order (Andrew's chain). */
export function hull(points) {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]), left = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]) > 1e-7;
  const half = list => { const h = []; for (const q of list) { while (h.length > 1 && !left(h.at(-2), h.at(-1), q)) h.pop(); h.push(q); } h.pop(); return h; };
  return p.length < 3 ? p : [...half(p), ...half(p.reverse())];
}
/** From where to where some places [x, y] reach, along each axis. */
const spansOf = places => [0, 1].map(k => [Math.min(...places.map(p => p[k])), Math.max(...places.map(p => p[k]))]);
/** A round outline as the octagon that touches it on eight sides: it is as wide as it was from there, and at most a twelfth wider between them. */
function octagon(shape) {
  const side = i => [Math.cos(i * Math.PI / 4), Math.sin(i * Math.PI / 4)];
  const reach = i => { const [x, y] = side(i); return Math.max(...shape.map(p => p[0] * x + p[1] * y)); };
  return Array.from({ length: 8 }, (_, i) => { // the corner where side i meets the next one
    const [x, y] = side(i), far = reach(i), on = reach(i + 1) * Math.SQRT2 - far; return [x * far - y * on, y * far + x * on];
  });
}
/**
 * A straight bar that is too wide for a rod, as the outline of its ends: the frame of a rod with `ring`, places across it, and `ends`, how far each end
 * reaches across, for a mast is half as wide at its top. Null when the corners lie more than `wide` from the axis (the mean of both ends), when it is not
 * three times as long as wide, has two materials, or anything between its ends. A steel column is thin plates, and the simplifier takes their width away
 * for next to nothing, for its error is a mean by area: a post would be a thread. Its outline is what one sees of it.
 */
export function beamOf(mesh, I, wide, pane) {
  const rod = rodOf(mesh, I, 2 * wide, pane); if (!rod || rod.long < 3 * rod.width || I.some(v => mesh.G[v] !== mesh.G[I[0]])) return null;
  const { axes, lo, hi, middle, width } = rod, ends = [[], []], far = l => Math.max(...l.map(p => Math.hypot(...p)));
  for (const v of new Set(I)) {
    const p = [0, 1, 2].map(k => mesh.P[v * 3 + k] - middle[k]), [h, x, y] = axes.map(e => dot(p, e));
    if (h - lo[0] > width / 2 && hi[0] - h > width / 2) return null;
    ends[2 * h > lo[0] + hi[0] ? 1 : 0].push([x, y]);
  }
  if (far(ends[0]) + far(ends[1]) > 2 * wide) return null;
  const all = hull(ends.flat()); return { ...rod, ring: all.length > 8 ? octagon(all) : all, ends: ends.map(spansOf) };
}
/** Beams as prisms, closed at their ends where they are `capped`: a mesh like `mesh`. */
export function beams({ A: tone, G: group }, list) {
  const P = [], A = [], T = [], G = [], I = [];
  for (const { axes: [a, u, s], lo, hi, middle, ring, ends, vertex: v, capped } of list) {
    const o = G.length, n = ring.length, from = spansOf(ring); // the outline is stretched to the reach of each end
    const at = (end, k, x) => { const [a, b] = from[k], [c, d] = ends[end][k]; return b > a ? c + (x - a) / (b - a) * (d - c) : (c + d) / 2; };
    for (const end of [0, 1]) for (const p of ring) {
      const h = [lo[0], hi[0]][end], [x, y] = [at(end, 0, p[0]), at(end, 1, p[1])];
      for (let j = 0; j < 3; j++) { P.push(middle[j] + a[j] * h + u[j] * x + s[j] * y); A.push(tone[v * 3 + j]); }
      T.push(0, 0); G.push(group[v]);
    }
    for (let i = 0; i < n; i++) { const k = (i + 1) % n; I.push(o + i, o + k, o + n + k, o + i, o + n + k, o + n + i); }
    if (capped) for (let i = 2; i < n; i++) I.push(o, o + i, o + i - 1, o + n, o + n + i - 1, o + n + i);
  }
  return meshOf({ P, A, T, G, I });
}

/** The vertices that no level may move: on the lines between the cells and on the outer lines of the square. */
export function locks({ P }) {
  const out = new Uint8Array(P.length / 3);
  for (let i = 0; i < out.length; i++) out[i] = onLine(P[i * 3]) || onLine(P[i * 3 + 2]) ? 1 : 0;
  return out;
}

/** The edges of some triangles that only one of them has, by place: a list of [i, j], and `place(v)` the number of a vertex's place. */
function openEdges({ P }, I, near = () => true) {
  const places = new Places(), edges = new Places(), open = [], place = v => places.of(grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2]));
  for (let t = 0; t < I.length; t += 3) for (let k = 0; k < 3; k++) {
    const a = I[t + k], b = I[t + (k + 1) % 3]; if (!near(a) || !near(b)) continue;
    const i = place(a), j = place(b), e = edges.of(Math.min(i, j), Math.max(i, j), 0); if (edges.fresh) open.push([i, j]); else open[e] = [];
  }
  return { open: open.filter(e => e.length), place, places };
}

const JOINT = 0.03; // metres: how wide a joint between two slabs is at most
const JAGGED = 3; // metres: how far from the outer line of the square its tiles can end (each triangle is in the tile of its middle)
/** For each of some places [number, x, y, z] the nearest one within `far` that is not of the same piece: a list of [number, number]. */
function neighbours(ends, far, pieceOf) {
  const boxes = new Map(), box = p => p.map(v => Math.floor(v / far)), pairs = [];
  for (const end of ends) { const k = box(end.slice(1)).join(); boxes.set(k, [...(boxes.get(k) ?? []), end]); }
  for (const [i, ...p] of ends) {
    const c = box(p); let best = far, to;
    for (let n = 0; n < 27; n++) {
      const k = [c[0] + n % 3 - 1, c[1] + Math.floor(n / 3) % 3 - 1, c[2] + Math.floor(n / 9) - 1].join();
      for (const [j, ...q] of boxes.get(k) ?? []) {
        const d = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]); if (d < best && pieceOf(i) !== pieceOf(j)) { best = d; to = j; }
      }
    }
    if (to !== undefined) pairs.push([i, to]);
  }
  return pairs;
}
/**
 * Closes the joints of a floor of slabs, in place: a corner on the outline of one piece and the nearest one of another within JOINT come to the middle
 * between them. Simplified apart, the slabs would draw back from each other, and one would see through the floor. The outer line of the square is left
 * as it is, for the next square cannot know what moved here.
 */
export function closeJoints(mesh) {
  const { P, I } = mesh, { open, place, places } = openEdges(mesh, I), piece = sets(places.n), group = sets(places.n), first = new Map();
  const inside = v => Math.max(Math.abs(P[v * 3]), Math.abs(P[v * 3 + 2])) < HALF - JAGGED;
  for (let t = 0; t < I.length; t += 3) { piece.join(place(I[t]), place(I[t + 1])); piece.join(place(I[t]), place(I[t + 2])); }
  for (const v of I) if (inside(v)) first.set(place(v), v);
  const pos = i => { const v = first.get(i) * 3; return [P[v], P[v + 1], P[v + 2]]; };
  const ends = [...new Set(open.flat())].filter(i => first.has(i)).map(i => [i, ...pos(i)]), pairs = neighbours(ends, JOINT, i => piece.find(i));
  for (const [i, j] of pairs) group.join(i, j);
  const sums = new Map(), moves = [], joints = new Set(pairs.flat());
  for (const i of joints) {
    const g = group.find(i), s = sums.get(g) ?? sums.set(g, [0, 0, 0, 0]).get(g); [...pos(i), 1].forEach((v, k) => { s[k] += v; });
  }
  for (const v of new Set(I)) if (joints.has(place(v))) moves.push([v, sums.get(group.find(place(v)))]);
  for (const [v, s] of moves) for (let k = 0; k < 3; k++) P[v * 3 + k] = grid(s[k] / s[3]) * GRID;
  return mesh;
}

const RISE = [0.08, 0.22], RUN = 0.6; // metres: the height of a step, and a third of a stretch of a flight that has three of them
/** Whether some heights hold three that stand one step above the other. */
function climbs(heights) {
  let last = -Infinity, n = 0;
  for (const y of heights.sort((a, b) => a - b)) {
    if (y - last <= RISE[0]) continue; // the same tread, or the lip of one
    n = y - last < RISE[1] ? n + 1 : 1; last = y; if (n > 2) return true;
  }
  return false;
}
/**
 * Whether a piece is a flight of steps: nearly all of it lies level or stands upright, a good part of each, and in most places where it has a level there
 * are three, one step above the other. A kerb and a cornice have fewer, a wall has too little that lies level.
 */
export function isFlight({ P }, I) {
  const spots = new Map(); let level = 0, upright = 0, all = 0;
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3], n = normal(...v.map(i => [P[i], P[i + 1], P[i + 2]])), size = Math.hypot(...n);
    const up = Math.abs(n[1]) / (size || 1); all += size; if (up < 0.1) upright += size; if (up < 0.95) continue; level += size;
    for (const i of v) { const k = `${Math.floor(P[i] / RUN)},${Math.floor(P[i + 2] / RUN)}`; spots.set(k, (spots.get(k) ?? new Set()).add(P[i + 1])); }
  }
  if (level + upright < 0.85 * all || level < 0.25 * all || upright < 0.15 * all) return false;
  const round = k => {
    const [x, z] = k.split(',').map(Number), out = [];
    for (let i = 0; i < 9; i++) out.push(...spots.get(`${x + i % 3 - 1},${z + Math.floor(i / 3) - 1}`) ?? []);
    return out;
  };
  return [...spots.keys()].filter(k => climbs(round(k))).length > spots.size / 2;
}

/**
 * The vertices where the ground ends at the outer line of the square, which is no straight line there: the tiles of the next square have the same points,
 * but its levels are made without these tiles, so no level may move one. An edge ends the ground where no second triangle has it, whatever its group is.
 */
export function endsOf(mesh, I) {
  const { P } = mesh, near = v => Math.max(Math.abs(P[v * 3]), Math.abs(P[v * 3 + 2])) > HALF - JAGGED, { open, place } = openEdges(mesh, I, near);
  const held = new Set(open.flat()); return [...new Set(I)].filter(v => near(v) && held.has(place(v)));
}

/** Locks every triangle of `I` that reaches into one of the boxes [low, high]: a wall keeps its place behind what hangs on it. */
export function lockNear({ P }, I, lock, boxes) {
  for (let t = 0; t < I.length; t += 3) {
    const at = [0, 1, 2].map(k => [P[I[t + k] * 3], P[I[t + k] * 3 + 1], P[I[t + k] * 3 + 2]]);
    const near = boxes.some(b => [0, 1, 2].every(k => Math.min(at[0][k], at[1][k], at[2][k]) <= b[k + 3] && Math.max(at[0][k], at[1][k], at[2][k]) >= b[k]));
    if (near) for (let k = 0; k < 3; k++) lock[I[t + k]] = 1;
  }
}

export function merged(lists) {
  const out = new Uint32Array(lists.reduce((s, l) => s + l.length, 0)); let n = 0;
  for (const l of lists) { out.set(l, n); n += l.length; }
  return out;
}

/** Whether a piece stays whole in the cell of its middle: it is small, or it crosses no line. */
export const staysWhole = ({ lo, hi }) => Math.max(hi[0] - lo[0], hi[2] - lo[2]) <= WHOLE || ((lo[0] >= 0 || hi[0] <= 0) && (lo[2] >= 0 || hi[2] <= 0));

const SAME = 0.95; // the cosine of 18 degrees: faces that look the same way, or with a minus the opposite way
/**
 * Whether two triangles that share a corner lie over each other there: a direction into one is also one into the other. `n` is the way up; `p`, `q`
 * are the ways out of the corner.
 */
function overlaps(n, p, q) {
  const left = (a, b) => dot(n, [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]) > 1e-9;
  const inside = ([a, b], [c, d]) => [0.2, 0.5, 0.8].some(s => { const w = [0, 1, 2].map(k => a[k] * s + b[k] * (1 - s)); return left(c, w) && left(w, d); });
  return inside(p, q) || inside(q, p);
}
/**
 * Moves the two sides of a board that the simplifier pressed flat `gap` metres apart: both sides are drawn, so a dark soffit in the plane of its red roof
 * would show through in stripes. A soffit goes down and its roof stays; of a wall each side goes half the way. Sides of one tone may lie together, and a
 * locked vertex stays.
 */
export function parted(mesh, gap, lock) {
  const { P, A, T, G, I } = mesh, places = new Places(I.length / 3), faces = [], round = [];
  const spot = v => [grid(P[v * 3]), grid(P[v * 3 + 1]), grid(P[v * 3 + 2])], tone = v => [A[v * 3], A[v * 3 + 1], A[v * 3 + 2]];
  for (let t = 0; t < I.length; t += 3) {
    const v = [I[t], I[t + 1], I[t + 2]], p = v.map(i => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]), n = unit(normal(...p));
    faces.push({ v, p, n }); v.forEach((i, k) => { (round[places.of(...spot(i))] ??= []).push([t / 3, k]); });
  }
  const ways = ({ p }, k) => [1, 2].map(j => unit([0, 1, 2].map(i => p[(k + j) % 3][i] - p[k][i])));
  const pressed = around => around.flatMap(([f, k]) => {
    const a = faces[f], side = ways(a, k), own = tone(a.v[k]), differs = (b, j) => tone(b.v[j]).some((c, i) => Math.abs(c - own[i]) > 0.02);
    const covers = (b, j) => dot(a.n, b.n) < -SAME && differs(b, j) && overlaps(a.n, side, ways(b, j).reverse());
    return around.some(([g, j]) => covers(faces[g], j)) ? [a.n] : [];
  });
  const more = { P: [], A: [], T: [], G: [] }, out = I.slice(), moved = new Places();
  for (const around of round) {
    if (around.length < 2 || around.some(([f, k]) => lock[faces[f].v[k]])) continue;
    const sides = pressed(around);
    if (sides.length) for (const [f, k] of around) {
      const way = sides.findIndex(n => dot(n, faces[f].n) > SAME), v = faces[f].v[k]; if (way < 0) continue;
      const first = sides.findIndex(n => dot(n, sides[way]) > SAME), n = sides[first], by = n[1] > 0.3 ? 0 : n[1] < -0.3 ? gap : gap / 2;
      out[f * 3 + k] = P.length / 3 + moved.of(v, first, 0); if (!moved.fresh) continue;
      more.P.push(...n.map((c, i) => P[v * 3 + i] + c * by)); more.A.push(...tone(v)); more.T.push(T[v * 2], T[v * 2 + 1]); more.G.push(G[v]);
    }
  }
  return moved.n ? { P: all(P, more.P), A: all(A, more.A), T: all(T, more.T), G: all(G, more.G), I: out } : mesh;
}

/**
 * Triangles as they are drawn: for each kind (`kindOf(group)`) its vertices with new normals. A corner takes the mean of the faces round it that turn less than
 * `crease` degrees from its own, by area, so an edge stays sharp and a dome round. Vertices of one place share it whatever their group is.
 * `facing(middle, normal)` can give a face the normal of the full tiles there, so that a wall whose window shifted a little is still lit as one wall.
 * Returns a Map from kind to { V, N, I }, V the vertex of the mesh that each vertex comes from.
 */
export function dressed(mesh, kindOf, { facing = (_, n) => n, crease = 25 } = {}) {
  const { P, G, I } = mesh, nt = I.length / 3, cos = Math.cos(crease * Math.PI / 180), places = new Places(I.length / 3), of = new Int32Array(I.length);
  const F = new Float64Array(nt * 3), L = new Float64Array(nt); // the normals of the faces, and their lengths
  for (let t = 0; t < nt; t++) {
    const [a, b, c] = [0, 1, 2].map(k => { const v = I[t * 3 + k] * 3; return [P[v], P[v + 1], P[v + 2]]; });
    const n = facing([0, 1, 2].map(k => (a[k] + b[k] + c[k]) / 3), normal(a, b, c)); L[t] = Math.hypot(...n) || 1e-12; F.set(n, t * 3);
    [a, b, c].forEach((p, k) => { of[t * 3 + k] = places.of(grid(p[0]), grid(p[1]), grid(p[2])); });
  }
  const first = new Uint32Array(places.n + 1); for (const p of of) first[p + 1]++; for (let i = 0; i < places.n; i++) first[i + 1] += first[i];
  const fill = first.slice(), round = new Uint32Array(I.length); of.forEach((p, k) => { round[fill[p]++] = Math.floor(k / 3); });
  const out = new Map();
  for (let t = 0; t < nt; t++) {
    const kind = kindOf(G[I[t * 3]]); let g = out.get(kind); if (!g) out.set(kind, g = { V: [], N: [], I: [], seen: new Places() });
    for (let k = 0; k < 3; k++) {
      const v = I[t * 3 + k], p = of[t * 3 + k], n = [0, 0, 0];
      for (let e = first[p]; e < first[p + 1]; e++) {
        const s = round[e] * 3, turn = F[s] * F[t * 3] + F[s + 1] * F[t * 3 + 1] + F[s + 2] * F[t * 3 + 2];
        if (turn > cos * L[t] * L[round[e]]) for (let j = 0; j < 3; j++) n[j] += F[s + j];
      }
      const u = unit(n), j = g.seen.of(v, Math.round(u[0] * 60), Math.round(u[1] * 60), Math.round(u[2] * 60));
      if (g.seen.fresh) { g.V.push(v); g.N.push(...u); }
      g.I.push(j);
    }
  }
  return out;
}
