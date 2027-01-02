// Which way the joints of the campus's concrete walks run (walk_ways.mjs writes it into the tiles). Pure. The walks lie on a grid of CELL metres. A straight walk has
// its joints square to its own edges. One that bends or forks follows the nearest line of viewer/paths.json, turned to the edges beside it. Paving wider than WIDE is broad: all
// that hangs together has one way, and joints along it too. The way changes at a joint alone: what lies between the last joints of the walks that meet is one slab, and so is a piece
// under LEAST square metres. Places are metres of the viewer: x east, z south.
import { SURFACES } from '../../viewer/surfaces.js';
export const CELL = 0.25, WIDE = 4, LEAST = 12;
const REACH = 3.5, ALONG = 4, STRAIGHT = 0.8, ROUND = 0.5, NO_RUN = 0.3, ROUNDEL = 6, PLATE = 14, STEP = 2, BEND = 8 * Math.PI / 180, FAR = 1e9; // REACH: metres from a line to the edges and points that are its own; ALONG: metres that it runs on a piece whose way it gives; STRAIGHT, ROUND, NO_RUN: how much alike the edges of a straight piece run, and how little those of a round one, and of one that has no way without a line; ROUNDEL: metres across a round place; PLATE: across a round piece without a joint; STEP: degrees between two ways; BEND: lines that meet at less are one
/** The number for what has no joints: viewer/walk-math.js NO_WAY. */
export const NONE = 65535;

const [SLAB] = SURFACES.slabs.pave.slab, INSIDE = 0.02; // metres between the joints of a narrow walk; and from a joint to the slab without one that begins there
const turnOf = (dx, dz) => Math.atan2(-dz, dx); // as on a plan: north is up
/** The number for a way of `a` radians: the share of 360 that walk-math.js unpacks, in 16 bits. */
export const code = (a, broad) => { const d = ((Math.round(a * 180 / Math.PI / STEP) * STEP) % 180 + 180) % 180; return Math.round((d + 180 * broad) / 360 * 65535); };

function off([ax, az, bx, bz], x, z) {
  const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(ax + t * dx - x, az + t * dz - z);
}

