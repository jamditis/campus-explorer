// Ground that stops a little short of what it should reach: another area's ground (two areas are built alone and their
// outlines are not quite the same line), or the wall or flight of steps that an opening was cut for, a little wider than
// what stands in it. Through the slit a visitor sees the sky, or the far land's skirt. In the site build (site.sh), after every
// step that moves ground, each slit up to WIDE wide with nothing but the skirt in it is closed: the ground runs on in
// its own material until it meets ground or something built (gaps.mjs), and gets a face down where that lies lower. A strip closes each crack where two sheets do not share a corner. Then it lists each gap left open over 0.5 m long
// through which a visitor 3 m away sees the sky or the skirt. The skirt's own sheets get a lip where one meets another higher up.
//   node ground_seams.mjs MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { FLUSH, kind, TopIndex } from './pave.mjs';
import { cracks, EYE, gapQuads, joined, LEVEL as AS_HIGH, lips, looks, meetsLook, openEdges, reaches, risers, STEP, WIDE } from './gaps.mjs';
import { TILES } from './loose.mjs';
import { toModel } from './glbcut.mjs';
import { cellId, meet, sumCells } from './cells.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const [dir] = process.argv.slice(2);
if (!dir) { console.error('usage: node ground_seams.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => TILES.test(f) || f === 'skirt.glb').sort();
const FAR = /skirt|farfield/i; // the land outside the campus
const LOOSE = /^(Tree|Shrub|Bush)|leaf|bark|(^|[_ ])(hand|guard)?rails?([_ ]|$)|fence|lamp|wire|cable/i; // over a gap these close nothing
const ACROSS = 3; // metres: ground again this near on the other side, or it is the edge of the ground beside a building or the land, no gap in it
const NARROW = 0.02; // metres: a thinner slit is under two pixels wide from 3 m off (a choice: UNVERIFIED)
const SHORT = 0.2; // metres: the shortest slit closed
const HEAD = 2; // metres: what is higher over the ground than this does not stand on it
const LOW = 0.02; // metres: a step's top this little over the ground is still level with it
const CURB = 0.2; // metres: ground this little lower lies beside a curb, which has its own face (level_curbs.mjs)
const SAME = 5e-4; // metres: corners this near each other are one place
const NONE = 1e-3; // square metres, twice a triangle's area on the plan: less is no ground
const LYING = 0.05; // up part of a normal: steeper ground is a face, and its edge no edge of the ground
const PLAIN = { asphalt: 'SW_asphalt_base', soft: 'SW_lawn_base', paving: 'SW_concrete_base' }; // for an edge with a picture on it

function* prims(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const w = node.getWorldMatrix(), name = mesh.getName();
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const m = prim.getMaterial(), cat = m?.getExtras()?.cat ?? '', pos = prim.getAttribute('POSITION'), p = [0, 0, 0];
      const what = FAR.test(name) ? 'far' : kind(name, m?.getName() ?? '', cat) ?? (LOOSE.test(`${name} ${m?.getName()}`) ? null : 'built');
      if (what) yield { mat: m, what, plain: PLAIN[cat] ?? PLAIN[what],
        points: () => Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))), ix: prim.getIndices().getArray() };
    }
  }
}

