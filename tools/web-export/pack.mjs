// Pure helpers for the tile scripts (compact.mjs, lod.mjs); no dependencies, unit-tested from node --test.
// build_web.sh copies this file next to those scripts before it runs them.

/**
 * Unit values (instance rotation quaternions) as normalized signed 16-bit integers, which
 * EXT_mesh_gpu_instancing allows for ROTATION: 8 bytes an instance instead of 16, and an angle
 * error under 1e-4 rad. Float rotations barely compress, so this is most of what they cost.
 */
export function toNormalizedInt16(values) {
  const out = new Int16Array(values.length);
  for (let i = 0; i < values.length; i++) out[i] = Math.round(Math.max(-1, Math.min(1, values[i])) * 32767);
  return out;
}

/**
 * Image size in a far version (lod/): half the full tile's size per side. The far version shows from
 * 260 m at the nearest, where a screen pixel covers more ground than a texel of the half-size image;
 * the GPU would sample the smaller mip levels there anyway. Images of 64 px or less stay as they are.
 */
export function farImageSize([w, h]) {
  if (Math.max(w, h) <= 64) return [w, h];
  return [Math.max(1, Math.round(w / 2)), Math.max(1, Math.round(h / 2))];
}

const INSIDE = /(^|_)int_|interior|ceiling|carpet|_floor|floor_|_room|lounge|newsroom/i;
const OUTDOORS = /arcade|loggia|terrace|driveway/i;
// a part of the scripted areas is outside whatever word its name holds
// (a lounge wing, a ground floor's wall), but for rooms: the College's, and an interior plan's storeys (F1, F2, ...)
const SCRIPTED_OUTSIDE = /^SW_(?!CCOM_|adopt_|.*(_F\d+_|interior))/i;

/**
 * Whether a mesh or a material belongs to a building's inside, by its name. Rooms show from afar only through gaps,
 * so the far versions leave them out. A terrace, an arcade and a driveway have a floor too, and it lies outdoors.
 */
export function isInside(name) {
  return INSIDE.test(name) && !OUTDOORS.test(name) && !SCRIPTED_OUTSIDE.test(name);
}

/**
 * Tree meshes: the shared `Tree_*` meshes the Blender files link into every tree object (main, north and
 * scripted alike). Shrubs are not trees here, as in the viewer's trees.js.
 */
export function isTreeMesh(name) {
  return typeof name === 'string' && name.startsWith('Tree_') && !/shrub/i.test(name);
}

/**
 * Which nodes tree_instance.mjs turns into one GPU instance batch each, before `optimize`. `nodes` is
 * one entry per node: { mesh (any key, compared by identity; null for none), name (the mesh's name),
 * skin, instanced }. A tree mesh used by `min` or more plain nodes gives one batch: the list of those
 * node indices. Other meshes are left to `optimize`, which instances only at 5 or more and joins the
 * rest: joined fixtures keep their collision. A mesh with a skinned node is skipped, as instance() does.
 */
export function treeBatches(nodes, min = 2) {
  const byMesh = new Map();
  nodes.forEach((n, i) => {
    if (n.mesh == null || n.instanced || !isTreeMesh(n.name)) return;
    if (!byMesh.has(n.mesh)) byMesh.set(n.mesh, []);
    byMesh.get(n.mesh).push(i);
  });
  return [...byMesh.values()].filter(ix => ix.length >= min && !ix.some(i => nodes[i].skin));
}

/**
 * The 3x3 linear part of an instance matrix, column-major, as three.js Matrix4.compose builds it (GLTFLoader's
 * path for EXT_mesh_gpu_instancing). A quaternion a little off unit length gives a slightly sheared matrix.
 */
export function linearPart([x, y, z, w], [sx, sy, sz]) {
  const x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
  return [(1 - (yy + zz)) * sx, (xy + wz) * sx, (xz - wy) * sx, (xy - wz) * sy, (1 - (xx + zz)) * sy, (yz + wx) * sy,
    (xz + wy) * sz, (yz - wx) * sz, (1 - (xx + yy)) * sz];
}

/**
 * How far any vertex within `radius` of the mesh origin can move when instance `a` ({ t, q, s }) is stored as `b`:
 * the move of the origin plus the Frobenius norm of the change in the linear part (an upper bound of how much it
 * stretches a vector) times the radius.
 */
export function instanceShift(a, b, radius) {
  const la = linearPart(a.q, a.s), lb = linearPart(b.q, b.s);
  let f = 0; for (let i = 0; i < 9; i++) f += (la[i] - lb[i]) ** 2;
  return Math.hypot(a.t[0] - b.t[0], a.t[1] - b.t[1], a.t[2] - b.t[2]) + Math.sqrt(f) * radius;
}

