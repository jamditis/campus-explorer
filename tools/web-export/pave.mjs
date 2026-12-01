// Pure geometry for pave_ground.mjs: paving is the surface. Where a lawn, bed or terrain mesh stands a little over a
// walk, plaza, lot or road of another mesh, its vertices over the paving go down under it, so the paving shows and the
// soft ground's edge runs on under the paving's edge (#241). Paving never moves (AGENTS.md rule 6). No dependencies;
// unit-tested from node --test.

// a material's `cat` (export_web.py) that makes a near-horizontal triangle paving, unless its mesh or material
// name says it is a built part that only looks like it from above (a curb's top, a step, a sill, a rail tie), ground
// with a road's colour (terrain, skirt), or the context model's middle-distance layer (MID_: the far streets lie on
// the 4 km skirt, which would have to be split to half a metre for kilometres to go under them)
const PAVING = new Set(['asphalt', 'concrete', 'pavers', 'brick', 'stone']);
const NOT_PAVING =
  /curb|kerb|step|stair|tread|seat|sill|coping|parapet|wall|roof|(^|[^a-z])rail|ties|letter|window|facade|bowl|block|storey|pier|floor|terrain|dtm|skirt|seam_mesh|ground_patch|^MID_/i;
// soft ground: these categories, or no category on a mesh named as ground with a ground material; rail ballast stands
// over its ties on purpose
const SOFT = new Set(['grass', 'mulch', 'gravel', 'turf']);
const SOFT_NAME = /terrain|ground|lawn|skirt|farfield|fill|patch|verge|dtm|soil/i;
const SOFT_MAT = /grass|lawn|skirt|ground|soil|mulch|terrain|ortho/i;
const NOT_SOFT = /ballast/i;
// a built part whose material has a soft category (a bed's concrete edge, a precast wall) is not ground
const BUILT_MAT = /curb|kerb|concrete|precast|brick|stone|wall|step|stair|coping|parapet|roof|window|glass|metal|steel|asphalt|paving|pavers/i;
// soft ground laid on paving on purpose, by what it is: a curbed island or median, a planter, a tree pit
export const LAID_ON = /island|isl_|median|planter|tree_pit/i;
// a paving triangle counts when its normal is within 45 deg of up (ramps, sloped walks and paving draped over a bank
// stay in; the faces of steps and slab edges are steeper)
export const FLAT = 0.7;
// soft ground from FLUSH up to REACH over the paving goes to DEPTH under it: the faults #241 measured stand
// 0.5 cm to 30 cm over the paving; a bed or bank higher than REACH is a built feature and stays
export const DEPTH = 0.03, REACH = 0.3;
// terrain (LiDAR ground, the scripted builds' one ground mesh SW_ground_ with heights from it, and the patches, aprons
// and fills laid from it) has no designed height: the paving over it is
// the surface up to TERRAIN_REACH (#295: grass triangles showed through the Student Center plaza, where an apron of
// the context terrain stands up to 1.5 m over it); beds keep REACH
export const TERRAIN_REACH = 2;
const TERRAIN = /^SW_ground_|terrain|dtm|lidar|apron|skirt|farfield|patch|feather|fill|stitch|under/i;
// a vertex less than FLUSH over the paving meets it (the seam of one ground mesh) and stays
export const FLUSH = 0.005;
// a soft primitive named as laid on paving (LAID_ON), or with at least ISLAND of its vertices over paving, is laid on
// it on purpose (a curbed median island, a tree pit, a planter) and stays whole
export const ISLAND = 0.9;
const CELL = 2; // metres: the paving index's grid
const cellKey = (x, y) => (Math.floor(x / CELL) + 1e5) * 4e5 + Math.floor(y / CELL) + 1e5;

