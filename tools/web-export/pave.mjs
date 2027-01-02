// Pure geometry for pave_ground.mjs: paving is the surface. Where a lawn, bed or terrain mesh stands a little over a
// walk, plaza, lot or road of another mesh, its vertices over the paving go down under it, so the paving shows and the
// soft ground's edge runs on under the paving's edge (#241). Paving never moves (AGENTS.md rule 6). No dependencies;
// unit-tested from node --test.

import { meet, sumCells } from './cells.mjs';

// a material's `cat` (export_web.py) that makes a near-horizontal triangle paving, unless its mesh or material
// name says it is a built part that only looks like it from above (a curb's top, a step, a sill, a rail tie), ground
// with a road's colour (terrain, skirt), or the context model's middle-distance layer (MID_: the far streets lie on
// the 4 km skirt, which would have to be split to half a metre for kilometres to go under them)
const PAVING = new Set(['asphalt', 'concrete', 'pavers', 'brick', 'stone']);
const NOT_PAVING =
  /curb|kerb|step|stair|tread|seat|sill|coping|parapet|footing|wall|roof|(^|[^a-z])rail|ties|letter|window|facade|bowl|block|storey|pier|floor|terrain|dtm|skirt|seam_mesh|ground_patch|^MID_/i;
// soft ground: these categories, or no category on a mesh named as ground with a ground material; rail ballast stands
// over its ties on purpose
const SOFT = new Set(['grass', 'mulch', 'gravel', 'turf']);
const SOFT_NAME = /terrain|ground|lawn|skirt|farfield|fill|patch|verge|dtm|soil/i;
const SOFT_MAT = /grass|lawn|skirt|ground|soil|mulch|terrain|ortho/i;
const NOT_SOFT = /ballast/i;
// the aerial photo laid over terrain: its image's name can mention a road, so the exporter calls it asphalt; it is ground
// (look.js corrects the look the same way)
export const AERIAL = /(ground|skirt)_ortho/i;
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
const RAISED = /^SW_ground_raised_/; // a sheet of raise_ground.mjs: its heights are set, so it is not terrain
const CELL = 2; // metres: the paving index's grid
const cellKey = (x, y) => (Math.floor(x / CELL) + 1e5) * 4e5 + Math.floor(y / CELL) + 1e5;
// a cell with more triangles than MANY is asked through a finer grid of its own, PARTS by PARTS, built at the first question after the last triangle came. A triangle
// lies in each part that its plan box meets, SPARE metres wider, so that rounding loses none: the answers are those of the whole cell, in the same order
const MANY = 24, PARTS = 8, SPARE = 0.001, NONE = [];
const part = v => { const p = Math.floor((v / CELL - Math.floor(v / CELL)) * PARTS); return p < PARTS ? p : PARTS - 1; };

// the scripted builds' ground paving, by its mesh: the exporter gives equal materials one name, so a walk's edging in the
// colour of the wall beside it comes out as "wall"
const GROUND_PAVING = /^SW_ground_\w+?_(concrete|brick|pavers|asphalt)/, BANK = 'SW_lawn_bank_edge';

/** 'paving', 'soft' or null for a primitive of `mesh` with material `mat` and category `cat`. */
export function kind(mesh, mat, cat) {
  const label = `${mesh} ${mat ?? ''}`;
  if (PAVING.has(cat) && GROUND_PAVING.test(mesh) && mat !== BANK) return 'paving';
  if (PAVING.has(cat)) return !NOT_PAVING.test(label) ? 'paving' : AERIAL.test(mat ?? '') ? 'soft' : null;
  if (NOT_SOFT.test(label) || BUILT_MAT.test(mat ?? '')) return null;
  if (SOFT.has(cat)) return 'soft';
  return !cat && SOFT_NAME.test(mesh) && SOFT_MAT.test(mat ?? '') ? 'soft' : null;
}

/** How far over the paving a soft primitive of `mesh` with category `cat` goes under it: TERRAIN_REACH for
 * terrain, REACH for a bed (mulch) or anything else, and for a raised lawn (raise_ground.mjs), whose heights are fitted to
 * the paving round it. */
export function reach(mesh, cat) {
  return cat !== 'mulch' && !RAISED.test(mesh) && TERRAIN.test(mesh) ? TERRAIN_REACH : REACH;
}