/** Quaternions (x, y, z, w per instance) scaled to unit length, as Float32Array; a zero one becomes no turn. */
export function unitQuats(values) {
  const out = new Float32Array(values.length);
  for (let i = 0; i < values.length; i += 4) {
    const l = Math.hypot(values[i], values[i + 1], values[i + 2], values[i + 3]);
    if (!l) { out[i + 3] = 1; continue; }
    for (let j = 0; j < 4; j++) out[i + j] = values[i + j] / l;
  }
  return out;
}

/** Normalized integers (glTF `normalized: true`) to floats, as the glTF spec decodes them; floats pass through. */
export function decodeUnit(values) {
  const max = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 }[values.constructor.name];
  if (!max) return Float32Array.from(values);
  const signed = values instanceof Int8Array || values instanceof Int16Array, out = new Float32Array(values.length);
  for (let i = 0; i < values.length; i++) out[i] = signed ? Math.max(values[i] / max, -1) : values[i] / max;
  return out;
}

/** The first of `candidates` (bit counts, fewest first) whose error `err(bits)` is within `tol`, else null. */
export function fewestBits(candidates, err, tol) {
  for (const b of candidates) if (err(b) <= tol) return b;
  return null;
}

/**
 * True when a COLOR_0 array is opaque white at every vertex (all components at 1 once decoded): three.js multiplies
 * the base colour by it, so it changes nothing and only costs a vertex attribute. Empty arrays are not white.
 */
export function isWhite(values, normalized) {
  if (!values.length) return false;
  const one = !normalized || values instanceof Float32Array ? 1 : { Uint8Array: 255, Uint16Array: 65535 }[values.constructor.name];
  if (!one) return false;
  for (let i = 0; i < values.length; i++) if (values[i] !== one) return false;
  return true;
}

/**
 * Whether a far version (lod.mjs) is worth shipping. `full` and `far`: { tris, draws } of the plain (not instanced)
 * meshes. One that keeps `keep` (80 %) or more of both the triangles and the draw calls is nearly a copy: the viewer
 * would download it and hold both in GPU memory for almost no saving at distance. An empty one draws nothing.
 */
export function farWorthIt(full, far, keep = 0.8) {
  if (!far.tris) return false;
  return far.tris < keep * full.tris || far.draws < keep * full.draws;
}

/**
 * Whether a tile with nodes of these names has a clock. The viewer turns the hands (viewer/clocks.js) in the full tile
 * alone, so such a tile gets no far version: from afar its dial would stand there without hands. The clocks have tiles
 * of their own (blender/scripted/clocks), small enough to draw whole at every distance.
 */
export const hasClock = names => names.some(n => n.startsWith('CLOCK_'));

/** The connected pieces of a mesh: a function that gives the same number for every vertex of a piece. Vertices at one place (to the millimetre) join: a hard edge or a UV seam splits vertices but not a piece. */
function piecesOf(P, I) {
  const n = P.length / 3, parent = new Int32Array(n).map((_, i) => i), at = new Map();
  const find = i => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  for (let v = 0; v < n; v++) {
    const k = `${Math.round(P[v * 3] * 1000)},${Math.round(P[v * 3 + 1] * 1000)},${Math.round(P[v * 3 + 2] * 1000)}`;
    if (at.has(k)) parent[find(v)] = find(at.get(k)); else at.set(k, v);
  }
  for (let t = 0; t < I.length; t += 3) { const a = find(I[t]); parent[find(I[t + 1])] = a; parent[find(I[t + 2])] = a; }
  return find;
}

const THIN = 0.5, TALL = 40, SLENDER = 3, BARS = 20, GAP = 0.3, SMALL = 0.05; // latticeBars: metres, metres, height over width, bars, metres, share of the area
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const along = (a, d, t) => [a[0] + d[0] * t, a[1] + d[1] * t, a[2] + d[2] * t], unit01 = v => Math.min(1, Math.max(0, v));

