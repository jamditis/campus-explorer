// One walking surface (#582, #241): in the site build (site.sh), where two sources' walks stop short of each other, leave
// a narrow leftover between them, stand sideways or a step apart, or keep only their two rims, the walk is rebuilt from
// one good cross-section to the next (walks.mjs). Everything paved inside the strip's outline goes out of every tile,
// with the beds and lawn caps laid on it (volume.mjs cutVolume), and the strip is added to the walk's own primitive, in
// its material. Then joint lines that no longer lie on their own slab go, and paving that another source's paving covers
// or flickers with goes (one owner for each place). Roads, stairs, walls and drops are never bridged: those stretches are listed. Runs on
// the committed tiles' copies in _site before pave_ground.mjs, which then puts the ground under the new surface.
//   node join_walks.mjs MODELS_DIR PATHS.json [REPORT.json]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { FLAT, FLUSH, inside, kind, LAID_ON, reach, REACH as LAID, refine, TERRAIN_PAVING, TERRAIN_REACH, TopIndex, upness } from './pave.mjs';
import { apron, closings, CELL, corners, faces, lawn, leftovers, ring, routes, seam, section, setStrip, sourceOf, stations, strips } from './walks.mjs';
import { cutVolume, inset, region } from './volume.mjs';
import { boxMeets, rewrite, toModel } from './glbcut.mjs';
import { keepShared, sharedRefs } from './tex.mjs';
import { meet, sumCells } from './cells.mjs';