/** 'paving', 'soft' or null for a primitive of `mesh` with material `mat` and category `cat`. */
export function kind(mesh, mat, cat) {
  const label = `${mesh} ${mat ?? ''}`;
  if (PAVING.has(cat)) return NOT_PAVING.test(label) ? null : 'paving';
  if (NOT_SOFT.test(label) || BUILT_MAT.test(mat ?? '')) return null;
  if (SOFT.has(cat)) return 'soft';
  return !cat && SOFT_NAME.test(mesh) && SOFT_MAT.test(mat ?? '') ? 'soft' : null;
}

/** How far over the paving a soft primitive of `mesh` with category `cat` goes under it: TERRAIN_REACH for
 * terrain, REACH for a bed (mulch) or anything else. */
export function reach(mesh, cat) {
  return cat !== 'mulch' && TERRAIN.test(mesh) ? TERRAIN_REACH : REACH;
}

/** Up component of the unit normal of triangle a, b, c ([x, y, z], model frame), either winding. */
export function upness(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const l = Math.hypot(...n);
  return l ? Math.abs(n[2]) / l : 0;
}

/** Triangles found by plan position: the near-horizontal paving of every tile (flat = FLAT), or the soft ground near
 * it (flat = 0). */
export class TopIndex {
  constructor(flat = FLAT) {
    this.flat = flat;
    this.t = [];
    this.label = [];
    this.cells = new Map();
  }

  /** Whether the plan box of triangle a, b, c meets a cell that holds a triangle. */
  meets(a, b, c) {
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) if (this.cells.has(cellKey(x * CELL, y * CELL))) return true;
    return false;
  }

  /** Add triangle a, b, c (model frame) named `label`; one steeper than `flat` allows is left out. */
  add(a, b, c, label = '') {
    if (upness(a, b, c) < this.flat) return false;
    const i = this.t.length;
    this.t.push([a, b, c]);
    this.label.push(label);
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const k = cellKey(x * CELL, y * CELL);
      const l = this.cells.get(k);
      if (l) l.push(i); else this.cells.set(k, [i]);
    }
    return true;
  }

  /** The top height at plan point (x, y), or null where there is none. */
  top(x, y) {
    return this.at(x, y)[0];
  }

  /** [height, label] of the top triangle at plan point (x, y); [null, null] where there is none. */
  at(x, y) {
    const l = this.cells.get(cellKey(x, y));
    if (!l) return [null, null];
    let best = null, label = null;
    for (const i of l) {
      const [a, b, c] = this.t[i];
      const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
      if (!d) continue;
      const wa = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d;
      const wb = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d;
      const wc = 1 - wa - wb;
      if (wa < 0 || wb < 0 || wc < 0) continue;
      const z = wa * a[2] + wb * b[2] + wc * c[2];
      if (best === null || z > best) [best, label] = [z, this.label[i]];
    }
    return [best, label];
  }
}

/** The new height of a soft-ground vertex at height z over paving at height top (null: no paving there), for soft
 * ground that goes under paving up to `r` over it. */
export function under(z, top, r = REACH) {
  if (top === null || z <= top + FLUSH || z >= top + r) return z;
  return top - DEPTH;
}

// a soft triangle over paving is split until its edges are shorter than LMIN, in at most ROUNDS halvings, so that
// vertices land on the paving and can go under it; STEP is the spacing of the points that find paving inside it
export const LMIN = 0.5, ROUNDS = 8, STEP = 1;

/** Whether soft triangle a, b, c ([x, y, z]) stands from FLUSH to `r` over the paving at any point inside it (a grid
 * STEP apart in each direction, corners left out: those go under by themselves) where it will show: no soft ground
 * (`soft`, a TopIndex of it labelled with each triangle's reach) stays over it there. Soft ground under ground that stays does not show and is not split;
 * under ground that goes under the paving too, it would show, so it is split as well. */