// 1. the campus's ground, and its open edges with no ground beside them
const ground = new TopIndex(LYING), docs = new Map(), all = [], rims = []; // rims: the open edges again, where only corners at the same place count as one
for (const f of files) {
  docs.set(f, await io.read(`${dir}/${f}`));
  for (const { mat, what, plain, points, ix } of prims(docs.get(f))) {
    if (what !== 'soft' && what !== 'paving') continue;
    const P = points(), flat = [], label = `${f}\n${mat.getBaseColorTexture() ? plain : mat.getName()}`;
    for (let t = 0; t < ix.length; t += 3) if (ground.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]], label)) flat.push(ix[t], ix[t + 1], ix[t + 2]);
    all.push(...openEdges(P, flat)); rims.push(...openEdges(P, flat, SAME));
  }
}
const asked = new Map(); // sheets lie on each other, so most places are asked for again and again
const thin = cracks(rims, (x, y, z) => { // corners that lie a little beside another sheet's edge
  const k = `${Math.round(x * 1e3)} ${Math.round(y * 1e3)} ${Math.round(z * 1e2)}`;
  if (!asked.has(k)) asked.set(k, ground.all(x, y).some(([h]) => Math.abs(h - z) < AS_HIGH));
  return asked.get(k);
});
asked.clear(); rims.length = 0; // over a million: their memory is needed below
const CELL = 1, spots = new Set(), spot = (x, y) => cellId(Math.floor(x / CELL), Math.floor(y / CELL));
const WALK = 0.1; // metres between two looks across
/** Whether one of a few points along edge [a, b] has no ground as high beside it and, going straight out to `far` metres, `other(x, y, z)` somewhere. */
const beyond = ([a, b], far, other) => {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(l / CELL);
  if (l < 1e-6) return false;
  const u = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l], at = (t, d) => a.map((v, k) => v + (b[k] - v) * t + (u[k] ?? 0) * d);
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n;
    const [x, y, z] = at(t, NARROW);
    if (ground.all(x, y).some(([h]) => h > z - CURB)) continue;
    for (let d = WALK / 2; d <= far; d += WALK) if (other(...at(t, d))) return true;
  }
  return false;
};
const bare = all.filter(e => beyond(e, WALK, () => true)); // no ground as high right beside them
// an edge with ground a little lower right beside it (a walk over a lawn, two areas' sheets at two heights): a visitor on the lower side looks in under it, unless that ground goes on under it
const LEDGE = 0.02, IN = 0.3; // metres: the lowest such step that gets a face, and how far in the lower ground is looked for
const ledge = ([a, b]) => {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(l / CELL); if (l < 1e-6) return false;
  const u = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l], lower = (t, d) => { const z = a[2] + (b[2] - a[2]) * t, h = ground.all(a[0] + (b[0] - a[0]) * t + u[0] * d, a[1] + (b[1] - a[1]) * t + u[1] * d).map(([h]) => h); return !h.some(h => h > z - LEDGE && h < z + HEAD && d > 0) && h.some(h => h >= z - CURB && h <= z - LEDGE); };
  for (let i = 0; i < n; i++) { const t = (i + 0.5) / n; if (lower(t, NARROW) && !lower(t, -IN)) return true; }
  return false;
};
const known = new Set(bare), ledges = all.filter(e => !known.has(e) && ledge(e)); known.clear();
all.length = 0;
for (const [a, b] of [...bare, ...ledges]) for (let i = 0, n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / CELL); i <= n; i++) for (const dx of [-CELL, 0, CELL]) for (const dy of [-CELL, 0, CELL]) spots.add(spot(a[0] + (b[0] - a[0]) * i / n + dx, a[1] + (b[1] - a[1]) * i / n + dy));

// 2. what is built at those edges, and the skirt there
const built = new TopIndex(0), near = new Map(), far = new Map(), faces9 = { at: new Float64Array(9 << 16), n: 0 }; // the skirt's faces by spot: the largest are wider than an index of all their cells can hold; `near`: every face of the campus, upright ones too, by its place in `faces9`, nine numbers each
const columns = new Map(), sums = sumCells(spots); // x: the spots' y there
for (const s of spots) { const x = Math.floor(s / 4e5) - 1e5, y = s - cellId(x, 0); columns.has(x) ? columns.get(x).push(y) : columns.set(x, [y]); }
for (const f of files) for (const { what, points, ix } of prims(docs.get(f))) {
  const P = points();
  for (let t = 0; t < ix.length; t += 3) {
    const T = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], [a, b, c] = T;
    const x0 = Math.floor(Math.min(a[0], b[0], c[0]) / CELL), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / CELL), y0 = Math.floor(Math.min(a[1], b[1], c[1]) / CELL), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / CELL);
    if (!meet(sums, x0, x1, y0, y1)) continue;
    const here = [], column = x => {
      const list = columns.get(x);
      if (list && y1 - y0 < list.length) { for (let y = y0; y <= y1; y++) if (spots.has(cellId(x, y))) here.push(cellId(x, y)); }
      else if (list) for (const y of list) if (y >= y0 && y <= y1) here.push(cellId(x, y));
    };
    if (x1 - x0 < columns.size) for (let x = x0; x <= x1; x++) column(x); else for (const x of columns.keys()) if (x >= x0 && x <= x1) column(x);
    if (what !== 'far') {
      if (9 * (faces9.n + 1) > faces9.at.length) { const more = new Float64Array(2 * faces9.at.length); more.set(faces9.at); faces9.at = more; }
      for (let k = 0; k < 9; k++) faces9.at[9 * faces9.n + k] = T[(k / 3) | 0][k % 3];
    }
    const [by, it] = what === 'far' ? [far, T.map(p => [...p])] : [near, faces9.n++];
    for (const k of here) by.has(k) ? by.get(k).push(it) : by.set(k, [it]);
    if (what === 'built') built.add(...T.map(p => [...p]));
  }
}
/** The height of triangle a, b, c at plan point (x, y), or null beside it. */
function heightAt([a, b, c], x, y) {
  const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
  const u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d, v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d;
  return d && u >= 0 && v >= 0 && u + v <= 1 ? u * a[2] + v * b[2] + (1 - u - v) * c[2] : null;
}
// an edge with a slit beside it: ground again a little further on, or close by the top of a step or a low wall. Else the ground ends there beside a building, or the land does
const edges = bare.filter(e => beyond(e, ACROSS, (x, y) => ground.all(x, y).length > 0) || beyond(e, WIDE, (x, y, z) => built.all(x, y).some(([h]) => h <= z + LOW && h >= z - STEP)));
// where the skirt is as high as the edge it is the ground there, and nothing is open
const skirtOver = (x, y, z) => (far.get(spot(x, y)) ?? []).some(T => { const h = heightAt(T, x, y); return h !== null && h > z - FLUSH; });
const meets = reaches((x, y) => ground.all(x, y).map(([z]) => z), (x, y) => built.all(x, y).length > 0);
const found = joined(gapQuads(edges, ground, skirtOver, { meets, least: NARROW, speck: SHORT }));