// the scripted builds' one ground mesh is terrain in its paving too: its walks are graded on the LiDAR, so another
// source's paving under them is the designed surface (#241: its concrete stood 31 cm over Blanton Hall's entrance
// landing)
export const TERRAIN_PAVING = /^SW_ground_/;

/** Whether a paving primitive of `mesh` with category `cat` goes under the other sources' paving as terrain: the
 * scripted ground's, but not a raised plaza (it lies over old walks that sank) and not its asphalt, since lot paving is only raised (AGENTS.md rule 6). The west area's asphalt
 * over main's Lot 33 needs that lot clipped from the west footprint (supersede), not lowered. */
export function sinksAsTerrain(mesh, cat) {
  return TERRAIN_PAVING.test(mesh) && !RAISED.test(mesh) && cat !== 'asphalt';
}

/** Up component of the unit normal of triangle a, b, c ([x, y, z], model frame), either winding. */
export function upness(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const l = Math.hypot(...n);
  return l ? Math.abs(n[2]) / l : 0;
}

// the scripted builds (blender/scripted/) wind every face outward
export const OUTWARD = /^SW_/;

/** The triangles of one paving primitive without its undersides: a building's stone base closes about 1 m down, and the
 * brick before Life Hall's doors went under that floor as if it were the paving. A flat triangle wound downward is an
 * underside where the primitive's flat faces look up as a whole. A mesh wound the other way round (more of it looks
 * down, or its upper faces do) stays whole, unless `outward` says that every face is known to look out: then each
 * downward one is an underside, also where the top is another material and so another primitive. */
export function topsOnly(tris, outward = false) {
  const area = [0, 0], height = [0, 0], down = new Set();
  tris.forEach(([a, b, c], i) => {
    if (upness(a, b, c) < FLAT) return;
    const s = ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2, k = s < 0 ? 1 : 0;
    if (k) down.add(i);
    area[k] += Math.abs(s);
    height[k] += Math.abs(s) * (a[2] + b[2] + c[2]) / 3;
  });
  if (outward) return tris.filter((_, i) => !down.has(i));
  const [up, under] = area;
  return !down.size || up < 0.99 * under || height[0] / up < height[1] / under ? tris : tris.filter((_, i) => !down.has(i));
}

const MOST = 2 ** 24; // cells of a plan: 64 MB
/** The lists of a Map from cellKey, found by the numbers of a cell in a flat array over all of them: a Map is slow with keys past 2^31, and most places that are asked hold nothing. */
class Plan {
  constructor(cells) {
    this.cells = cells; this.lists = [null]; let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity];
    const each = tell => { for (const [k, l] of cells) { const x = Math.floor(k / 4e5); tell(x - 1e5, k - x * 4e5 - 1e5, l); } };
    each((x, y) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); });
    this.x0 = x0; this.y0 = y0; this.w = Math.max(0, x1 - x0 + 1); this.h = Math.max(0, y1 - y0 + 1);
    this.cell = this.w * this.h > MOST ? null : new Int32Array(this.w * this.h);
    if (this.cell) each((x, y, l) => this.add(x, y, l));
  }
  /** One more list; beside the plan the Map is asked from now on. */
  add(x, y, l) {
    if (!this.cell) return;
    const i = x - this.x0, j = y - this.y0;
    if (i < 0 || j < 0 || i >= this.w || j >= this.h) { this.cell = null; return; }
    this.cell[i * this.h + j] = this.lists.push(l) - 1;
  }
  at(x, y) {
    if (!this.cell) return this.cells.get((x + 1e5) * 4e5 + y + 1e5);
    const i = x - this.x0, j = y - this.y0;
    return i >= 0 && j >= 0 && i < this.w && j < this.h ? this.lists[this.cell[i * this.h + j]] : null;
  }
}

/** Triangles found by plan position: the near-horizontal paving of every tile (flat = FLAT), or the soft ground near
 * it (flat = 0). */
export class TopIndex {
  constructor(flat = FLAT) {
    this.flat = flat;
    this.t = [];
    this.label = [];
    this.cells = new Map();
    this.f = new Float64Array(12 * 1024); // per triangle, for at(): four edge differences, d, c's x and y, the three heights
    this.parts = new Map(); // a full cell's list -> its parts (split)
    this.from = this.to = 0;
    this.plan = null; // the same lists by place (Plan): built when first asked
    this.full = null; // meets(): counts of the cells that hold a triangle, summed over x and y; built when asked, dropped by add()
  }