export function overPaving(paving, soft, a, b, c, r = REACH) {
  const n = Math.max(2, Math.ceil(Math.max(Math.hypot(b[0] - a[0], b[1] - a[1]), Math.hypot(c[0] - b[0], c[1] - b[1]), Math.hypot(a[0] - c[0], a[1] - c[1])) / STEP));
  for (let i = 0; i <= n; i++) for (let j = 0; i + j <= n; j++) {
    const k = n - i - j;
    if (i === n || j === n || k === n) continue;
    const [u, v, w] = [i / n, j / n, k / n];
    const x = u * a[0] + v * b[0] + w * c[0], y = u * a[1] + v * b[1] + w * c[1], z = u * a[2] + v * b[2] + w * c[2];
    const top = paving.top(x, y);
    if (top === null || under(z, top, r) === z) continue;
    // the top soft ground here goes under too when it stands within its own reach (its label; REACH without one)
    const [over, reachOver] = soft.at(x, y);
    if (z >= over - FLUSH || over < top + (typeof reachOver === 'number' ? reachOver : REACH)) return true;
  }
  return false;
}

/** Split the triangles `tris` (indices into P = {X, Y, Z}) that `want(a, b, c)` names, edge by edge: an edge of a
 * wanted triangle longer than LMIN gets a vertex at its middle, and every triangle with such an edge (wanted or its
 * neighbour) is split on it, so the mesh stays closed. New vertices are added to P; returns the triangles and, per
 * new vertex, its [index, weight] pairs over the original vertices (glbcut.rewrite's `added`). */
export function refine(P, tris, want) {
  const n0 = P.X.length, added = [];
  const weights = i => (i < n0 ? [[i, 1]] : added[i - n0]);
  const pt = i => [P.X[i], P.Y[i], P.Z[i]];
  // a triangle that was not wanted and not split stays so: only the pieces of split ones are asked again
  let fresh = new Uint8Array(tris.length / 3).fill(1);
  for (let round = 0; round < ROUNDS; round++) {
    const mids = new Map();
    const key = (i, j) => (i < j ? `${i},${j}` : `${j},${i}`);
    for (let t = 0; t < tris.length; t += 3) {
      const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
      if (!fresh[t / 3] || !want(pt(a), pt(b), pt(c))) continue;
      for (const [i, j] of [[a, b], [b, c], [c, a]]) {
        if (Math.hypot(P.X[i] - P.X[j], P.Y[i] - P.Y[j], P.Z[i] - P.Z[j]) > LMIN) mids.set(key(i, j), [i, j]);
      }
    }
    if (!mids.size) break;
    for (const [k, [i, j]] of mids) {
      const m = P.X.length, w = new Map();
      for (const [q, f] of [...weights(i), ...weights(j)]) w.set(q, (w.get(q) ?? 0) + f / 2);
      P.X.push((P.X[i] + P.X[j]) / 2); P.Y.push((P.Y[i] + P.Y[j]) / 2); P.Z.push((P.Z[i] + P.Z[j]) / 2);
      added.push([...w]);
      mids.set(k, m);
    }
    const out = [], again = [];
    for (let t = 0; t < tris.length; t += 3) {
      let [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
      const m = (i, j) => mids.get(key(i, j));
      const split = [m(a, b), m(b, c), m(c, a)].filter(x => x !== undefined).length;
      // turn the corners so the split edges come first: ab (one), ab and bc (two)
      for (let r = 0; r < 3 && split < 3; r++) {
        if (split === 1 ? m(a, b) !== undefined : m(a, b) !== undefined && m(b, c) !== undefined) break;
        [a, b, c] = [b, c, a];
      }
      const before = out.length;
      if (split === 0) out.push(a, b, c);
      else if (split === 1) out.push(a, m(a, b), c, m(a, b), b, c);
      else if (split === 2) out.push(a, m(a, b), m(b, c), m(a, b), b, m(b, c), a, m(b, c), c);
      else {
        const [ab, bc, ca] = [m(a, b), m(b, c), m(c, a)];
        out.push(a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca);
      }
      for (let q = before; q < out.length; q += 3) again.push(split ? 1 : 0);
    }
    tris = out;
    fresh = Uint8Array.from(again);
  }
  return { tris, added };
}