// 3. each piece in the tile and the material of the ground it runs on from
const into = new Map(); // those that are laid
/** Keep the pieces that have ground to run on from; `places(q)`: points [x, y] of the piece where that ground may lie. */
const keep = (list, places) => list.filter(q => {
  const z = (q[0][2] + q[3][2]) / 2, at = places(q).flatMap(p => ground.all(...p)).sort((a, b) => Math.abs(a[0] - z) - Math.abs(b[0] - z))[0];
  if (at) into.has(at[1]) ? into.get(at[1]).push(q) : into.set(at[1], [q]);
  if (at) q.label = at[1];
  return at;
});
const behind = (q, ends) => ends.flatMap(([i, j]) => [0, 0.03].map(d => {
  const p = q[i], o = q[j], l = Math.hypot(p[0] - o[0], p[1] - o[1]) || 1;
  return [p[0] + (p[0] - o[0]) / l * d, p[1] + (p[1] - o[1]) / l * d];
}));
const quads = keep(found, q => behind(q, [[0, 1], [3, 2], [1, 0], [2, 3]]));
for (const q of quads) { ground.add(q[0], q[1], q[2], q.label); ground.add(q[0], q[2], q[3], q.label); }
// where the ground, or a piece laid here, now ends over something lower with nothing upright between, it gets a face down to it
const under = most => (x, y, z) => {
  const h = [...ground.all(x, y), ...built.all(x, y)].map(([z]) => z).filter(h => h < z + HEAD), top = Math.max(...h);
  return !h.length ? undefined : top < z && z - top <= most ? top : null;
};
const shut = (p, q) => {
  const look = { from: p, dir: q.map((v, k) => v - p[k]) }, cells = new Set([0, 0.25, 0.5, 0.75, 1].map(t => spot(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)));
  return [...cells].some(k => (near.get(k) ?? []).some(i => { const d = meetsLook(look, ...[0, 3, 6].map(o => faces9.at.subarray(9 * i + o, 9 * i + o + 3))); return d !== null && d <= 1; }));
};
const below = under(STEP), down = risers([...edges, ...ledges, ...quads.map(q => [q[1], q[2]])], below, shut);
for (const q of quads) { // two pieces beside each other may end at different depths: a side goes down as far as the piece's end, where nothing lies under it
  const [p, r] = [q[1], q[2]], l = Math.hypot(r[0] - p[0], r[1] - p[1]), x = (p[0] + r[0]) / 2 + (r[1] - p[1]) / l * 0.02, y = (p[1] + r[1]) / 2 - (r[0] - p[0]) / l * 0.02;
  const foot = l > 1e-6 ? below(x, y, (p[2] + r[2]) / 2) ?? null : null;
  if (foot !== null) down.push(...risers([[q[0], q[1]], [q[2], q[3]]].filter(([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6), (x, y, z) => { const h = below(x, y, z); return h === undefined ? foot : h; }, shut));
}
const faces = keep(joined(down), ([a, , , b]) => { // the ground stands on the face's left
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  return [0, 0.03].map(d => [m[0] - (b[1] - a[1]) / l * d, m[1] + (b[0] - a[0]) / l * d]);
});
const strips = keep(thin, q => behind(q, [[0, 1], [3, 2]])), slim = new Set(strips);
const base = {}; // the plain materials as some tile has them
for (const doc of docs.values()) for (const m of doc.getRoot().listMaterials()) if (Object.values(PLAIN).includes(m.getName())) base[m.getName()] ??= m;
const changed = new Set();
const acc = (doc, type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(doc.getRoot().listBuffers()[0]);
/** A mesh of its own for quads [p, q, r, s] in `doc`, lit as lying ground; quads beside each other share their corners. */
function lay(doc, name, mat, list, extras = {}) {
  const root = doc.getRoot(), P = [], at = new Map(), corner = p => { const k = p.map(Math.fround).join(); if (!at.has(k)) at.set(k, P.push(p) - 1); return at.get(k); };
  const tris = list.flatMap(q => { const [a, b, c, d] = q.map(corner); return [a, b, c, a, c, d]; });
  const prim = doc.createPrimitive().setMaterial(mat).setExtras(extras).setAttribute('POSITION', acc(doc, 'VEC3', new Float32Array(P.flatMap(([x, y, z]) => [x, z, -y]))))
    .setAttribute('NORMAL', acc(doc, 'VEC3', new Float32Array(P.flatMap(() => [0, 1, 0])))).setIndices(acc(doc, 'SCALAR', P.length > 65535 ? new Uint32Array(tris) : new Uint16Array(tris)));
  (root.getDefaultScene() ?? root.listScenes()[0]).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
}
for (const [k, list] of into) {
  const [f, name] = k.split('\n'), doc = docs.get(f), root = doc.getRoot();
  const mat = root.listMaterials().find(m => m.getName() === name && !m.getBaseColorTexture()) ?? doc.createMaterial(name).setExtras({ ...base[name].getExtras() })
    .setBaseColorFactor(base[name].getBaseColorFactor()).setRoughnessFactor(base[name].getRoughnessFactor()).setMetallicFactor(base[name].getMetallicFactor());
  // the strips in the land round the campus have a mesh of their own: terrain_lite.mjs leaves the short ones out for a phone
  const own = f === 'context.glb' ? list.filter(q => slim.has(q)) : [], rest = own.length ? list.filter(q => !slim.has(q)) : list;
  if (rest.length) lay(doc, `SW_ground_seam_${name}_UNVERIFIED`, mat, rest);
  if (own.length) lay(doc, `SW_ground_seam_strips_${name}_UNVERIFIED`, mat, own);
  changed.add(f);
}
// the skirt is made of sheets too, and where two meet a little apart in height the sky showed as a white line in the grass
const steps = [];
if (docs.has('skirt.glb')) {
  const doc = docs.get('skirt.glb'), sheets = [], lying = []; // lying: without the triangles of no breadth that the cuts left along the edges, which turn an edge round
  let like = null;
  for (const { mat, what, points, ix } of prims(doc)) if (what === 'far') {
    like ??= mat;
    const P = points();
    for (const i of ix) sheets.push(P[i]);
    for (let t = 0; t < ix.length; t += 3) { const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]; if ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > NONE) lying.push(a, b, c); }
  }
  for (const q of joined(lips(openEdges(sheets, Uint32Array.from(sheets, (_, i) => i))))) steps.push(q);
  // and where it ends a little over the campus's own ground, which a visitor there looks in under
  for (const q of joined(risers(openEdges(lying, Uint32Array.from(lying, (_, i) => i)).filter(([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6), below, shut))) steps.push(q);
  if (steps.length) { lay(doc, 'Context_skirt_seams_UNVERIFIED', like, steps); changed.add('skirt.glb'); }
}
for (const f of changed) {
  const doc = docs.get(f), path = `${dir}/${f}`;
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
const area = q => Math.abs(q.reduce((s, p, i) => { const r = q[(i + 1) % 4]; return s + p[0] * r[1] - r[0] * p[1]; }, 0)) / 2;
console.log(`ground seams: ${quads.length} pieces, ${quads.reduce((s, q) => s + area(q), 0).toFixed(1)} m2, in ${changed.size} tiles${found.length > quads.length ? `; ${found.length - quads.length} with no ground to run on from` : ''}; ${strips.length} strips under cracks; ${faces.length} faces down (${faces.reduce((s, [a, , , d]) => s + Math.hypot(d[0] - a[0], d[1] - a[1]), 0).toFixed(0)} m); ${steps.length} steps in the skirt closed`);

// 4. what is still open: places along the edges with no ground, nothing built and no skirt at their height, grouped
const LEFT = 0.5, EVERY = 0.25, LEVEL = 0.1, NEAR = 2; // metres: the shortest gap listed, between two samples, how far under the edge the skirt still is the ground, and between two samples of one gap
const open = [];
for (const [a, b] of edges) {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(l / EVERY), u = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l];
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, [x, y, z] = a.map((v, k) => v + (b[k] - v) * t + (u[k] ?? 0) * NARROW);
    if (ground.all(x, y).length || built.all(x, y).length || skirtOver(x, y, z - LEVEL)) continue;
    let more = false;
    for (let d = 0.05; d <= ACROSS && !more; d += 0.1) more = ground.all(x + u[0] * d, y + u[1] * d).length > 0;
    if (more) open.push({ x, y, z, u, long: l / n });
  }
}
const gaps = [];
for (const s of open) {
  const g = gaps.find(g => Math.hypot(g.x - s.x, g.y - s.y) < NEAR && Math.abs(g.z - s.z) < 1);
  if (g) { g.long += s.long; if (g.looks.length < 50) g.looks.push(...looks(s.x, s.y, s.z, ...s.u)); } else gaps.push({ ...s, looks: looks(s.x, s.y, s.z, ...s.u) });
}
const wide = gaps.filter(g => g.long > LEFT), rays = wide.flatMap(g => g.looks.map(r => Object.assign(r, { first: Infinity, what: 'sky' })));
for (const r of rays) { // a visitor stands on the ground there, on a bank's upper side over it
  const up = Math.max(0, (ground.top(r.from[0], r.from[1]) ?? -Infinity) + EYE - r.from[2]);
  r.from[2] += up; r.dir[2] -= up;
}
const REACH = 100; // times a look's own length: 340 m on
const box = Float64Array.from(rays.flatMap(r => [0, 1, 2].flatMap(k => [Math.min(r.from[k], r.from[k] + REACH * r.dir[k]), Math.max(r.from[k], r.from[k] + REACH * r.dir[k]), r.from[k], r.dir[k]]))); // twelve numbers a look
const passes = (i, lo, hi) => {
  for (let k = 0, o = 12 * i; k < 3; k++, o += 4) if (box[o + 1] < lo[k] || box[o] > hi[k]) return false;
  let from = 0, to = REACH; // the part of the look inside the box
  for (let k = 0, o = 12 * i; k < 3; k++, o += 4) {
    const s = (lo[k] - box[o + 2]) / box[o + 3], e = (hi[k] - box[o + 2]) / box[o + 3];
    if (Number.isNaN(s) || Number.isNaN(e)) continue;
    from = Math.max(from, Math.min(s, e)); to = Math.min(to, Math.max(s, e));
  }
  return from <= to;
};
const limits = list => {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (const p of list) for (let k = 0; k < 3; k++) { if (p[k] < lo[k]) lo[k] = p[k]; if (p[k] > hi[k]) hi[k] = p[k]; }
  return [lo, hi];
};
const WAY = 4, way = new Set(), at4 = v => Math.floor(v / WAY); // the cells that a look goes through, and those round them: most faces lie in none
for (const { from, dir } of rays) {
  const n = Math.ceil(REACH * Math.hypot(dir[0], dir[1]) / WAY);
  for (let i = 0; i <= n; i++) for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++) way.add(cellId(at4(from[0] + REACH * dir[0] * i / (n || 1)) + u, at4(from[1] + REACH * dir[1] * i / (n || 1)) + v));
}
const ways = sumCells(way);
const every = rays.map((_, i) => i);
if (rays.length) for (const f of files) for (const { what, points, ix } of prims(docs.get(f))) {
  const P = points(), [least, most] = limits(P), some = every.filter(i => passes(i, least, most));
  if (some.length) for (let t = 0; t < ix.length; t += 3) {
    const T = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]], [lo, hi] = limits(T);
    if (meet(ways, at4(lo[0]), at4(hi[0]), at4(lo[1]), at4(hi[1]))) for (const i of some) if (passes(i, lo, hi)) { const d = meetsLook(rays[i], ...T); if (d !== null && d < rays[i].first) { rays[i].first = d; rays[i].what = what; } }
  }
}
const seen = wide.map(g => ({ ...g, sky: g.looks.filter(r => r.what === 'sky').length, far: g.looks.filter(r => r.what === 'far' && r.first > 1 - 1e-3).length })).filter(g => g.sky || g.far);
console.log(`ground seams: ${seen.length} gaps over ${LEFT} m left that a visitor sees through: ${seen.filter(g => g.sky).length} to the sky, ${seen.filter(g => !g.sky).length} to the far land`);
for (const g of seen.sort((a, b) => b.sky - a.sky || b.long - a.long)) console.log(`ground seams:   viewer ${g.x.toFixed(1)}, ${g.z.toFixed(1)}, ${(-g.y).toFixed(1)}: ${g.long.toFixed(1)} m of edge, ${g.sky} looks of ${g.looks.length} to the sky, ${g.far} to the far land`);
if (process.env.SEAMS) writeFileSync(process.env.SEAMS, JSON.stringify(quads));