/** A piece's points as a round bar { a, b, r } (the middles of its two ends, its radius), or null when it is no thin bar. */
function asBar(pts) {
  const far = o => pts.reduce((m, v) => (dot(sub(v, o), sub(v, o)) > dot(sub(m, o), sub(m, o)) ? v : m), o);
  const A = far(pts[0]), d = sub(far(A), A), l2 = dot(d, d); if (!l2) return null;
  // the longest line goes from edge to edge; the middles of the points in either half give the bar's own direction
  const mid = half => { const l = pts.filter(v => (dot(sub(v, A), d) < l2 / 2) === half); return l.length ? [0, 1, 2].map(k => l.reduce((s, v) => s + v[k], 0) / l.length) : A; };
  const a = mid(true), u = sub(mid(false), a), l = Math.hypot(...u); if (!l) return null;
  for (let k = 0; k < 3; k++) u[k] /= l;
  let lo = Infinity, hi = -Infinity; const from = [];
  for (const v of pts) { const w = sub(v, a), t = dot(w, u); lo = Math.min(lo, t); hi = Math.max(hi, t); from.push(Math.hypot(...sub(w, along([0, 0, 0], u, t)))); }
  from.sort((x, y) => x - y); // as thick as most of its points say: a pole with a collar is a bar too
  const r = from[from.length >> 1], most = from.at(-1);
  return r > 0 && r <= THIN && most <= Math.min(4 * r, 2 * THIN) && hi - lo > 4 * r ? { a: along(a, u, lo), b: along(a, u, hi), r } : null;
}
/** The distance between the middle lines of two bars. */
function apart(p, q) {
  const d = sub(p.b, p.a), e = sub(q.b, q.a), w = sub(p.a, q.a), a = dot(d, d), f = dot(e, e), b = dot(d, e), c = dot(d, w), g = dot(e, w), det = a * f - b * b;
  let s = det > 1e-9 * a * f ? unit01((b * g - c * f) / det) : 0; const t = unit01((b * s + g) / f); s = unit01((b * t - c) / a);
  return Math.hypot(...sub(along(p.a, d, s), along(q.a, e, t)));
}

/**
 * The bars of a tall lattice (a TV tower) among a tile's meshes. Simplifying to half a metre takes a bar thinner than
 * that for a detail: of a tower of a thousand bars it leaves a few hundred in the air, though from most of the campus
 * the tower is the tallest thing in view. It is known by what it is: thin bars (`THIN`) that touch and together stand
 * `TALL` metres or higher and `SLENDER` times as high as wide. Its smallest bars (rails, stays: together `SMALL` of
 * what it covers of the sky) go, and the others take over their width, so as much sky shows through it as before.
 * @param {{ P: ArrayLike<number>, I: ArrayLike<number>, m: number[] }[]} prims positions, triangles and world matrix (column-major)
 * @returns {{ bars: { a: number[], b: number[], r: number }[], rest: ArrayLike<number> }[]} for each mesh its lattice bars in world metres,
 *   and the triangles of all else (`I` itself when it has none)
 */
export function latticeBars(prims) {
  const all = [], pieceOf = prims.map(({ P, I }) => piecesOf(P, I));
  prims.forEach(({ P, I, m }, prim) => {
    const find = pieceOf[prim], pts = new Map();
    for (const v of new Set(I)) {
      const r = find(v), [x, y, z] = [P[v * 3], P[v * 3 + 1], P[v * 3 + 2]]; if (!pts.has(r)) pts.set(r, []);
      pts.get(r).push([m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]]);
    }
    for (const [piece, l] of pts) { const bar = asBar(l); if (bar) all.push({ ...bar, prim, piece, lo: [0, 1, 2].map(k => Math.min(bar.a[k], bar.b[k]) - bar.r), hi: [0, 1, 2].map(k => Math.max(bar.a[k], bar.b[k]) + bar.r) }); }
  });
  // bars that touch belong together; swept along x, so only those side by side are compared
  all.sort((p, q) => p.lo[0] - q.lo[0]);
  const up = all.map((_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  let open = [];
  all.forEach((q, j) => {
    open = open.filter(i => all[i].hi[0] + GAP >= q.lo[0]);
    for (const i of open) {
      const p = all[i]; if (p.lo[1] > q.hi[1] + GAP || q.lo[1] > p.hi[1] + GAP || p.lo[2] > q.hi[2] + GAP || q.lo[2] > p.hi[2] + GAP) continue;
      if (find(i) !== find(j) && apart(p, q) < p.r + q.r + GAP) up[find(i)] = find(j);
    }
    open.push(j);
  });
  const groups = new Map(); all.forEach((b, i) => { const g = find(i); if (!groups.has(g)) groups.set(g, []); groups.get(g).push(b); });
  const bars = prims.map(() => []), gone = prims.map(() => new Set());
  for (const g of groups.values()) {
    const size = [0, 1, 2].map(k => Math.max(...g.map(b => b.hi[k])) - Math.min(...g.map(b => b.lo[k])));
    if (g.length < BARS || size[1] < TALL || size[1] < SLENDER * Math.max(size[0], size[2])) continue;
    for (const b of g) { b.area = 2 * b.r * Math.hypot(...sub(b.b, b.a)); gone[b.prim].add(b.piece); }
    const whole = g.reduce((s, b) => s + b.area, 0); g.sort((p, q) => p.area - q.area);
    let lost = 0; while (lost + g[0].area <= SMALL * whole) lost += g.shift().area;
    for (const { a, b, r, prim } of g) bars[prim].push({ a, b, r: r * whole / (whole - lost) });
  }
  return prims.map(({ I }, k) => {
    if (!gone[k].size) return { bars: [], rest: I };
    const rest = []; for (let t = 0; t < I.length; t += 3) if (!gone[k].has(pieceOf[k](I[t]))) rest.push(I[t], I[t + 1], I[t + 2]);
    return { bars: bars[k], rest: Uint32Array.from(rest) };
  });
}

/** Bars as prisms of three sides without ends, six triangles each, lit side by side as a round bar is. A prism is as wide as its bar in the mean over all directions. */
export function barPrisms(bars) {
  const positions = [], normals = [], indices = [];
  const cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]];
  for (const { a, b, r } of bars) {
    const d = sub(b, a), l = Math.hypot(...d), w = d.map(v => v / l), side = cross(w, Math.abs(w[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]), n = Math.hypot(...side);
    const u = side.map(v => v / n), v = cross(w, u), base = positions.length / 3, R = 2 * Math.PI * r / (3 * Math.sqrt(3)); // the girth over pi is the mean width
    for (const end of [a, b]) for (let i = 0; i < 3; i++) {
      const t = i * 2 * Math.PI / 3, out = [0, 1, 2].map(k => Math.cos(t) * u[k] + Math.sin(t) * v[k]);
      normals.push(...out); positions.push(...end.map((c, k) => c + R * out[k]));
    }
    for (let i = 0; i < 3; i++) { const j = (i + 1) % 3; indices.push(base + i, base + j, base + 3 + j, base + i, base + 3 + j, base + 3 + i); }
  }
  return { positions, normals, indices };
}