/** @param tris the lying triangles of all walks, six numbers each (x, z); @param lines [[x, z, x, z]] the ways that people walk */
export function createWalks(tris, lines) {
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  for (const t of tris) for (let k = 0; k < 6; k += 2) { x0 = Math.min(x0, t[k]); x1 = Math.max(x1, t[k]); z0 = Math.min(z0, t[k + 1]); z1 = Math.max(z1, t[k + 1]); }
  x0 -= 1; z0 -= 1; const W = Math.ceil((x1 + 1 - x0) / CELL), H = Math.ceil((z1 + 1 - z0) / CELL), part = new Int32Array(W * H);
  const cell = (x, z) => { const i = Math.floor((x - x0) / CELL), j = Math.floor((z - z0) / CELL); return i < 0 || j < 0 || i >= W || j >= H ? -1 : j * W + i; };
  for (const [ax, az, bx, bz, cx, cz] of tris) { // the cells whose middle lies in it
    const s = Math.sign((bx - ax) * (cz - az) - (bz - az) * (cx - ax)), lo = Math.max(0, Math.floor((Math.min(az, bz, cz) - z0) / CELL)), hi = Math.floor((Math.max(az, bz, cz) - z0) / CELL);
    const from = Math.floor((Math.min(ax, bx, cx) - x0) / CELL), to = Math.floor((Math.max(ax, bx, cx) - x0) / CELL), in_ = (px, pz, qx, qz, x, z) => s * ((qx - px) * (z - pz) - (qz - pz) * (x - px)) >= -1e-4;
    for (let j = lo; j <= hi; j++) for (let i = from; i <= to; i++) { const x = x0 + (i + 0.5) * CELL, z = z0 + (j + 0.5) * CELL; if (in_(ax, az, bx, bz, x, z) && in_(bx, bz, cx, cz, x, z) && in_(cx, cz, ax, az, x, z)) part[j * W + i] = -1; }
  }
  // which cells hang together, and how large each piece is
  const size = [0], stack = [];
  for (let s = 0; s < part.length; s++) {
    if (part[s] !== -1) continue; const id = size.length; size.push(0); part[s] = id; stack.push(s);
    while (stack.length) { const c = stack.pop(); size[id]++; for (const n of [c - 1, c + 1, c - W, c + W]) if (part[n] === -1) { part[n] = id; stack.push(n); } }
  }
  /** Metres from each cell to the nearest one that `is` true for, in steps to the eight neighbours. */
  const away = is => {
    const d = new Float32Array(W * H).fill(FAR), a = CELL, b = CELL * Math.SQRT2; for (let c = 0; c < d.length; c++) if (is(c)) d[c] = 0;
    for (let c = W + 1; c < d.length; c++) d[c] = Math.min(d[c], d[c - 1] + a, d[c - W] + a, d[c - W - 1] + b, d[c - W + 1] + b);
    for (let c = d.length - W - 2; c >= 0; c--) d[c] = Math.min(d[c], d[c + 1] + a, d[c + W] + a, d[c + W + 1] + b, d[c + W - 1] + b);
    return d;
  };
  let edge = away(c => !part[c]), core = away(c => edge[c] > WIDE / 2);

  // the edges: a side of a triangle with a walk on one hand only. Those of each piece, as one way (modulo a right angle)
  const grid = new Map(), key = (x, z) => `${Math.floor(x / 8)},${Math.floor(z / 8)}`, sum = size.map(() => [0, 0, 0]), rims = [], near = lines.map(() => [0, 0]);
  lines.forEach((l, q) => { const n = Math.ceil(Math.hypot(l[2] - l[0], l[3] - l[1]) / 4) || 1, put = new Set(); for (let k = 0; k <= n; k++) for (const u of [-8, 0, 8]) for (const v of [-8, 0, 8]) put.add(key(l[0] + (l[2] - l[0]) * k / n + u, l[1] + (l[3] - l[1]) * k / n + v)); for (const k of put) { if (!grid.has(k)) grid.set(k, []); grid.get(k).push(q); } });
  /** The line nearest to a place, within REACH, or -1; and the one that stands for it and its kin. */
  const nearest = (x, z, ok = () => true) => { let best = -1, least = REACH; for (const q of grid.get(key(x, z)) ?? []) { if (!ok(q)) continue; const d = off(lines[q], x, z); if (d < least) { least = d; best = q; } } return best; };
  const sideOf = (t, k) => [0, 2].map(d => `${Math.round(t[(k + d) % 6] * 100)},${Math.round(t[(k + d + 1) % 6] * 100)}`).sort().join(), shared = new Map(); // a side of two triangles is no edge
  for (const t of tris) for (let k = 0; k < 6; k += 2) { const e = sideOf(t, k); shared.set(e, (shared.get(e) ?? 0) + 1); }
  for (const t of tris) for (let k = 0; k < 6; k += 2) {
    if (shared.get(sideOf(t, k)) > 1) continue; const ax = t[k], az = t[k + 1], bx = t[(k + 2) % 6], bz = t[(k + 3) % 6], l = Math.hypot(bx - ax, bz - az); if (l < 0.3) continue;
    const mx = (ax + bx) / 2, mz = (az + bz) / 2, nx = (bz - az) / l * 1.5 * CELL, nz = -(bx - ax) / l * 1.5 * CELL, one = part[cell(mx + nx, mz + nz)] ?? 0, two = part[cell(mx - nx, mz - nz)] ?? 0;
    if (!one === !two) continue; const a = turnOf(bx - ax, bz - az), s = sum[one || two]; s[0] += l * Math.cos(4 * a); s[1] += l * Math.sin(4 * a); s[2] += l; rims.push([mx, mz, a, l]);
    const q = nearest(mx, mz); if (q < 0) continue; const g = a - turnOf(lines[q][2] - lines[q][0], lines[q][3] - lines[q][1]);
    if (Math.cos(2 * g) > 0.85) { near[q][0] += l * Math.cos(2 * g); near[q][1] += l * Math.sin(2 * g); }
  }
  const own = sum.map(([c, s, l]) => ({ turn: Math.atan2(s, c) / 4, straight: l > 0 && Math.hypot(c, s) / l >= STRAIGHT, alike: l > 0 ? Math.hypot(c, s) / l : 0 }));
  const along = lines.map((l, q) => turnOf(l[2] - l[0], l[3] - l[1]) + Math.atan2(near[q][1], near[q][0]) / 2);
  // lines that meet and run nearly one way are one: the joints turn at a bend, not at each point of the map
  const apart = (a, b) => { const d = Math.abs(a - b) % Math.PI; return Math.min(d, Math.PI - d); }, kin = lines.map((_, q) => q), all = lines.map((_, q) => [q]), ends = new Map(), meets = [];
  lines.forEach((l, q) => { for (const k of [`${l[0]},${l[1]}`, `${l[2]},${l[3]}`]) { for (const o of ends.get(k) ?? []) meets.push([apart(along[o], along[q]), o, q]); ends.set(k, [...ends.get(k) ?? [], q]); } });
  for (const [, o, q] of meets.sort((a, b) => a[0] - b[0])) {
    const [i, j] = [kin[o], kin[q]]; if (i === j || all[i].some(a => all[j].some(b => apart(along[a], along[b]) > BEND))) continue;
    for (const k of all[j]) kin[k] = i; all[i].push(...all[j]); all[j] = null;
  }
  const ways = all.map(a => { if (!a) return 0; let c = 0, s = 0; for (const q of a) { const l = Math.hypot(lines[q][2] - lines[q][0], lines[q][3] - lines[q][1]); c += l * Math.cos(2 * along[q]); s += l * Math.sin(2 * along[q]); } return Math.atan2(s, c) / 2; });
  const steps = (l, f) => { const n = Math.ceil(Math.hypot(l[2] - l[0], l[3] - l[1]) / CELL) || 1; for (let k = 0; k <= n; k++) f(l[0] + (l[2] - l[0]) * k / n, l[1] + (l[3] - l[1]) * k / n, CELL); };
  const onIt = new Map(), pair = (id, q) => id * lines.length + q; lines.forEach((l, q) => steps(l, (x, z, d) => { const id = part[cell(x, z)]; if (id) { const k = pair(id, kin[q]); onIt.set(k, (onIt.get(k) ?? 0) + d); } }));
  // a round piece that is no longer than a few slabs (the ring of a medallion) has no way at all
  const box = size.map(() => [Infinity, Infinity, -Infinity, -Infinity]); for (let c = 0; c < part.length; c++) if (part[c]) { const b = box[part[c]], i = c % W, j = Math.floor(c / W); b[0] = Math.min(b[0], i); b[1] = Math.min(b[1], j); b[2] = Math.max(b[2], i); b[3] = Math.max(b[3], j); }
  const plate = own.map(({ alike }, id) => { const [w, h] = [box[id][2] - box[id][0], box[id][3] - box[id][1]]; return alike < ROUND && Math.max(w, h) * CELL < PLATE && Math.min(w, h) > 0.8 * Math.max(w, h); });
  /** The line whose way the piece `id` has at (x, z), or -1: one that only crosses it says nothing. */
  const lineAt = (x, z, id) => { const q = nearest(x, z, o => onIt.get(pair(id, kin[o])) >= Math.max(ALONG, 4 * half[kin[o]])); return q < 0 ? q : kin[q]; };

  /** The cell of a walk at (x, z) or beside it, or -1. */
  const on = (x, z) => { for (const d of [0, CELL, 2 * CELL]) for (const [u, v] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]]) { const c = cell(x + u * d, z + v * d); if (part[c] > 0) return c; } return -1; };

  // broad paving: what hangs together of it has one way, that of its edges, or where those run all ways (a round place) that of the longest line on it
  const CORNER = WIDE * Math.SQRT1_2 + CELL, wide = new Int32Array(W * H), places = [null];
  for (let s = 0; s < part.length; s++) {
    if (!part[s] || wide[s] || core[s] > CORNER || own[part[s]].straight) continue; const id = places.length, place = [0, 0, 0]; places.push(place); wide[s] = id; stack.push(s);
    while (stack.length) { const c = stack.pop(); for (const n of [c - 1, c + 1, c - W, c + W]) if (part[n] && !wide[n] && core[n] <= CORNER) { wide[n] = id; stack.push(n); } }
  }
  for (const [mx, mz, a, l] of rims) { const s = places[wide[on(mx, mz)]]; if (s) { s[0] += l * Math.cos(4 * a); s[1] += l * Math.sin(4 * a); s[2] += l; } }
  // one whose edges run all ways is a round place only when it is larger across than a walk: else it is a walk that bends, and follows its lines
  const across = places.map(() => 0); for (let c = 0; c < part.length; c++) if (wide[c]) across[wide[c]] = Math.max(across[wide[c]], 2 * edge[c]);
  const ordered = ([c, s, l]) => l > 0 && Math.hypot(c, s) / l >= ROUND; for (let c = 0; c < part.length; c++) if (wide[c] && !ordered(places[wide[c]]) && across[wide[c]] < ROUNDEL) wide[c] = 0;
  const long = places.map(() => new Map()), girth = all.map(() => []);
  lines.forEach((l, q) => steps(l, (x, z) => { const c = cell(x, z); if (wide[c]) long[wide[c]].set(kin[q], (long[wide[c]].get(kin[q]) ?? 0) + 1); else if (part[c]) girth[kin[q]].push(edge[c]); }));
  const grids = places.map((p, i) => (!p ? 0 : code(ordered(p) ? Math.atan2(p[1], p[0]) / 4 : ways[[...long[i]].sort((a, b) => b[1] - a[1])[0]?.[0]] ?? Math.atan2(p[1], p[0]) / 4, true)));
  const half = girth.map(g => g.sort((a, b) => a - b)[g.length >> 1] ?? 1); // metres from the middle of a walk to its edge
  /** Metres of the piece `id` from (x, z) the way `a` and back, 8 at the most each. */
  const run = (x, z, a, id) => { let n = 0; for (const s of [1, -1]) for (let d = CELL; d <= 8; d += CELL) { if (part[cell(x + s * d * Math.cos(a), z - s * d * Math.sin(a))] !== id) break; n += CELL; } return n; };
  const longer = (x, z, a, id) => run(x, z, a, id) >= run(x, z, a + Math.PI / 2, id), runs = size.map(() => [0, 0]); // how much of a piece is longer the way of its edges, and how much across it
  for (let j = 0; j < H; j += 3) for (let i = 0; i < W; i += 3) { const id = part[j * W + i]; if (id) runs[id][longer(x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL, own[id].turn, id) ? 0 : 1]++; }
  const most = size.map(() => 0); for (let c = 0; c < part.length; c++) if (part[c]) most[part[c]] += core[c] <= CORNER ? 1 : -1; // a piece of straight runs is broad or narrow as most of it is
  edge = core = null;

  // where the walks of two ways meet, each ends at its last joint before the place. knots: [line, x, z, from, to], in its slabs along it; what lies between is one slab
  const unit = ways.map(a => { const d = Math.round(a * 180 / Math.PI / STEP) * STEP * Math.PI / 180; return [Math.cos(d), -Math.sin(d)]; }), slabAt = (q, x, z) => (x * unit[q][0] + z * unit[q][1]) / SLAB;
  const knots = [], tile = new Map(), arms = new Map();
  const knot = (q, x, z, from, to) => { const k = [q, x, z, from, to]; knots.push(k); for (const u of [-8, 0, 8]) for (const v of [-8, 0, 8]) { const g = key(x + u, z + v); if (!tile.has(g)) tile.set(g, []); tile.get(g).push(k); } return k; };
  lines.forEach((l, q) => { for (const [x, z, a, b] of [l, [l[2], l[3], l[0], l[1]]]) { const k = `${x},${z}`; if (!arms.has(k)) arms.set(k, { x, z, of: [] }); arms.get(k).of.push([kin[q], Math.atan2(b - z, a - x)]); } });
  for (const { x, z, of } of arms.values()) for (const q of new Set(of.map(a => a[0]))) {
    let r = -1; const mine = of.filter(a => a[0] === q);
    for (const [o, b] of of) {
      if (o === q) continue; const between = Math.min(...mine.map(([, a]) => Math.acos(Math.max(-1, Math.min(1, Math.cos(a - b)))))), bend = of.length === 2 && between > 2 * Math.PI / 3; // a bend, or a fork
      r = Math.max(r, half[q] / Math.tan(Math.max(between, 0.35) / 2), bend ? 0 : half[o]);
    }
    if (r >= 0) { const t = slabAt(q, x, z); r = Math.min(r, 5) / SLAB; knot(q, x, z, Math.floor(t - r), Math.ceil(t + r)); }
  }
  // a walk that comes to broad paving ends at its last whole joint before it, and what lies past that joint is broad already: mouths, `side` 1 where the paving lies up the line
  const mouths = new Map();
  lines.forEach((l, q) => { let was = null; steps(l, (x, z) => {
    const c = cell(x, z), is = part[c] ? wide[c] : null; if (is === null || was?.of !== part[c]) was = null; // a band of brick between them parts them
    if (is !== null && was !== null && !is !== !was.is) { const t = slabAt(kin[q], x, z), side = Math.sign(slabAt(kin[q], l[2], l[3]) - slabAt(kin[q], l[0], l[1])) * (is ? 1 : -1), at = side > 0 ? Math.floor(t) : Math.ceil(t), k = knot(kin[q], x, z, at, at); mouths.set(k, { side, id: is || was.is, of: part[c] }); }
    was = is === null ? null : { is, of: part[c] };
  }); });
  const MOUTH = 1.2; // slabs past that joint in which it decides
  /** The mouth of a walk that decides at (x, z), in the cell `c`: [whether the paving has the place, its line, the paving]. */
  const mouthAt = (x, z, c) => { for (const k of knotsBy(x, z)) { const m = mouths.get(k); if (m?.of !== part[c]) continue; const [q, kx, kz, at] = k, t = (slabAt(q, x, z) - at) * m.side, [ux, uz] = unit[q], b = Math.abs((x - kx) * -uz + (z - kz) * ux); if (b < 2 * half[q] + 2 * CELL && Math.abs(t) < MOUTH && t > INSIDE / SLAB === !wide[c]) return [!wide[c], q, m.id]; } return null; };
  const knotsBy = (x, z) => tile.get(key(x, z)) ?? [], within = ([q, kx, kz, from, to], x, z) => { const t = slabAt(q, x, z); return t > from + INSIDE / SLAB && t < to - INSIDE / SLAB && Math.hypot(x - kx, z - kz) < (to - from) * SLAB + 3; };

  return {
    pieces: size.length - 1, places: places.length - 1,
    /** The number of the way at (x, z). */
    wayAt(x, z) {
      const c = on(x, z); if (c < 0 || size[part[c]] * CELL * CELL < LEAST || plate[part[c]]) return NONE; const mouth = mouthAt(x, z, c); if (mouth) return mouth[0] ? grids[mouth[2]] : code(ways[mouth[1]], false); if (wide[c]) return grids[wide[c]];
      const { turn, straight, alike } = own[part[c]], [length, breadth] = runs[part[c]], few = Math.min(length, breadth) < 0.3 * (length + breadth); // an arm that is little of a straight piece goes with it
      const broad = straight && most[part[c]] > 0, q = broad || (straight && few) ? -1 : lineAt(x, z, part[c]);
      if (q >= 0) return knotsBy(x, z).some(k => k[0] === q && within(k, x, z)) ? NONE : code(ways[q], false);
      if (alike < NO_RUN) return NONE;
      return code((broad || (few ? length >= breadth : longer(x, z, turn, part[c]))) ? turn : turn + Math.PI / 2, broad);
    },
    /** The lines across the walks near the corners `p` where the way can change: [a, b, c], for a x + b z = c. */
    cuts(p) {
      const out = [], seen = new Set(), lo = [0, 1].map(k => Math.min(...p.map(c => c[k]))), hi = [0, 1].map(k => Math.max(...p.map(c => c[k])));
      for (let x = lo[0]; x < hi[0] + 8; x += 8) for (let z = lo[1]; z < hi[1] + 8; z += 8) for (const k of knotsBy(Math.min(x, hi[0]), Math.min(z, hi[1]))) {
        if (seen.has(k)) continue; seen.add(k); const [q, kx, kz, from, to] = k, far = (to - from) * SLAB + 3; if (kx < lo[0] - far || kx > hi[0] + far || kz < lo[1] - far || kz > hi[1] + far) continue;
        for (const c of mouths.has(k) ? [from * SLAB + mouths.get(k).side * INSIDE] : [from * SLAB + INSIDE, to * SLAB - INSIDE]) out.push([...unit[q], c]);
      }
      return out;
    },
  };
}