  /** Whether the plan box of triangle a, b, c meets a cell that holds a triangle. */
  meets(a, b, c) {
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    return meet(this.full ??= sumCells(this.cells.keys()), x0, x1, y0, y1);
  }

  /** Add triangle a, b, c (model frame) named `label`; one steeper than `flat` allows is left out. */
  add(a, b, c, label = '') {
    if (upness(a, b, c) < this.flat) return false;
    const i = this.t.length;
    this.t.push([a, b, c]);
    this.label.push(label);
    this.full = null;
    if (this.f.length < 12 * (i + 1)) { const f = new Float64Array(this.f.length * 2); f.set(this.f); this.f = f; }
    this.f.set([b[1] - c[1], c[0] - b[0], c[1] - a[1], a[0] - c[0], (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]), c[0], c[1], a[2], b[2], c[2]], 12 * i);
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL);
    const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const k = cellKey(x * CELL, y * CELL);
      const l = this.cells.get(k);
      if (l) l.push(i); else { const made = [i]; this.cells.set(k, made); this.plan?.add(x, y, made); }
    }
    return true;
  }

  /** The triangles that can lie over plan point (x, y), in the order they came: a list, which has them from `from` up to `to`. */
  over(x, y) {
    const l = (this.plan ??= new Plan(this.cells)).at(Math.floor(x / CELL), Math.floor(y / CELL)); this.from = 0; this.to = l ? l.length : 0;
    if (this.to <= MANY) return l ?? NONE;
    let fine = this.parts.get(l); if (!fine || fine[0] !== l.length) this.parts.set(l, fine = this.split(l, Math.floor(x / CELL) * CELL, Math.floor(y / CELL) * CELL));
    const p = 1 + part(x) * PARTS + part(y); this.from = fine[p]; this.to = fine[p + 1];
    return fine;
  }
  /** The parts of a full cell in one typed array, for there are a hundred thousand such cells: how many triangles it held, where each part begins, where the last one ends, then the triangles. */
  split(l, x0, y0) {
    const to = (v, from) => Math.min(PARTS - 1, Math.max(0, Math.floor((v - from) / CELL * PARTS))), { min, max } = Math, N = PARTS * PARTS, box = new Uint8Array(4 * l.length), count = new Uint32Array(N);
    l.forEach((i, k) => {
      const [a, b, c] = this.t[i], i0 = to(min(a[0], b[0], c[0]) - SPARE, x0), i1 = to(max(a[0], b[0], c[0]) + SPARE, x0), j0 = to(min(a[1], b[1], c[1]) - SPARE, y0), j1 = to(max(a[1], b[1], c[1]) + SPARE, y0);
      box[4 * k] = i0; box[4 * k + 1] = i1; box[4 * k + 2] = j0; box[4 * k + 3] = j1;
      for (let u = i0; u <= i1; u++) for (let v = j0; v <= j1; v++) count[u * PARTS + v]++;
    });
    const out = new Int32Array(N + 2 + count.reduce((a, b) => a + b, 0)), next = new Uint32Array(N); out[0] = l.length;
    for (let p = 0, at = N + 2; p <= N; p++) { out[p + 1] = at; if (p < N) { next[p] = at; at += count[p]; } }
    for (let k = 0; k < l.length; k++) for (let u = box[4 * k]; u <= box[4 * k + 1]; u++) for (let v = box[4 * k + 2]; v <= box[4 * k + 3]; v++) out[next[u * PARTS + v]++] = l[k];
    return out;
  }

  /** The top height at plan point (x, y), or null where there is none. */
  top(x, y) {
    return this.at(x, y)[0];
  }

  /** Every [height, label] at plan point (x, y), in no order. */
  all(x, y) {
    const out = [], f = this.f;
    const l = this.over(x, y);
    for (let k = this.from; k < this.to; k++) {
      const i = l[k], o = 12 * i, d = f[o + 4], px = x - f[o + 5], py = y - f[o + 6];
      const wa = (f[o] * px + f[o + 1] * py) / d, wb = (f[o + 2] * px + f[o + 3] * py) / d, wc = 1 - wa - wb;
      if (wa >= 0 && wb >= 0 && wc >= 0) out.push([wa * f[o + 7] + wb * f[o + 8] + wc * f[o + 9], this.label[i]]);
    }
    return out;
  }

  /** Whether `test` takes the height of a triangle at plan point (x, y): what all() is asked for most, without its lists. */
  some(x, y, test = () => true) {
    const f = this.f, l = this.over(x, y);
    for (let k = this.from, to = this.to; k < to; k++) {
      const o = 12 * l[k], d = f[o + 4], px = x - f[o + 5], py = y - f[o + 6];
      const wa = (f[o] * px + f[o + 1] * py) / d, wb = (f[o + 2] * px + f[o + 3] * py) / d, wc = 1 - wa - wb;
      if (wa >= 0 && wb >= 0 && wc >= 0 && test(wa * f[o + 7] + wb * f[o + 8] + wc * f[o + 9])) return true;
    }
    return false;
  }

  /** The triangles, by number and each once, that can lie over a point of triangle a, b, c and whose label `of` takes, with a height between `low` and `high`. */
  beside(a, b, c, of, low, high) {
    const { min, max, floor } = Math, x0 = min(a[0], b[0], c[0]), x1 = max(a[0], b[0], c[0]), y0 = min(a[1], b[1], c[1]), y1 = max(a[1], b[1], c[1]), out = [];
    if (this.asked?.length < this.t.length || !this.asked) { this.asked = new Int32Array(this.t.length); this.turn = 0; }
    const turn = ++this.turn, B = this.boxes(), fine = CELL / PARTS, W = (x1 - x0) * (y1 - y0) > CELL * fine ? CELL : fine; // a large triangle asks whole cells: in the parts it would meet the same ones up to 64 times
    for (let u = floor(x0 / W); u <= floor(x1 / W); u++) for (let v = floor(y0 / W); v <= floor(y1 / W); v++) {
      let l; if (W === CELL) { l = (this.plan ??= new Plan(this.cells)).at(u, v) ?? NONE; this.from = 0; this.to = l.length; } else l = this.over((u + 0.5) * W, (v + 0.5) * W);
      for (let k = this.from, to = this.to; k < to; k++) {
        const i = l[k]; if (this.asked[i] === turn) continue;
        this.asked[i] = turn; const e = 6 * i;
        if (B[e] <= x1 && B[e + 1] >= x0 && B[e + 2] <= y1 && B[e + 3] >= y0 && B[e + 4] <= high && B[e + 5] >= low && of(this.label[i])) out.push(i);
      }
    }
    return out;
  }
  /** Six numbers a triangle, for beside(): the least and the most of its x, of its y and of its height. */
  boxes() {
    const from = this.boxed ?? 0, n = this.t.length, { min, max } = Math; if (from === n) return this.b ?? NONE;
    if (!(this.b?.length >= 6 * n)) { const b = new Float64Array(6 * Math.max(n, 2 * from)); if (this.b) b.set(this.b); this.b = b; }
    for (let i = from; i < n; i++) { const [p, q, r] = this.t[i]; for (let k = 0; k < 3; k++) { this.b[6 * i + 2 * k] = min(p[k], q[k], r[k]); this.b[6 * i + 2 * k + 1] = max(p[k], q[k], r[k]); } }
    this.boxed = n; return this.b;
  }
  /** The height of triangle `i` at plan point (x, y), null beside it. */
  height(i, x, y) {
    const f = this.f, o = 12 * i, d = f[o + 4], px = x - f[o + 5], py = y - f[o + 6], wa = (f[o] * px + f[o + 1] * py) / d, wb = (f[o + 2] * px + f[o + 3] * py) / d, wc = 1 - wa - wb;
    return wa >= 0 && wb >= 0 && wc >= 0 ? wa * f[o + 7] + wb * f[o + 8] + wc * f[o + 9] : null;
  }

  /** [height, label] of the top triangle at plan point (x, y); [null, null] where there is none. */
  at(x, y) {
    const l = this.over(x, y);
    if (this.from === this.to) return [null, null];
    let best = null, label = null;
    const f = this.f;
    for (let k = this.from; k < this.to; k++) {
      const i = l[k], o = 12 * i, d = f[o + 4];
      if (!d) continue;
      const px = x - f[o + 5], py = y - f[o + 6];
      const wa = (f[o] * px + f[o + 1] * py) / d, wb = (f[o + 2] * px + f[o + 3] * py) / d;
      const wc = 1 - wa - wb;
      if (wa < 0 || wb < 0 || wc < 0) continue;
      const z = wa * f[o + 7] + wb * f[o + 8] + wc * f[o + 9];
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

// a soft triangle over paving, or terrain in the band beside terrain that goes under (inBand), is split until its edges
// are shorter than LMIN, in at most ROUNDS halvings, so that vertices land on the paving and can go under it and the
// band's bank is a slope, not one triangle's drop; STEP is the spacing of the points that find paving inside it
export const LMIN = 0.5, ROUNDS = 8, STEP = 1;

/** Whether soft triangle a, b, c ([x, y, z]) stands from FLUSH to `r` over the paving at any point inside it (a grid
 * STEP apart in each direction, corners left out: those go under by themselves) where it will show: no soft ground
 * (`soft`, a TopIndex of it labelled with each triangle's reach) stays over it there. Soft ground under ground that stays does not show and is not split;
 * under ground that goes under the paving too, it would show, so it is split as well. */
export function overPaving(paving, soft, a, b, c, r = REACH) {
  // the points of inside(), without a generator: this runs for every soft triangle and every split of one
  if (!paving.meets(a, b, c)) return false;
  const n = gridOf(a, b, c);
  for (let i = 0; i < n; i++) for (let j = 0; i + j <= n; j++) {
    const k = n - i - j;
    if (j === n || k === n) continue;
    const u = i / n, v = j / n, w = k / n, x = u * a[0] + v * b[0] + w * c[0], y = u * a[1] + v * b[1] + w * c[1], z = u * a[2] + v * b[2] + w * c[2];
    const top = paving.top(x, y);
    if (top === null || under(z, top, r) === z) continue;
    // the top soft ground here goes under too when it stands within its own reach (its label; REACH without one)
    const [over, reachOver] = soft.at(x, y);
    if (z >= over - FLUSH || over < top + (typeof reachOver === 'number' ? reachOver : REACH)) return true;
  }
  return false;
}

/** How many STEPs apart the points of inside() and overPaving() are along triangle a, b, c's longest side (at least 2). */
const gridOf = (a, b, c) => Math.max(2, Math.ceil(Math.max(Math.hypot(b[0] - a[0], b[1] - a[1]), Math.hypot(c[0] - b[0], c[1] - b[1]), Math.hypot(a[0] - c[0], a[1] - c[1])) / STEP));

/** Points [x, y, z] of triangle a, b, c on a grid STEP apart in each direction, its corners too when `corners`. */
export function* inside(a, b, c, corners = false) {
  const n = gridOf(a, b, c);
  for (let i = 0; i <= n; i++) for (let j = 0; i + j <= n; j++) {
    const k = n - i - j;
    if (!corners && (i === n || j === n || k === n)) continue;
    const [u, v, w] = [i / n, j / n, k / n];
    yield [u * a[0] + v * b[0] + w * c[0], u * a[1] + v * b[1] + w * c[1], u * a[2] + v * b[2] + w * c[2]];
  }
}

// terrain that went under paving is feathered up to the ground beside it: a terrain vertex off the paving stands at
// most SLOPE times its plan distance over every vertex of its mesh (all its primitives) that went under within
// FEATHER (#295: a drop of up to 2 m at the paving's edge read as spikes and trenches). SLOPE 0.5 (1 in 2, about
// 27 deg) is about the steepest a mown bank is laid at; FEATHER 3 m takes the bank up 1.5 m, the largest drop #295
// measured (Student Center terrace), and keeps the band short. Ground off the paving only goes down, and only within the band. Terrain
// beside ground that went down DROP or more is split to LMIN in the band, where a trench or spike can show; beside a
// smaller drop the feather moves only the vertices there are (the site build's ground near paving would double)
export const SLOPE = 0.5, FEATHER = 3, DROP = 0.3;

/** Points [x, y, z] (model frame) found by plan position, a FEATHER grid. */
export class Points {
  constructor() {
    this.cells = new Map();
    this.n = 0;
  }

  add(x, y, z = 0) {
    const k = (Math.floor(x / FEATHER) + 1e5) * 4e5 + Math.floor(y / FEATHER) + 1e5;
    const l = this.cells.get(k);
    if (l) l.push([x, y, z]); else this.cells.set(k, [[x, y, z]]);
    this.n++;
  }

  /** Whether `test(point)` holds for a point in the cells within d of plan point (x, y) (of all cells when those are fewer to look at). */
  some(x, y, d, test) {
    const x0 = Math.floor((x - d) / FEATHER), x1 = Math.floor((x + d) / FEATHER);
    const y0 = Math.floor((y - d) / FEATHER), y1 = Math.floor((y + d) / FEATHER);
    const any = l => { for (let k = 0; k < l.length; k++) if (test(l[k])) return true; return false; };
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > this.cells.size) {
      for (const l of this.cells.values()) if (any(l)) return true;
      return false;
    }
    for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) { const l = this.cells.get((i + 1e5) * 4e5 + j + 1e5); if (l && any(l)) return true; }
    return false;
  }

  /** The highest a vertex at plan point (x, y) may stand: the least of z + SLOPE * plan distance over the points
   * within FEATHER; Infinity when there is none. */
  cap(x, y) {
    let best = Infinity;
    this.some(x, y, FEATHER, p => { const d = Math.hypot(p[0] - x, p[1] - y); if (d <= FEATHER) best = Math.min(best, p[2] + SLOPE * d); return false; });
    return best;
  }

  /** Whether triangle a, b, c may come within FEATHER of a point (its centre within FEATHER plus its reach). */
  near(a, b, c) {
    const x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3;
    const d = FEATHER + Math.max(Math.hypot(a[0] - x, a[1] - y), Math.hypot(b[0] - x, b[1] - y), Math.hypot(c[0] - x, c[1] - y));
    return this.some(x, y, d, p => Math.abs(p[0] - x) <= d && Math.hypot(p[0] - x, p[1] - y) <= d);
  }
}