/**
 * Put back the pieces that simplifying cut down: a far version must keep the skyline. Simplifying to half a metre
 * collapses a part narrower than that, so a TV mast lost its top 21.6 m, goalposts 6 m and a pavilion 15 m.
 * A piece is a connected part of the mesh (vertices joined where they meet, so hard edges do not split it). One
 * at least `tall` metres high (world y)
 * whose top in `J` (the simplified triangles) is `drop` metres or more below its top in `I` (or gone) gets all its
 * own triangles back, in place of what was left of it. P: positions (xyz), m: world matrix (16, column-major).
 * Returns the triangle indices and how many pieces came back.
 */
export function keepSkyline(P, I, J, m, tall = 4, drop = 1) {
  const n = P.length / 3, find = piecesOf(P, I);
  const y = new Float64Array(n);
  for (let v = 0; v < n; v++) y[v] = m[1] * P[v * 3] + m[5] * P[v * 3 + 1] + m[9] * P[v * 3 + 2] + m[13];
  const top = new Map(), low = new Map(), kept = new Map();
  for (const v of I) { const r = find(v); top.set(r, Math.max(top.get(r) ?? -Infinity, y[v])); low.set(r, Math.min(low.get(r) ?? Infinity, y[v])); }
  for (const v of J) { const r = find(v); kept.set(r, Math.max(kept.get(r) ?? -Infinity, y[v])); }
  const back = new Set();
  for (const [r, t] of top) if (t - low.get(r) >= tall && t - (kept.get(r) ?? -Infinity) >= drop) back.add(r);
  if (!back.size) return { indices: J, restored: 0 };
  const out = [];
  for (let t = 0; t < J.length; t += 3) if (!back.has(find(J[t]))) out.push(J[t], J[t + 1], J[t + 2]);
  for (let t = 0; t < I.length; t += 3) if (back.has(find(I[t]))) out.push(I[t], I[t + 1], I[t + 2]);
  return { indices: Uint32Array.from(out), restored: back.size };
}

/**
 * A far version's window panes (lod.mjs): one quad's corners (`quad`, 4 points, local) placed by each instance's
 * matrix and then by the node's world matrix (both 4x4, column-major), as flat arrays: positions (4 points a pane),
 * one normal per point (the quad's face normal, so it is lit as the full tile's), indices (two triangles a pane, in
 * `order`, the quad's own winding), each moved `out` metres away from its own point of `froms` (world points, one
 * an instance: the room behind the pane).
 */
export function paneQuads(world, instances, quad, order, out = 0, froms = null) {
  const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  const at = (m, [x, y, z]) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
  const positions = [], normals = [], indices = [];
  for (const [j, inst] of instances.entries()) {
    const m = mul(world, inst); let p = quad.map(q => at(m, q));
    if (out && froms) {
      const c = [0, 1, 2].map(i => p.reduce((s, q) => s + q[i], 0) / p.length), f = froms[j];
      const d = [c[0] - f[0], c[1] - f[1], c[2] - f[2]], l = Math.hypot(...d) || 1;
      p = p.map(q => q.map((v, i) => v + d[i] / l * out));
    }
    const [a, b, c] = [p[order[0]], p[order[1]], p[order[2]]];
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const len = Math.hypot(...n) || 1; n = n.map(x => x / len);
    const base = positions.length / 3;
    for (const q of p) { positions.push(...q); normals.push(...n); }
    for (const k of order) indices.push(base + k);
  }
  return { positions, normals, indices };
}