const WHOLE = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], middle = t => [0, 1, 2].map(k => (t[0][k] + t[1][k] + t[2][k]) / 3);
/** Whether the shares `m` lie in the piece `t`. */
const holds = (t, m) => { const side = [0, 1, 2].map(k => { const a = t[k], b = t[(k + 1) % 3]; return (b[0] - a[0]) * (m[1] - a[1]) - (b[1] - a[1]) * (m[0] - a[0]); }); return Math.min(...side) >= -1e-9 || Math.max(...side) <= 1e-9; };
/** The triangle of the corners `p` ([x, z] each) in pieces that each have one way: [[three corners, each three shares of the first ones], way]. It is cut only where the way changes. */
export function byWay(walks, p) {
  const at = b => [0, 1].map(k => b[0] * p[0][k] + b[1] * p[1][k] + b[2] * p[2][k]), wayOf = t => walks.wayAt(...at(middle(t)));
  const cut = lines => lines.reduce((out, [a, b, c]) => out.flatMap(t => {
    const d = t.map(s => { const [x, z] = at(s); return a * x + b * z - c; }); if (Math.min(...d) > -0.01 || Math.max(...d) < 0.01) return [t];
    const lone = [0, 1, 2].find(k => d[k] > 0 !== d[(k + 1) % 3] > 0 && d[k] > 0 !== d[(k + 2) % 3] > 0), [A, B, C] = [0, 1, 2].map(k => t[(lone + k) % 3]), [da, db, dc] = [0, 1, 2].map(k => d[(lone + k) % 3]);
    const D = A.map((v, k) => v + (B[k] - v) * da / (da - db)), E = A.map((v, k) => v + (C[k] - v) * da / (da - dc));
    return [[A, D, E], [D, B, C], [D, C, E]];
  }), [WHOLE]);
  let lines = walks.cuts(p), out = cut(lines), ways = out.map(wayOf); if (ways.every(w => w === ways[0])) return [[WHOLE, ways[0]]];
  const said = out.map((t, i) => [middle(t), ways[i]]); // a cut that no change of the way needs goes: each piece costs points
  for (const l of [...lines]) { const fewer = lines.filter(k => k !== l), t = cut(fewer); if (t.length < out.length && t.every(q => { const own = said.filter(([m]) => holds(q, m)); return own.every(([, w]) => w === own[0][1]); })) { lines = fewer; out = t; } }
  return out.map(t => [t, said.find(([m]) => holds(t, m))?.[1] ?? wayOf(t)]);
}