/** The points of soft triangle a, b, c (corners and a grid STEP apart) that go down `drop` or more under the paving,
 * for ground that goes under it up to `r` over it, at the height they go to. */
export function lowPoints(paving, a, b, c, r = REACH, drop = 0) {
  const out = [];
  for (const [x, y, z] of inside(a, b, c, true)) {
    const top = paving.top(x, y), z2 = under(z, top, r);
    if (z2 !== z && z - z2 >= drop) out.push([x, y, z2]);
  }
  return out;
}

/** Whether terrain triangle a, b, c lies in the band of ground that is feathered (`low`, Points where terrain went
 * down DROP or more): at a point of it off the paving (a corner or a grid STEP apart) it would come down more than DEPTH, and it is
 * the top soft ground there (`soft`, as in overPaving; ground under ground that stays does not show). Flat ground
 * beside terrain that went under by a little is not split. */
export function inBand(paving, soft, low, a, b, c) {
  if (!low.n || !low.near(a, b, c)) return false;
  for (const [x, y, z] of inside(a, b, c, true)) {
    if (paving.top(x, y) !== null || low.cap(x, y) >= z - DEPTH) continue;
    const over = soft.top(x, y);
    if (over === null || z >= over - FLUSH) return true;
  }
  return false;
}

/** The vertices X, Y, Z (model frame) of one soft primitive that go under the paving (tops and r as in settle), at
 * the height they go to, added to `low` (Points). A terrain mesh split by material into several primitives gets one
 * `low` from all of them, so each is feathered beside the others' lowered ground too, with no step at their seams. */