const [dir, pathsFile, report] = process.argv.slice(2);
if (!dir || !pathsFile) { console.error('usage: node join_walks.mjs MODELS_DIR PATHS.json [REPORT.json]'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort();
const t0 = Date.now(), say = s => console.log(`walks: ${s} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);

const LINES = m => /groove|joint_dark|walk_joint/i.test(m.mat); // joint lines drawn on a slab
const PLANT = /^Tree_|shrub|hedge|weeds|grass|reed/i;
const STAIR = /stair|step|tread|riser/i;
const BANK = 0.5; // metres more over a strip that a bank or a lawn cap on it is cut away
const OVERLAP = 0.02; // metres a strip lies over what it meets: a tile stores a cut corner up to its grid's step off the line
const WALK_CURB = /walk.*curb|curb.*(walk|joint)/i; // the curb an old walk carries along its edge, and the joints drawn on it
const FINE = 0.01; // metres: the widest step of a tile's grid a strip's corners are stored on (OVERLAP covers it)
const BELOW = 0.6, ABOVE = LAID, CLEAR = 1.8; // metres: what a strip's outline cuts under and over it; headroom a strip needs

const paths = JSON.parse(readFileSync(pathsFile, 'utf8')), lines = routes(paths).map(stations);
const SIGHT = 12; // metres each side of a route: the ground a walker looks at close by
const NEAR = 4, nearKey = (x, y) => (Math.floor(x / NEAR) + 1e5) * 4e5 + Math.floor(y / NEAR) + 1e5, near = new Set();
for (const S of lines) for (const { x, y } of S) for (let dx = -SIGHT; dx <= SIGHT; dx += NEAR) for (let dy = -SIGHT; dy <= SIGHT; dy += NEAR) near.add(nearKey(x + dx, y + dy));
const nearSums = sumCells(near), meetsRoute = (a, b, c) => {
  const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / NEAR), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / NEAR);
  const y0 = Math.floor(Math.min(a[1], b[1], c[1]) / NEAR), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / NEAR);
  if ((x1 - x0 + 1) * (y1 - y0 + 1) > 4000) return true;
  return meet(nearSums, x0, x1, y0, y1);
};

function* prims(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    for (const prim of mesh.listPrimitives()) if (prim.getMode() === 4 && prim.getIndices()) {
      const m = prim.getMaterial(), cat = m?.getExtras()?.cat ?? '', o = { mesh: mesh.getName(), mat: m?.getName() ?? '', cat };
      yield { node, mesh, prim, what: LINES(o) && !WALK_CURB.test(o.mesh) ? 'line' : kind(o.mesh, o.mat, cat), ...o };
    }
  }
}
const points = (w, pos) => { const p = [0, 0, 0]; return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))); };

// 1. the paving near the routes, what is laid on it for good (beds, lawn caps), and everything else that stands there
const paving = new TopIndex(), laid = new TopIndex(), ground = new TopIndex(), solid = [];
const owners = new Map();
for (const f of files) {
  const doc = await io.read(`${dir}/${f}`);
  for (const q of prims(doc)) {
    if (q.what === 'line') continue;
    const over = q.what === 'soft' && (q.cat === 'mulch' || LAID_ON.test(`${q.mesh} ${q.mat}`));
    const P = points(q.node.getWorldMatrix(), q.prim.getAttribute('POSITION')), ix = q.prim.getIndices().getArray(), key = `${f}|${q.mesh}|${q.mat}`;
    if (!owners.has(key)) owners.set(key, { key, file: f, mesh: q.mesh, mat: q.mat, source: sourceOf(f, q.mesh), cat: q.cat, road: q.cat === 'asphalt', osm: /^Footpaths_OSM/.test(q.mesh), brick: q.cat === 'brick' });
    for (let t = 0; t < ix.length; t += 3) {
      const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
      if (!meetsRoute(a, b, c)) continue;
      if (q.what === 'paving') paving.add(a, b, c, owners.get(key));
      else if (over) laid.add(a, b, c, key);
      else if (q.what === 'soft') { // the far field's ground, in triangles up to kilometres wide, is not looked under
        if (Math.max(a[0], b[0], c[0]) - Math.min(a[0], b[0], c[0]) < 40 && Math.max(a[1], b[1], c[1]) - Math.min(a[1], b[1], c[1]) < 40) ground.add(a, b, c, key);
      }
      else if (!PLANT.test(q.mesh) && (upness(a, b, c) < FLAT || STAIR.test(q.mesh))) solid.push([a, b, c, STAIR.test(q.mesh), q.mesh]);
    }
  }
}
say(`${paving.t.length} paving triangles near ${lines.length} routes`);

// 2. the strips, each seen by the routes after it as the paving there
const laidStrips = [], left = [], strip = new TopIndex(0);
const at = (x, y) => {
  const s = strip.at(x, y);
  if (s[0] !== null) return s;
  const p = paving.at(x, y);
  if (p[0] === null) return p;
  const over = laid.top(x, y);
  return over !== null && over > p[0] + FLUSH && over < p[0] + ABOVE ? [null, null] : p;
};
const solidAt = new Map();
solid.forEach((s, i) => {
  const [a, b, c] = s;
  for (let x = Math.floor(Math.min(a[0], b[0], c[0]) / NEAR); x <= Math.max(a[0], b[0], c[0]) / NEAR; x++) for (let y = Math.floor(Math.min(a[1], b[1], c[1]) / NEAR); y <= Math.max(a[1], b[1], c[1]) / NEAR; y++) {
    const k = nearKey(x * NEAR, y * NEAR);
    if (near.has(k)) solidAt.set(k, solidAt.get(k) ?? []).get(k).push(i);
  }
});
// what stands in a strip's way: a wall or a stair with a point inside it, between its surface and head height
function blocked(reg, z0, z1) {
  const seen = new Set();
  for (let x = Math.floor(reg.bx[0] / NEAR); x <= reg.bx[2] / NEAR; x++) for (let y = Math.floor(reg.bx[1] / NEAR); y <= reg.bx[3] / NEAR; y++) for (const i of solidAt.get(nearKey(x * NEAR, y * NEAR)) ?? []) {
    if (seen.has(i)) continue;
    seen.add(i);
    const [a, b, c, stair, name] = solid[i], lo = stair ? z0 - BELOW : z1 + 0.25, hi = z1 + CLEAR;
    if (Math.max(a[2], b[2], c[2]) < lo || Math.min(a[2], b[2], c[2]) > hi) continue;
    const n = Math.min(40, Math.ceil(Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(b[0] - c[0], b[1] - c[1]), Math.hypot(a[0] - c[0], a[1] - c[1])) / 0.3)) || 1;
    for (let u = 0; u <= n; u++) for (let v = 0; u + v <= n; v++) {
      const p = [0, 1, 2].map(k => (u * a[k] + v * b[k] + (n - u - v) * c[k]) / n);
      if (p[2] > lo && p[2] < hi && reg.within(p[0], p[1])) return name;
    }
  }
  return null;
}
const lay = list => {
  let n = 0;
  for (const s of list) {
    // a jog is the scripted ground's own (two of its plan's walks laid over each other); one strip sees to it
    if (s.why === 'jog' && (!TERRAIN_PAVING.test(s.owner.mesh) || strip.top((s.lo[1][0] + s.hi[1][0]) / 2, (s.lo[1][1] + s.hi[1][1]) / 2) !== null)) continue;
    const r = ring(s), z = [...s.lo, ...s.hi].map(p => p[2]), z0 = Math.min(...z), z1 = Math.max(...z);
    if (!r) { left.push({ why: `${s.why}: the route turns back`, at: s.lo[0] }); continue; }
    const reg = region(r), by = blocked(region(insetEnds(s)), z0, z1);
    if (by) { left.push({ why: `${s.why}: ${by} in the way`, at: s.lo[0] }); continue; }
    s.faces = faces(s); s.reg = region(inset(r, OVERLAP)); s.z = [z0 - BELOW, z1 + ABOVE];
    laidStrips.push(s);
    n++;
    for (const [o, tris] of s.faces) for (const [a, b, c] of tris) strip.add(a, b, c, o);
  }
  return n;
};
// the corners of junctions with no paving on them come last
const round = corners(paths).filter(([[x, y]]) => at(x, y)[0] === null).map(([, l]) => stations(l));
for (const S of [...lines, ...round]) {
  if (S.length < 2) continue;
  const cut = () => strips(S, S.map(s => section(s, at)));
  let got = cut();
  if (lay(got.strips.filter(s => s.why === 'rims'))) got = cut();
  left.push(...got.left);
  if (lay(got.strips.filter(s => s.why !== 'rims' && s.why !== 'slit'))) got = cut();
  lay(got.strips.filter(s => s.why === 'slit'));
}
// places the rules above do not reach: ragged edges, rims and curbs that stand along a good walk (walk_strips.json)
const set = JSON.parse(readFileSync(new URL('walk_strips.json', import.meta.url), 'utf8'));
for (const f of set.strips) {
  // its material is the walk's own, not that of an old OSM walk over it
  const owners = f.right.flatMap(([x, y], k) => [0.5, 0.3, 0.7].map(t => at(x + (f.left[k][0] - x) * t, y + (f.left[k][1] - y) * t)[1])).filter(Boolean);
  const owner = owners.find(o => !o.osm);
  if (!owner) throw new Error(`walk_strips.json, ${f.name}: no walk under it`);
  const height = (x, y) => at(x, y)[0], s = setStrip(f, owner, height);
  s.ends = closings(s, height);
  if (!lay([s])) throw new Error(`walk_strips.json, ${f.name}: ${left.at(-1).why}`);
}
/** The strip's outline 0.3 m in from its sides, so a wall along a walk's edge is not in its way. */
function insetEnds({ lo, hi }) {
  const m = (p, q) => { const t = Math.min(0.4, 0.3 / Math.hypot(q[0] - p[0], q[1] - p[1])); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; };
  return [...lo.map((p, k) => m(p, hi[k])), ...hi.map((p, k) => m(p, lo[k])).reverse()];
}
const count = l => Object.entries(l.reduce((c, s) => ({ ...c, [s.why]: (c[s.why] ?? 0) + 1 }), {})).map(([k, n]) => `${n} ${k}`).join(', ');
say(`${laidStrips.length} strips: ${count(laidStrips)}`);
if (report) writeFileSync(report, JSON.stringify({ strips: laidStrips.map(s => ({ why: s.why, owner: s.owner.key, lo: s.lo, hi: s.hi })), left }));

// what still shows of the old OSM walks in a band too thin to walk on, beside the walk that replaced them, where
// ground lies close under it
const CLOSE = 0.25, shown = new Set();
const QUARTERS = [[0.25, 0.25], [0.75, 0.25], [0.25, 0.75], [0.75, 0.75]], oldAt = new Set(), seen = new Set();
paving.t.forEach(([a, b, c], i) => {
  if (!paving.label[i].osm) return;
  for (let x = Math.ceil(Math.min(a[0], b[0], c[0]) / CELL - 0.5); (x + 0.5) * CELL <= Math.max(a[0], b[0], c[0]); x++) for (let y = Math.ceil(Math.min(a[1], b[1], c[1]) / CELL - 0.5); (y + 0.5) * CELL <= Math.max(a[1], b[1], c[1]); y++) {
    const k = `${x},${y}`;
    if (seen.has(k)) continue;
    seen.add(k);
    for (const [u, v] of QUARTERS) { // four points a cell, so a band narrower than one is found too (old walk showing past a plaza's edge)
      const X = (x + u) * CELL, Y = (y + v) * CELL;
      if (strip.top(X, Y) !== null) continue;
      const [z, o] = paving.at(X, Y), under = o?.osm ? ground.top(X, Y) : null;
      if (under === null) continue;
      oldAt.add(k);
      if (under > z - CLOSE) { shown.add(k); break; }
    }
  }
});
const routeAt = new Set(lines.flatMap(S => S.map(({ x, y }) => `${Math.floor(x / CELL)},${Math.floor(y / CELL)}`)));
const paved = (i, j) => { const x = (i + 0.5) * CELL, y = (j + 0.5) * CELL; return strip.top(x, y) !== null || paving.at(x, y)[1]?.osm === false; };
const clears = [...leftovers(shown, oldAt, paved, (i, j) => routeAt.has(`${i},${j}`)), ...set.clears.map(c => c.ring)].map(r => ({ reg: region(r), z: [null, null] }));
say(`${clears.length} pieces of leftover old walk`);
// a walk's curb stays only along old walk that stays
const CURB = 0.6, oldStays = (x, y) => paving.at(x, y)[1]?.osm && strip.top(x, y) === null && !clears.some(({ reg }) => reg.within(x, y));
const curbStays = (x, y) => [0, 1, 2, 3, 4, 5, 6, 7].some(k => [CURB / 2, CURB].some(d => oldStays(x + d * Math.cos(k * Math.PI / 4), y + d * Math.sin(k * Math.PI / 4))));

// 3. the tiles: what lies in the strips goes, later strips cut earlier ones, and each strip joins its walk's primitive
const add = new Map();
laidStrips.forEach((s, i) => {
  const later = laidStrips.slice(i + 1).filter(l => boxMeets([s.reg.bx[0], s.reg.bx[1]], [s.reg.bx[2], s.reg.bx[3]], l.reg.bx));
  for (const [o, tris] of s.faces) {
    const pts = { X: [], Y: [], Z: [] };
    for (const p of tris.flat()) { pts.X.push(p[0]); pts.Y.push(p[1]); pts.Z.push(p[2]); }
    let ix = pts.X.map((_, k) => k);
    for (const l of later) ix = cutVolume(pts, [], ix, l.reg, ...l.z).keep;
    if (ix.length) add.set(o.key, [...(add.get(o.key) ?? []), ...ix.map(k => [pts.X[k], pts.Y[k], pts.Z[k]])]);
  }
  if (s.why !== 'slit') for (const [o, t] of [...apron(s), ...(s.ends ?? [])]) {
    const [x, y] = [0, 1].map(k => (t[0][k] + t[2][k]) / 2);
    if (!later.some(l => l.reg.within(x, y))) add.set(o.key, [...(add.get(o.key) ?? []), ...t]);
  }
});
// the hand-set lawn pieces: each joins the lawn named in `into` and takes the place of all soft ground inside its outline
const lawns = set.lawns.map(l => ({ into: l.into, ring: l.ring, tris: lawn(l), reg: region(l.ring), z: [null, null] }));
for (const l of lawns) {
  const fresh = new TopIndex(), m = [0, 1].map(k => l.ring.reduce((s, p) => s + p[k], 0) / l.ring.length);
  for (const t of l.tris) fresh.add(...t);
  const near = (x, y) => { const d = 0.005 / Math.hypot(m[0] - x, m[1] - y); return fresh.top(x + (m[0] - x) * d, y + (m[1] - y) * d); }; // a hair in from the edge
  const closed = seam(l.ring, near, (x, y) => ground.top(x, y), (x, y) => at(x, y)[0] !== null);
  add.set(l.into, [...(add.get(l.into) ?? []), ...l.tris.flat(), ...closed.flat()]);
}
// one owner for each place: a paving triangle goes when other sources' paving covers all of it, from a little over it, or
// flush with it (they would flicker) and before it: any paving before an old OSM walk, a build's own paving before the
// scripted ground's (pave_ground.mjs puts that under it), and of two others the one that lies
// higher over most of the ground they share (a brick band or a scored pad laid on its slab), so one outline shows. A
// built road stays as it is: its paint is in it
const FLUSH_WITH = 0.01, LAYER = 0.002, NEARBY = 0.1, UNDER = 0.5, SPACING = 0.3;
const sinks = o => TERRAIN_PAVING.test(o.mesh) && !o.road, old = o => o.osm || /^Roads_OSM/.test(o.mesh), pairs = new Map(), pairOf = (p, o) => (p.key < o.key ? `${p.key} ${o.key}` : `${o.key} ${p.key}`);
paving.t.forEach(([a, b, c], i) => {
  const o = paving.label[i], [x, y, z] = [0, 1, 2].map(k => (a[k] + b[k] + c[k]) / 3), size = Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
  if (!old(o)) for (const [h, p] of paving.all(x, y)) if (p.source !== o.source && !old(p) && Math.abs(h - z) < NEARBY) pairs.set(pairOf(p, o), (pairs.get(pairOf(p, o)) ?? 0) + Math.sign(h - z) * size * (p.key < o.key ? 1 : -1));
});
const before = (p, o) => (old(p) !== old(o) ? old(o) : sinks(p) !== sinks(o) ? sinks(o) : ((pairs.get(pairOf(p, o)) ?? 0) >= 0) === p.key < o.key);
// (a deck is built of layers on purpose: slats over a frame, a wearing surface over a slab)
const DECK = /deck/i;
const hides = o => (h, p, z) => !(sinks(p) && !sinks(o) && !old(o)) && h < z + UNDER && (h > z + FLUSH_WITH || (h > z - FLUSH_WITH && before(p, o)));
const flickers = o => (h, p, z) => h > z - FLUSH_WITH && h < z + (old(o) ? FLUSH_WITH : LAYER) && before(p, o);
// half metre squares with the paving of more than one source: elsewhere a triangle has no other paving over it
const squares = (a, b, c, over = 0) => [0, 1].flatMap(k => [Math.floor((Math.min(a[k], b[k], c[k]) - over) * 2), Math.floor((Math.max(a[k], b[k], c[k]) + over) * 2)]);
const mixed = (() => {
  let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity]; for (const t of paving.t) { const [l, h, d, u] = squares(...t); x0 = Math.min(x0, l); x1 = Math.max(x1, h); y0 = Math.min(y0, d); y1 = Math.max(y1, u); }
  const w = y1 - y0 + 1, of = new Uint16Array(Math.max(0, (x1 - x0 + 1) * w)), MIXED = 65535, ids = new Map();
  paving.t.forEach((t, i) => {
    const { source } = paving.label[i], id = ids.get(source) ?? ids.set(source, ids.size + 1).get(source), [l, h, d, u] = squares(...t);
    for (let x = l; x <= h; x++) for (let y = d, k = (x - x0) * w + d - y0; y <= u; y++, k++) of[k] = of[k] && of[k] !== id ? MIXED : id;
  });
  /** Whether triangle a, b, c lies on such a square. */
  return (a, b, c) => {
    const [l, h, d, u] = squares(a, b, c, 1e-6);
    for (let x = Math.max(l, x0); x <= Math.min(h, x1); x++) for (let y = Math.max(d, y0), k = (x - x0) * w + y - y0; y <= Math.min(u, y1); y++, k++) if (of[k] === MIXED) return true;
    return false;
  };
})();
/** How much of triangle a, b, c (one of `paving`, or a piece of one) other paving takes as `test` says: 0 none, 1 some, 2 all. `whole`: only whether all of it, so 1 or 0 for less. */
const share = (o, a, b, c, test, whole = false) => {
  if ((o.road && !old(o)) || !mixed(a, b, c)) return 0;
  // `test` takes a height from FLUSH_WITH under the place to UNDER over it
  const others = paving.beside(a, b, c, p => p.source !== o.source, Math.min(a[2], b[2], c[2]) - 2 * FLUSH_WITH, Math.max(a[2], b[2], c[2]) + UNDER + FLUSH_WITH), takes = test(o);
  if (!others.length) return 0;
  const n = Math.max(1, Math.ceil(Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(b[0] - c[0], b[1] - c[1]), Math.hypot(a[0] - c[0], a[1] - c[1])) / SPACING));
  const hair = Math.min(0.02, 0.015 / (n * SPACING));
  let some = false, all = true;
  for (let u = 0; u <= n; u++) for (let v = 0; u + v <= n; v++) {
    // a centimetre at most inside the triangle, so a point on its edge asks for the paving over it, not beside it
    const wa = u / n * (1 - hair) + hair / 3, wb = v / n * (1 - hair) + hair / 3, wc = (n - u - v) / n * (1 - hair) + hair / 3, x = wa * a[0] + wb * b[0] + wc * c[0], y = wa * a[1] + wb * b[1] + wc * c[1], z = wa * a[2] + wb * b[2] + wc * c[2];
    if (others.some(i => { const h = paving.height(i, x, y); return h !== null && takes(h, paving.label[i], z); })) some = true; else all = false;
    if (!all && (some || whole)) return some ? 1 : 0;
  }
  return all ? 2 : 0;
};
// an old OSM walk's band under another paving's edge, TUCK or less past it and well under it: the ground there would be
// drawn down to it, and a dark opening show along the edge (not where a route runs: there it is the way down)
const TUCK = 0.3, TUCKED = 1.5, AROUND = [[0, 0], ...Array.from({ length: 8 }, (_, k) => [TUCK * Math.cos(k * Math.PI / 4), TUCK * Math.sin(k * Math.PI / 4)])];
const wayAt = new Set(lines.flatMap(S => S.flatMap(({ x, y }) => [-1, 0, 1].flatMap(u => [-1, 0, 1].map(v => `${Math.floor(x) + u},${Math.floor(y) + v}`)))));
const tucked = (a, b, c) => ![...inside(a, b, c, true)].some(([x, y]) => wayAt.has(`${Math.floor(x)},${Math.floor(y)}`)) && [...inside(a, b, c, true)].every(([x, y, z]) => AROUND.some(([u, v], k) => paving.all(x + u, y + v).some(([h, p]) => !p.osm && h < z + TUCKED && h > z + (k ? TUCK : FLUSH_WITH))));
let twice = 0, removed = 0, cut = 0, lost = 0, gone = 0;
for (const f of files) {
  const doc = await io.read(`${dir}/${f}`);
  let changed = false;
  for (const q of [...prims(doc)]) {
    const isLine = q.what === 'line', soft = q.what === 'soft' && reach(q.mesh, q.cat) !== TERRAIN_REACH;
    const key = `${f}|${q.mesh}|${q.mat}`, more = add.get(key);
    const curb = WALK_CURB.test(q.mesh), osm = isLine || curb || /^Footpaths_OSM/.test(q.mesh);
    const walked = isLine || soft || curb || q.what === 'paving', bare = curb || (q.what === 'soft' && !PLANT.test(q.mesh));
    if (!walked && !(bare && lawns.length)) continue;
    const w = q.node.getWorldMatrix(), P = points(w, q.prim.getAttribute('POSITION')), n = P.length;
    const lo = [Infinity, Infinity], hi = [-Infinity, -Infinity];
    for (const p of P) for (const k of [0, 1]) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); }
    const pts = { X: P.map(p => p[0]), Y: P.map(p => p[1]), Z: P.map(p => p[2]) }, owner = owners.get(key);
    let tris = Array.from(q.prim.getIndices().getArray()), added = [];
    const before = tris.length;
    let touched = false;
    // paving that other paving flickers with over a part of it is split there first, so only that part goes
    if (q.what === 'paving' && owner && !DECK.test(q.mesh)) {
      const r = refine(pts, tris, (a, b, c) => meetsRoute(a, b, c) && upness(a, b, c) >= FLAT && share(owner, a, b, c, flickers) === 1);
      if (r.added.length) { tris = r.tris; added = r.added; touched = true; }
    }
    for (const s of [...(walked ? laidStrips : []), ...(osm && !curb ? clears : []), ...(bare ? lawns : [])]) if (boxMeets(lo, hi, s.reg.bx)) {
      if (curb || isLine) { // small parts go whole, by their middles
        const keep = [];
        for (let t = 0; t < tris.length; t += 3) {
          const m = k => (pts[k][tris[t]] + pts[k][tris[t + 1]] + pts[k][tris[t + 2]]) / 3;
          if (s.reg.within(m('X'), m('Y')) && (s.z[0] === null || (m('Z') > s.z[0] && m('Z') < s.z[1]))) removed++; else keep.push(...tris.slice(t, t + 3));
        }
        if (keep.length < tris.length) { tris = keep; touched = true; }
        continue;
      }
      const r = cutVolume(pts, added, tris, s.reg, s.z[0], soft && s.z[1] !== null ? s.z[1] + BANK : s.z[1]);
      if (r.removed || r.cut) { tris = r.keep; removed += r.removed; cut += r.cut; touched = true; }
    }
    if (curb) {
      const keep = [];
      for (let t = 0; t < tris.length; t += 3) {
        const m = k => (pts[k][tris[t]] + pts[k][tris[t + 1]] + pts[k][tris[t + 2]]) / 3;
        if (near.has(nearKey(m('X'), m('Y'))) && !curbStays(m('X'), m('Y'))) removed++; else keep.push(...tris.slice(t, t + 3));
      }
      if (keep.length < tris.length) { tris = keep; touched = true; }
    }
    if (q.what === 'paving' && !DECK.test(q.mesh)) {
      const P3 = i => [pts.X[i], pts.Y[i], pts.Z[i]], keep = [];
      for (let t = 0; t < tris.length; t += 3) {
        const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]];
        const T = [P3(a), P3(b), P3(c)];
        if (owner && meetsRoute(...T) && ((upness(...T) >= FLAT && share(owner, ...T, hides, true) === 2) || (owner.osm && tucked(...T)))) twice++;
        else keep.push(a, b, c);
      }
      if (keep.length < tris.length) { tris = keep; touched = true; }
    }
    if (isLine) { // a joint line stays only where it lies on its own tile's slab
      const keep = [];
      for (let t = 0; t < tris.length; t += 3) {
        const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]], m = k => (pts[k][a] + pts[k][b] + pts[k][c]) / 3;
        const [z, o] = strip.top(m('X'), m('Y')) !== null ? [null, null] : paving.at(m('X'), m('Y'));
        if (meetsRoute(...[a, b, c].map(i => [pts.X[i], pts.Y[i]])) && (z === null || o.file !== f || Math.abs(z - m('Z')) > 0.05)) lost++;
        else keep.push(a, b, c);
      }
      if (keep.length < tris.length) { tris = keep; touched = true; }
    }
    if (!touched && !more) continue;
    changed = true;
    if (!tris.length && !more) { q.mesh; q.node.getMesh().removePrimitive(q.prim); q.prim.dispose(); gone++; continue; }
    own(doc, q);
    if (touched) rewrite(q.prim, n, added, tris.length ? tris : Array.from({ length: before }, () => 0).slice(0, 3));
    if (more) { append(q.prim, w, more); add.delete(key); }
  }
  if (!changed) continue;
  for (const mesh of doc.getRoot().listMeshes()) if (!mesh.listPrimitives().length) mesh.dispose();
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
if (add.size) throw new Error(`walks: no primitive for ${[...add.keys()].join(', ')}`);
say(`${removed} triangles removed and ${cut} cut inside strips, ${twice} under other paving, ${lost} joint lines off their slab, ${gone} empty parts`);
for (const [why, n] of Object.entries(left.reduce((c, l) => ({ ...c, [l.why]: (c[l.why] ?? 0) + 1 }), {})).sort((a, b) => b[1] - a[1])) console.log(`walks: left ${n}: ${why}`);

/** A mesh that two nodes share is changed for this node only: it gets a copy of its own first. */
function own(doc, q) {
  const mesh = q.node.getMesh();
  if (mesh.listParents().filter(x => x.propertyType === 'Node').length < 2) return;
  const copy = doc.createMesh(mesh.getName()).setExtras(mesh.getExtras());
  for (const p of mesh.listPrimitives()) { const c = p === q.prim ? p.clone() : p; copy.addPrimitive(c); if (p === q.prim) q.prim = c; }
  q.node.setMesh(copy);
}

/** Triangles of model-frame corners `T` (three in a row, facing up) at the end of `prim`. Its positions stay in their
 * compact type when the new corners fit its range and its steps are FINE or less; they become floats otherwise. */
function append(prim, w, T) {
  // triangles that meet share a corner, with the mean of their normals; a face down keeps its own
  const P = [], N = [], order = [], at = new Map();
  for (let t = 0; t < T.length; t += 3) {
    const [p, q, r] = [T[t], T[t + 1], T[t + 2]], u = q.map((v, k) => v - p[k]), v = r.map((x, k) => x - p[k]);
    const nrm = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...nrm) || 1, up = nrm[2] / l > 0.5;
    for (const c of [p, q, r]) {
      const key = `${c.map(x => Math.round(x * 1000))},${up || nrm.map(x => Math.round(x / l * 20))}`;
      if (!at.has(key)) { at.set(key, P.length); P.push(c); N.push([0, 0, 0]); }
      const i = at.get(key);
      order.push(i);
      nrm.forEach((x, k) => { N[i][k] += x; });
    }
  }
  const pos = prim.getAttribute('POSITION'), n = pos.getCount(), inv = inverse(w), all = new Float32Array(3 * (n + P.length)), e = [0, 0, 0];
  for (let i = 0; i < n; i++) all.set(pos.getElement(i, e), 3 * i);
  P.forEach(([x, y, z], i) => all.set(inv([x, z, -y]), 3 * (n + i)));
  const set = (sem, a) => { const old = prim.getAttribute(sem); prim.setAttribute(sem, a); if (!old.listParents().some(x => x.propertyType !== 'Root')) old.dispose(); };
  for (const sem of prim.listSemantics()) {
    const old = prim.getAttribute(sem), size = old.getElementSize();
    if (sem === 'POSITION') {
      const T = old.getArray().constructor, max = 2 ** (8 * T.BYTES_PER_ELEMENT - 1) - 1, scale = Math.hypot(w[0], w[1], w[2]);
      if (old.getNormalized() && T === Int16Array && scale / max <= FINE && all.every(v => v >= -1 && v <= 1)) {
        const arr = new T(3 * (n + P.length)), a = old.clone();
        arr.set(old.getArray()); a.setArray(arr);
        for (let i = n; i < n + P.length; i++) a.setElement(i, [all[3 * i], all[3 * i + 1], all[3 * i + 2]]);
        set(sem, a);
      } else set(sem, old.clone().setNormalized(false).setArray(all));
      continue;
    }
    const arr = new (old.getArray().constructor)(size * (n + P.length)), a = old.clone();
    arr.set(old.getArray()); a.setArray(arr);
    N.forEach((nrm, i) => {
      // a normal in the node's space: the transpose of its 3x3 (a node's scale here is the same on every axis)
      const l = Math.hypot(...nrm) || 1, g = [nrm[0] / l, nrm[2] / l, -nrm[1] / l], d = [0, 1, 2].map(k => w[4 * k] * g[0] + w[4 * k + 1] * g[1] + w[4 * k + 2] * g[2]), dl = Math.hypot(...d);
      a.setElement(n + i, sem === 'NORMAL' ? d.map(x => x / dl) : new Array(size).fill(sem.startsWith('COLOR') ? 1 : 0));
    });
    set(sem, a);
  }
  const ix = prim.getIndices(), old = ix.getArray(), m = old.length, arr = n + P.length > 65535 ? new Uint32Array(m + order.length) : new Uint16Array(m + order.length);
  arr.set(old); order.forEach((i, k) => { arr[m + k] = n + i; });
  prim.setIndices(ix.clone().setArray(arr));
  if (!ix.listParents().some(x => x.propertyType !== 'Root')) ix.dispose();
}
function inverse(w) {
  const m = [w[0], w[4], w[8], w[1], w[5], w[9], w[2], w[6], w[10]], [a, b, c, d, e, f, g, h, i] = m;
  const A = e * i - f * h, B = f * g - d * i, C = d * h - e * g, det = a * A + b * B + c * C;
  const r = [A, c * h - b * i, b * f - c * e, B, a * i - c * g, c * d - a * f, C, b * g - a * h, a * e - b * d].map(x => x / det);
  return p => { const q = [p[0] - w[12], p[1] - w[13], p[2] - w[14]]; return [0, 3, 6].map(k => r[k] * q[0] + r[k + 1] * q[1] + r[k + 2] * q[2]); };
}