export function lowered(X, Y, Z, tops, r = REACH, low = new Points()) {
  Z.forEach((z, i) => { const z2 = under(z, tops[i], r); if (z2 !== z) low.add(X[i], Y[i], z2); });
  return low;
}

/** New heights of the vertices X, Y, Z (model frame) of one soft primitive, with the paving's top at each in `tops`
 * (null: none), for ground that goes under paving up to `r` over it: those over paving go under it (under), and for
 * terrain (r = TERRAIN_REACH) those off the paving, or more than FLUSH under a paving top they did not go to (ground
 * within FLUSH of it is the paving's flush seam and stays), near ones that went under (`low`, Points; this primitive's own by default) come down to their cap (Points.cap). */
export function settle(X, Y, Z, tops, r = REACH, low = lowered(X, Y, Z, tops, r)) {
  const out = Z.map((z, i) => under(z, tops[i], r));
  if (r !== TERRAIN_REACH) return out;
  if (!low.n) return out;
  // off the paving, or under a paving top it was not taken down to (a deck or a guardrail's frame over the ground
  // beside a sunk walk: #295, the Student Center terrace's grass wedge, whose vertices under the deck stayed high)
  for (let i = 0; i < Z.length; i++) if (tops[i] === null || Z[i] < tops[i] - FLUSH) out[i] = Math.min(out[i], low.cap(X[i], Y[i]));
  return out;
}

/** New normals for the vertices of one node's primitives `prims` ({P: x, y, z per vertex in the node's space, tris:
 * indices, moved: per vertex, truthy where it moved}) that moved, and for every vertex at the same position as one
 * that did (in any of them, so a seam stays smooth): the unit sum of the face normals of the triangles round that
 * position, each weighted by its area. Returns per primitive a Map from vertex to its normal [x, y, z]; the other
 * vertices keep theirs. */
export function normals(prims) {
  // the number of each vertex's position, from 0, where one of them moved; else -1
  const at = new Map(), key = (P, i) => `${P[3 * i]},${P[3 * i + 1]},${P[3 * i + 2]}`;
  for (const { P, moved } of prims) for (let i = 0; i < P.length / 3; i++) if (moved[i]) { const k = key(P, i); if (!at.has(k)) at.set(k, at.size); }
  const sums = new Float64Array(3 * at.size), ids = prims.map(({ P }) => Int32Array.from({ length: P.length / 3 }, (_, i) => at.get(key(P, i)) ?? -1));
  prims.forEach(({ P, tris }, q) => {
    const id = ids[q];
    for (let t = 0; t < tris.length; t += 3) {
      const i = id[tris[t]], j = id[tris[t + 1]], k = id[tris[t + 2]]; if (i < 0 && j < 0 && k < 0) continue;
      const a = 3 * tris[t], b = 3 * tris[t + 1], c = 3 * tris[t + 2];
      const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      // the cross product's length is twice the triangle's area
      const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
      const add = s => { if (s >= 0) { sums[3 * s] += x; sums[3 * s + 1] += y; sums[3 * s + 2] += z; } };
      add(i); if (j !== i) add(j); if (k !== i && k !== j) add(k);
    }
  });
  return ids.map(id => {
    const out = new Map();
    for (let i = 0; i < id.length; i++) {
      const s = 3 * id[i], l = s >= 0 && Math.hypot(sums[s], sums[s + 1], sums[s + 2]);
      if (l) out.set(i, [sums[s] / l, sums[s + 1] / l, sums[s + 2] / l]);
    }
    return out;
  });
}

/** Split the triangles `tris` (indices into P = {X, Y, Z}) that `want(a, b, c)` names, edge by edge: an edge of a
 * wanted triangle longer than LMIN gets a vertex at its middle, and every triangle with such an edge (wanted or its
 * neighbour) is split on it, so the mesh stays closed. New vertices are added to P; returns the triangles and, per
 * new vertex, its [index, weight] pairs over the original vertices (glbcut.rewrite's `added`). `lmin` and `rounds`
 * default to LMIN and ROUNDS. */
export function refine(P, tris, want, lmin = LMIN, rounds = ROUNDS) {
  const n0 = P.X.length, added = [];
  const weights = i => (i < n0 ? [[i, 1]] : added[i - n0]);
  const pt = i => [P.X[i], P.Y[i], P.Z[i]];
  // a triangle that was not wanted and not split stays so: only the pieces of split ones are asked again
  let fresh = new Uint8Array(tris.length / 3).fill(1);
  for (let round = 0; round < rounds; round++) {
    const mids = new Map(), ends = new Uint8Array(P.X.length); // ends: the corners of the edges that get a vertex
    const key = (i, j) => (i < j ? i * 2 ** 26 + j : j * 2 ** 26 + i);
    for (let t = 0; t < tris.length; t += 3) {
      const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
      if (!fresh[t / 3] || !want(pt(a), pt(b), pt(c))) continue;
      for (const [i, j] of [[a, b], [b, c], [c, a]]) {
        if (Math.hypot(P.X[i] - P.X[j], P.Y[i] - P.Y[j], P.Z[i] - P.Z[j]) > lmin) { mids.set(key(i, j), [i, j]); ends[i] = ends[j] = 1; }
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
      if (ends[a] + ends[b] + ends[c] < 2) { out.push(a, b, c); again.push(0); continue; }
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
