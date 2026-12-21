// Sweep the whole campus for the classes of geometry clash Joe found (#295): one detector per class, so a fix can be
// checked against every tile, not only the place it was seen. Reads the built site (site.sh's models/main, after
// pave_ground and ground_edges), because that is what the viewer shows. Each finding has its class, tile, object,
// material, a point (model frame: x east, y north, z up) and its measure, and the source that owns the tile. The
// campus goes in REGION metre squares, so the indexes stay small; --box sweeps one box instead.
//   node --max-old-space-size=12000 sweep.mjs MODELS_DIR OUT.json [--box x0,y0,x1,y1] [--only names]
// names, comma-separated: ground_over_paving (also writes terrain_through_paving), edge_over_ground, bed_hump,
// dark_on_ground, bare_branches, part_not_meeting, roof_past_walls, walk_into_shell, tree_in_building, tuft_through_paving,
// trench_beside_paving, ground_hole, ground_pit. The interiors are read from
// MODELS_DIR/../../viewer/rooms.json.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { kind, LAID_ON, REACH, TopIndex, upness } from './pave.mjs';
import { Ground, openEdges, outward } from './edges.mjs';
import { toModel } from './glbcut.mjs';
import { fixCat } from '../../viewer/cat.js';
import { axisLow, clusters, gapSamples, holes, humpOverGround, indexWalls, instanceLow, nearestWall, outside, partGap, passable, pits, summarize, trench } from './sweep_geom.mjs';

// a tree's foot is its lowest bark this far (metres) or less from its trunk's axis (#307)
const FOOT_REACH = 1;
const DETECTORS = ['ground_over_paving', 'edge_over_ground', 'bed_hump', 'dark_on_ground', 'bare_branches',
  'part_not_meeting', 'roof_past_walls', 'walk_into_shell', 'tree_in_building', 'tuft_through_paving', 'trench_beside_paving', 'ground_hole', 'ground_pit'];
// the tallest grass tuft the viewer stands on a lawn (viewer/scenery.js: blades up to 7 cm, scaled up to 1.2 and 1.3)
const TUFT_H = 0.11;
// distances (metres) out from a paving edge at which the ground is read for a trench
const TRENCH_AT = [0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3];
// metres round a spot with no ground within which ground on all four sides makes it a hole
const HOLE_RING = 4;
const ALIAS = { terrain_through_paving: 'ground_over_paving' };
const REGION = 160; // metres: the side of a region
const M = HOLE_RING; // metres of margin round a region for the surface indexes: as far as ground_hole looks
const WALLS = 300; // metres round a region that roof_past_walls loads walls from

const raw = process.argv.slice(2), argv = [];
let box = null, only = null;
for (let i = 0; i < raw.length; i++) {
  if (raw[i] === '--box') box = raw[++i].split(',').map(Number);
  else if (raw[i] === '--only') only = new Set(raw[++i].split(',').map(k => ALIAS[k] ?? k));
  else argv.push(raw[i]);
}
const [dir, out] = argv, asked = box;
if (!dir || !out || only?.size && [...only].some(k => !DETECTORS.includes(k))) {
  console.error(`usage: node sweep.mjs MODELS_DIR OUT.json [--box x0,y0,x1,y1] [--only ${DETECTORS.join(',')}]`);
  process.exit(2);
}
const run = k => !only || only.has(k);
const inBox = (x, y) => !box || (x >= box[0] && x <= box[2] && y >= box[1] && y <= box[3]);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const t0 = Date.now();
const say = s => console.log(`sweep: ${s} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];

// who to ask for a fix: the scripted build writes sw_ tiles, the north campus .blend n_ tiles, the main .blend the rest
const owner = tile => (/^sw_/.test(tile) ? 'scripted' : /^n_/.test(tile) ? 'north .blend' : 'main .blend');

// 1. every triangle-list primitive in the model frame; instanced ones (trees) by their local mesh and where it stands
const prims = [], trees = [], skirt = []; // skirt: the far ground, read by ground_hole only
for (const f of readdirSync(dir).filter(f => f.endsWith('.glb')).sort()) {
  if (f === 'far_houses.glb') continue;
  const doc = await io.read(`${dir}/${f}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    const w = node.getWorldMatrix(), inst = node.getExtension('EXT_mesh_gpu_instancing');
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION');
      if (prim.getMode() !== 4 || !pos) continue;
      const mat = prim.getMaterial(), idx = prim.getIndices(), e = [];
      const ix = idx ? Uint32Array.from(idx.getArray()) : Uint32Array.from({ length: pos.getCount() }, (_, i) => i);
      // mean luminance of the vertex colours, which darken the base colour
      const vc = prim.getAttribute('COLOR_0');
      let vmean = 1;
      if (vc) {
        let s = 0;
        for (let i = 0; i < vc.getCount(); i++) s += lum(vc.getElement(i, e));
        vmean = s / vc.getCount();
      }
      const rec = {
        tile: f, node: node.getName(), mesh: mesh.getName(), mat: mat?.getName() ?? '', cat: mat?.getExtras()?.cat ?? '',
        col: (mat ? mat.getBaseColorFactor() : [1, 1, 1, 1]).slice(0, 3), alpha: mat?.getAlphaMode() ?? 'OPAQUE',
        tex: !!mat?.getBaseColorTexture(), vmean, nomat: !mat, ix, cutout: !!mat?.getExtras()?.cutout,
      };
      if (inst) {
        const local = new Float64Array(pos.getCount() * 3);
        for (let i = 0; i < pos.getCount(); i++) local.set(pos.getElement(i, e), 3 * i);
        const T = inst.getAttribute('TRANSLATION'), R = inst.getAttribute('ROTATION'), S = inst.getAttribute('SCALE'), at = [], low = [];
        // the trunk's base under each instance's full transform: the lowest bark within FOOT_REACH of the mesh's axis
        // (a mesh reaches below its origin, and a drooping branch can hang lower than the trunk's base, #307)
        const bark = rec.cat === 'bark' || /bark|trunk/i.test(rec.mat);
        for (let i = 0; i < (T ? T.getCount() : 0); i++) {
          const t = T.getElement(i, []);
          at.push(toModel(w, t));
          if (bark) low.push(instanceLow(local, w, t, R ? R.getElement(i, []) : undefined, S ? S.getElement(i, []) : undefined, FOOT_REACH) ?? toModel(w, t));
        }
        trees.push({ ...rec, local, at, low, up: 1 }); // a local mesh is in the viewer frame: y up
        continue;
      }
      const P = new Float64Array(pos.getCount() * 3), bb = [Infinity, Infinity, -Infinity, -Infinity];
      for (let i = 0; i < pos.getCount(); i++) {
        const p = toModel(w, pos.getElement(i, e));
        P.set(p, 3 * i);
        bb[0] = Math.min(bb[0], p[0]); bb[1] = Math.min(bb[1], p[1]); bb[2] = Math.max(bb[2], p[0]); bb[3] = Math.max(bb[3], p[1]);
      }
      Object.assign(rec, { P, bb, kind: kind(mesh.getName(), rec.mat, rec.cat) });
      if (f === 'skirt.glb') { skirt.push(rec); continue; }
      prims.push(rec);
      if (/^Tree_/i.test(mesh.getName())) trees.push({ ...rec, local: P, at: [toModel(w, [0, 0, 0])], up: 2 });
    }
  }
}
say(`${prims.length} primitives, ${trees.length} tree primitives`);

const V = (r, i) => [r.P[3 * i], r.P[3 * i + 1], r.P[3 * i + 2]];
const points = r => Array.from({ length: r.P.length / 3 }, (_, i) => V(r, i));
const label = r => `${r.tile}:${r.node}|${r.mat}`;
const split = l => {
  const [tile, rest] = l.split(/:(.*)/s), [object, mat] = rest.split('|');
  return { tile, object, mat };
};
const findings = [], treeStats = [];
const add = (cls, o, p, measure) =>
  findings.push({ cls, tile: o.tile, object: o.object, mat: o.mat, owner: owner(o.tile), x: +p[0].toFixed(1), y: +p[1].toFixed(1), z: +p[2].toFixed(2), ...measure });
const rooms = `${dir}/../../viewer/rooms.json`;
// rooms.json outlines are in the viewer frame ([x, z], z south): turned to the model frame ([x, y], y north)
const volumes = (existsSync(rooms) ? JSON.parse(readFileSync(rooms)).volumes : []).map(v => ({ ...v, ring: v.ring.map(([x, z]) => [x, -z]) }));

// a triangle near the current box, and not one of the huge ones of the far ground
const triNear = (a, b, c, m = M) => {
  const x0 = Math.min(a[0], b[0], c[0]), x1 = Math.max(a[0], b[0], c[0]), y0 = Math.min(a[1], b[1], c[1]), y1 = Math.max(a[1], b[1], c[1]);
  return x1 - x0 < 300 && y1 - y0 < 300 && x1 > box[0] - m && x0 < box[2] + m && y1 > box[1] - m && y0 < box[3] + m;
};
function* triangles(r, m) {
  for (let t = 0; t < r.ix.length; t += 3) {
    const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
    if (triNear(a, b, c, m)) yield [a, b, c];
  }
}

// soft ground standing over paving: under REACH it is ground cover left on the walk (pave_ground missed it), over
// that the terrain comes up through the paving
function groundOverPaving({ paving, softTop }) {
  const S = 0.5, samples = [], done = new Set();
  for (const [a, b, c] of paving.t) {
    const x0 = Math.ceil(Math.min(a[0], b[0], c[0]) / S), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / S);
    const y0 = Math.ceil(Math.min(a[1], b[1], c[1]) / S), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / S);
    for (let gx = x0; gx <= x1; gx++) for (let gy = y0; gy <= y1; gy++) {
      const k = gx * 1e6 + gy, x = gx * S, y = gy * S;
      if (done.has(k) || !inBox(x, y)) continue;
      const pz = paving.top(x, y);
      if (pz === null) continue;
      done.add(k);
      const [sz, sl] = softTop.at(x, y);
      if (sz === null || LAID_ON.test(sl)) continue;
      const h = sz - pz;
      if (h > 0.01 && h < 1.5) samples.push({ x, y, z: sz, h, label: sl, pl: paving.at(x, y)[1] });
    }
  }
  for (const c of clusters(samples, S)) {
    if (c.length < 2) continue;
    const s = summarize(c, p => p.h), pl = split(s.top.pl);
    add(s.top.h > REACH ? 'terrain_through_paving' : 'ground_over_paving', split(s.label), [s.x, s.y, s.top.z],
      { area_m2: c.length * S * S, max_over_m: +s.top.h.toFixed(2), paving: `${pl.tile}:${pl.object}` });
  }
  say(`ground_over_paving: ${samples.length} samples`);
}

// the open edges of paving and mulch that stand 8 cm to 1 m over the soft ground beside them, with no flush paving
// or built top (a curb, a step) there to meet them
function edgeOverGround({ local, paving, softTop }) {
  const built = new TopIndex();
  for (const r of local) if (!r.kind && !/glass|window|roof/i.test(`${r.mat} ${r.cat}`)) {
    for (const [a, b, c] of triangles(r)) if (paving.meets(a, b, c)) built.add(a, b, c, label(r));
  }
  const samples = [];
  for (const r of local) {
    // a walkable top by category, or by name where the export left the category out (#294 left Kasser's
    // amphitheatre stage, the slab of #295 spot 2, with none)
    const walkable = ['asphalt', 'concrete', 'pavers', 'brick', 'stone'].includes(r.cat) || (!r.cat && /concrete|stone|paver|paving|brick|plaza|stage|slab|terrace/i.test(r.mat));
    if (!(walkable || (r.kind === 'soft' && r.cat === 'mulch'))) continue;
    if (/curb|kerb|wall|roof|window|parapet|coping|sill/i.test(`${r.node} ${r.mat}`)) continue;
    const P = points(r), flat = [];
    for (let t = 0; t < r.ix.length; t += 3) if (upness(P[r.ix[t]], P[r.ix[t + 1]], P[r.ix[t + 2]]) >= 0.7) flat.push(r.ix[t], r.ix[t + 1], r.ix[t + 2]);
    for (const [i, j, k] of openEdges(P, flat)) {
      const o = outward(P, i, j, k);
      if (!o) continue;
      // a sample every half metre along the edge, the ground read 15 cm out from it
      const m = Math.max(1, Math.round(Math.hypot(P[j][0] - P[i][0], P[j][1] - P[i][1]) / 0.5));
      for (let q = 0; q < m; q++) {
        const u = (q + 0.5) / m, x = P[i][0] + u * (P[j][0] - P[i][0]), y = P[i][1] + u * (P[j][1] - P[i][1]), z = P[i][2] + u * (P[j][2] - P[i][2]);
        if (!inBox(x, y)) continue;
        const ox = x + 0.15 * o[0], oy = y + 0.15 * o[1];
        if ([paving.top(ox, oy), built.top(ox, oy)].some(v => v !== null && Math.abs(v - z) < 0.06)) continue;
        const g = softTop.top(ox, oy);
        if (g !== null && z - g > 0.08 && z - g < 1.0) samples.push({ x, y, z, h: z - g, label: label(r) });
      }
    }
  }
  for (const c of clusters(samples, 0.5)) {
    if (c.length < 3) continue;
    const s = summarize(c, p => p.h);
    add('edge_over_ground', split(s.label), [s.x, s.y, s.top.z], { edge_m: c.length * 0.5, max_step_m: +s.top.h.toFixed(2) });
  }
  say(`edge_over_ground: ${samples.length} samples`);
}

// a mulch bed that rises more than 45 cm (and less than 3 m: higher, it is a part filed as mulch) over the ground just outside the rim of its top surface (triangles within
// 45 deg of flat, so faces down from its edge are left out), read 0.4 m out from the middle of each rim edge
function bedHump({ local, paving, softTop }) {
  for (const r of local) {
    if (r.cat !== 'mulch' || LAID_ON.test(`${r.node} ${r.mat}`)) continue;
    const P = points(r), top = [], around = [];
    for (let t = 0; t < r.ix.length; t += 3) if (upness(P[r.ix[t]], P[r.ix[t + 1]], P[r.ix[t + 2]]) >= 0.7) top.push(r.ix[t], r.ix[t + 1], r.ix[t + 2]);
    for (const [i, j, k] of openEdges(P, top)) {
      const o = outward(P, i, j, k); if (!o) continue;
      const x = (P[i][0] + P[j][0]) / 2 + 0.4 * o[0], y = (P[i][1] + P[j][1]) / 2 + 0.4 * o[1];
      const g = Math.max(paving.top(x, y) ?? -Infinity, softTop.top(x, y) ?? -Infinity);
      if (isFinite(g)) around.push([x, y, g]);
    }
    const best = humpOverGround(P, around, p => inBox(p[0], p[1]));
    if (best && best.h > 0.45 && best.h < 3) add('bed_hump', { tile: r.tile, object: r.node, mat: r.mat }, best.p, { max_over_ground_m: +best.h.toFixed(2) });
  }
  say('bed_hump done');
}

// a black shape on the ground: a dark untextured or missing material with at least 0.3 m2 lying flat within 0.5 m
// over the paving or ground under it (a disc, a pit, a shadow plane); the dark parts of buildings (mullions,
// letters) stand up
function darkOnGround({ local, paving, softTop }) {
  for (const r of local) {
    const L = lum(r.col) * r.vmean;
    if (!(r.nomat || (L < 0.03 && !r.tex))) continue;
    let area = 0, cx = 0, cy = 0, cz = 0, low = 0;
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
      const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
      const A = Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2;
      const x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3, z = (a[2] + b[2] + c[2]) / 3;
      if (!inBox(x, y)) continue;
      area += A; cx += A * x; cy += A * y; cz += A * z;
      if (upness(a, b, c) <= 0.7) continue;
      const g = Math.max(paving.top(x, y) ?? -Infinity, softTop.top(x, y) ?? -Infinity);
      if (isFinite(g) && z - g < 0.5 && z - g > -0.05) low += A;
    }
    if (low < 0.3) continue;
    add('dark_on_ground', { tile: r.tile, object: r.node, mat: r.mat }, [cx / area, cy / area, cz / area],
      { area_m2: +low.toFixed(1), luminance: +L.toFixed(3), cat: r.cat, nomat: r.nomat });
  }
  say('dark_on_ground done');
}

// a tree whose bark shows through its crown: at least 8 % of the bark vertices over the crown's foot have no leaf
// over them in their 0.5 m plan cell. Whole trees, not by region: one finding per place the tree stands
function bareBranches() {
  const isBark = r => r.cat === 'bark' || /bark|trunk|branch/i.test(r.mat);
  const isLeaf = r => r.cat === 'leaf' || /leaf|leaves|foliage|canopy|needle/i.test(r.mat);
  const groups = new Map();
  for (const r of trees) {
    const k = `${r.tile}:${r.mesh}:${r.up === 2 ? r.node : ''}`;
    const g = groups.get(k) ?? { bark: [], leaf: [], at: r.at, tile: r.tile, mesh: r.mesh, mats: new Set() };
    if (isBark(r)) g.bark.push(r); else if (isLeaf(r)) g.leaf.push(r);
    g.mats.add(`${r.mat}(${lum(r.col).toFixed(2)}${r.tex ? ',tex' : ''})`);
    groups.set(k, g);
  }
  const C = 0.5, plan = r => [0, 1, 2].filter(q => q !== r.up);
  for (const g of groups.values()) {
    if (!g.bark.length || !g.leaf.length) continue;
    const top = new Map();
    let foot = Infinity;
    for (const r of g.leaf) {
      const [ha, hb] = plan(r);
      for (let i = 0; i < r.local.length; i += 3) {
        const k = `${Math.floor(r.local[i + ha] / C)},${Math.floor(r.local[i + hb] / C)}`;
        top.set(k, Math.max(top.get(k) ?? -Infinity, r.local[i + r.up]));
        foot = Math.min(foot, r.local[i + r.up]);
      }
    }
    let tot = 0, bare = 0, white = 0;
    const pts = [];
    for (const r of g.bark) {
      const L = lum(r.col) * r.vmean, [ha, hb] = plan(r);
      for (let i = 0; i < r.local.length; i += 3) {
        if (r.local[i + r.up] < foot + 0.5) continue;
        tot++;
        const t = top.get(`${Math.floor(r.local[i + ha] / C)},${Math.floor(r.local[i + hb] / C)}`);
        if (t !== undefined && t >= r.local[i + r.up]) continue;
        bare++;
        if (L > 0.5) white++;
        if (r.up === 2) pts.push([r.local[i], r.local[i + 1], r.local[i + 2]]);
      }
    }
    // a plain tree mesh is in the model frame already: report the middle of its bare bark
    if (g.at.length === 1 && pts.length) g.at = [[0, 1, 2].map(q => pts.reduce((s, p) => s + p[q], 0) / pts.length)];
    if (!tot) continue;
    const frac = bare / tot, mats = [...g.mats].join(' ');
    treeStats.push({ tile: g.tile, mesh: g.mesh, frac: +frac.toFixed(3), n: g.at.length, at: g.at.map(p => p.map(v => +v.toFixed(1))), mats });
    if (frac < 0.08) continue;
    // trees are judged once for the whole run, so only the box asked for (--box) limits where they are reported
    for (const p of g.at) {
      if (asked && !(p[0] >= asked[0] && p[0] <= asked[2] && p[1] >= asked[1] && p[1] <= asked[3])) continue;
      add('bare_branches', { tile: g.tile, object: g.mesh, mat: mats }, p, { bare_fraction: +frac.toFixed(2), white_bark_vertices: white });
    }
  }
  say('bare_branches done');
}

// a built part (a connected piece of one primitive, at least 2 m across) that stands 1.5 m or more over the ground
// and comes no nearer than 15 cm to any other built triangle (corners, edges and faces both ways): it floats
function partNotMeeting({ local }) {
  const ground = new Ground();
  for (const r of local) if (r.kind) for (const [a, b, c] of triangles(r)) ground.add(a, b, c);
  // every built triangle near the box in 1 m cells, numbered across the primitives in order; held flat (nine
  // numbers a triangle) and cells keyed by number, so a region's million or so fit in memory
  const H = 1.0, hash = new Map();
  const cell = (x, y, z) => ((x + 2e4) * 4e4 + y + 2e4) * 4e3 + z + 2e3;
  const built = local.filter(r => !r.kind && !/bark|leaf|foliage|needle|tree|shrub/i.test(`${r.cat} ${r.mat} ${r.node}`));
  const count = built.reduce((s, r) => s + r.ix.length / 3, 0), tri = new Float64Array(9 * count);
  const triangle = id => [tri.subarray(9 * id, 9 * id + 3), tri.subarray(9 * id + 3, 9 * id + 6), tri.subarray(9 * id + 6, 9 * id + 9)];
  let id = 0;
  for (const r of built) {
    for (let t = 0; t < r.ix.length; t += 3, id++) {
      const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
      if (!triNear(a, b, c)) continue;
      tri.set([...a, ...b, ...c], 9 * id);
      const lo = [0, 1, 2].map(q => Math.floor(Math.min(a[q], b[q], c[q]) / H)), hi = [0, 1, 2].map(q => Math.floor(Math.max(a[q], b[q], c[q]) / H));
      if ((hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) * (hi[2] - lo[2] + 1) > 4000) continue;
      for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) {
        const k = cell(x, y, z), l = hash.get(k);
        if (l) l.push(id); else hash.set(k, [id]);
      }
    }
  }
  say(`part_not_meeting: ${count} built triangles hashed`);
  const seen = new Uint32Array(count);
  let id0 = 0, stamp = 0;
  for (const r of built) {
    const n = r.P.length / 3, ntri = r.ix.length / 3;
    // connected pieces, corners joined by position (1 mm)
    const vid = new Map(), rep = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      const k = `${Math.round(r.P[3 * i] * 1000)},${Math.round(r.P[3 * i + 1] * 1000)},${Math.round(r.P[3 * i + 2] * 1000)}`;
      if (!vid.has(k)) vid.set(k, i);
      rep[i] = vid.get(k);
    }
    const par = Int32Array.from({ length: n }, (_, i) => i);
    const find = i => { while (par[i] !== i) { par[i] = par[par[i]]; i = par[i]; } return i; };
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = find(rep[r.ix[t]]), b = find(rep[r.ix[t + 1]]), c = find(rep[r.ix[t + 2]]);
      par[b] = a;
      par[find(c)] = a;
    }
    const comps = new Map();
    for (let t = 0; t < ntri; t++) {
      const c = find(rep[r.ix[3 * t]]), l = comps.get(c);
      if (l) l.push(t); else comps.set(c, [t]);
    }
    // one large piece is a building's shell, not a part of it
    if (comps.size < 2 && ntri > 2000) { id0 += ntri; continue; }
    for (const ts of comps.values()) {
      const vs = new Set();
      for (const t of ts) for (let q = 0; q < 3; q++) vs.add(rep[r.ix[3 * t + q]]);
      let zmin = Infinity, zmax = -Infinity, cx = 0, cy = 0, bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
      for (const i of vs) {
        const [x, y, z] = V(r, i);
        zmin = Math.min(zmin, z); zmax = Math.max(zmax, z); cx += x; cy += y;
        bx0 = Math.min(bx0, x); bx1 = Math.max(bx1, x); by0 = Math.min(by0, y); by1 = Math.max(by1, y);
      }
      cx /= vs.size; cy /= vs.size;
      if (!inBox(cx, cy)) continue;
      const g = ground.top(cx, cy);
      if (g === null || zmin - g < 1.5) continue; // standing on the ground
      if (Math.hypot(bx1 - bx0, by1 - by0) < 2 || /wire|cable|downspout|light|lamp|flag|banner|sign/i.test(`${r.node} ${r.mat}`)) continue;
      const mine = new Set(ts.map(t => id0 + t));
      // the other triangles filed in the cells a box meets, each once a call; none past 4000 cells, as in the hash
      const near = (lo, hi) => {
        const a = lo.map(v => Math.floor(v / H)), b = hi.map(v => Math.floor(v / H)), got = [];
        if ((b[0] - a[0] + 1) * (b[1] - a[1] + 1) * (b[2] - a[2] + 1) > 4000) return got;
        stamp++;
        for (let x = a[0]; x <= b[0]; x++) for (let y = a[1]; y <= b[1]; y++) for (let z = a[2]; z <= b[2]; z++) {
          for (const t of hash.get(cell(x, y, z)) ?? []) if (seen[t] !== stamp && !mine.has(t)) { seen[t] = stamp; got.push(triangle(t)); }
        }
        return got;
      };
      const corner = new Map(), at = i => corner.get(i) ?? corner.set(i, V(r, i)).get(i);
      const best = partGap(ts.map(t => [0, 1, 2].map(q => at(rep[r.ix[3 * t + q]]))), near);
      if (best > 0.15) add('part_not_meeting', { tile: r.tile, object: r.node, mat: r.mat }, [cx, cy, zmin],
        { gap_m: best === Infinity ? null : +best.toFixed(2), triangles: ts.length, height_m: +(zmax - zmin).toFixed(2) });
    }
    id0 += ntri;
  }
  say('part_not_meeting done');
}

// a roof slab (at least 1 m2) more than 1 m from any wall under it and outside the walls round it
function roofPastWalls({ local }) {
  const isRoof = r => (r.cat === 'rooftile' || /roof/i.test(`${r.node} ${r.mat}`)) && !/vent|fan|hood|rtu|curb|penthouse|equipment|solar|hatch|skylight/i.test(`${r.node} ${r.mat}`);
  // walls: steep built triangles within WALLS m, each as its longest edge in plan with its height range; the rays of
  // outside() run to the edge of them, so a roof as long as that still finds its far wall
  const segs = [];
  for (const r of prims) {
    if (!(r.bb[2] > box[0] - WALLS && r.bb[0] < box[2] + WALLS && r.bb[3] > box[1] - WALLS && r.bb[1] < box[3] + WALLS)) continue;
    if (r.kind || isRoof(r) || r.cat === 'glass' || /glazing|bark|leaf|tree|rail|fence|lamp|sign/i.test(`${r.cat} ${r.mat} ${r.node}`)) continue;
    for (const [a, b, c] of triangles(r, WALLS)) {
      if (upness(a, b, c) > 0.3) continue;
      let best = [a, b], bd = -1;
      for (const [u, v] of [[a, b], [b, c], [c, a]]) {
        const d = Math.hypot(u[0] - v[0], u[1] - v[1]);
        if (d > bd) { bd = d; best = [u, v]; }
      }
      segs.push([best[0][0], best[0][1], best[1][0], best[1][1], Math.min(a[2], b[2], c[2]), Math.max(a[2], b[2], c[2])]);
    }
  }
  const cells = indexWalls(segs);
  const S = 0.5, samples = [];
  for (const r of local) {
    if (!isRoof(r)) continue;
    const done = new Set();
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
      if (upness(a, b, c) < 0.5) continue;
      const d0 = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
      if (!d0) continue;
      const x0 = Math.ceil(Math.min(a[0], b[0], c[0]) / S), x1 = Math.floor(Math.max(a[0], b[0], c[0]) / S);
      const y0 = Math.ceil(Math.min(a[1], b[1], c[1]) / S), y1 = Math.floor(Math.max(a[1], b[1], c[1]) / S);
      for (let gx = x0; gx <= x1; gx++) for (let gy = y0; gy <= y1; gy++) {
        const x = gx * S, y = gy * S;
        if (!inBox(x, y) || done.has(gx * 1e6 + gy)) continue;
        const wa = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d0, wb = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d0;
        if (wa < 0 || wb < 0 || 1 - wa - wb < 0) continue;
        done.add(gx * 1e6 + gy);
        const z = wa * a[2] + wb * b[2] + (1 - wa - wb) * c[2], d = nearestWall(x, y, z, segs, cells);
        if (d > 1.0 && outside(x, y, z, segs, cells)) samples.push({ x, y, z, h: Math.min(d, 4.5), label: label(r) });
      }
    }
  }
  for (const c of clusters(samples, S)) {
    if (c.length < 4) continue;
    const s = summarize(c, p => p.h);
    add('roof_past_walls', split(s.label), [s.top.x, s.top.y, s.top.z], { area_m2: c.length * S * S, max_past_wall_m: +s.top.h.toFixed(2) });
  }
  say(`roof_past_walls: ${samples.length} samples`);
}

// glass at ground level, at least 1.8 m tall, that the walker passes through (glass is never solid) into a
// building with no rooms volume within 2 m: the walker ends up inside an empty shell
function walkIntoShell({ local, paving, softTop }) {
  const inRing = (x, y, ring) => {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  const nearRing = (x, y, ring, d) => ring.some((p, i) => {
    const q = ring[(i + 1) % ring.length], dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy;
    const u = L ? Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / L)) : 0;
    return Math.hypot(x - p[0] - u * dx, y - p[1] - u * dy) < d;
  });
  // the ground: the highest paving or soft top here or a metre to each side
  const groundAt = (x, y) => {
    let g = Math.max(paving.top(x, y) ?? -Infinity, softTop.top(x, y) ?? -Infinity);
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) g = Math.max(g, paving.top(x + dx, y + dy) ?? -Infinity, softTop.top(x + dx, y + dy) ?? -Infinity);
    return g;
  };
  const samples = [];
  for (const r of local) {
    if (r.kind || !passable(r)) continue;
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
      if (upness(a, b, c) > 0.3) continue;
      const x = (a[0] + b[0] + c[0]) / 3, y = (a[1] + b[1] + c[1]) / 3;
      if (!inBox(x, y)) continue;
      const zmin = Math.min(a[2], b[2], c[2]), zmax = Math.max(a[2], b[2], c[2]), g = groundAt(x, y);
      if (!isFinite(g) || zmin - g > 0.6 || zmax - g < 1.8) continue;
      if (volumes.some(v => inRing(x, y, v.ring) || nearRing(x, y, v.ring, 2))) continue;
      samples.push({ x, y, z: zmin, h: zmax - zmin, label: label(r) });
    }
  }
  for (const c of clusters(samples.map(p => ({ ...p, x: Math.round(p.x), y: Math.round(p.y) })), 1)) {
    const s = summarize(c, p => p.h);
    add('walk_into_shell', split(s.label), [s.x, s.y, s.top.z], { glass_triangles: c.length, note: 'ground-level glass, no rooms volume within 2 m' });
  }
  say(`walk_into_shell: ${samples.length} samples`);
}

// 2. the detectors on the primitives near one box, with its paving and the soft ground's top (near-horizontal) indexed
let treesDone = false;
function region() {
  const local = prims.filter(r => r.bb[2] > box[0] - 60 && r.bb[0] < box[2] + 60 && r.bb[3] > box[1] - 60 && r.bb[1] < box[3] + 60);
  const paving = new TopIndex(), softTop = new TopIndex(0.3);
  for (const r of local) {
    if (r.kind === 'paving') for (const [a, b, c] of triangles(r)) paving.add(a, b, c, label(r));
    else if (r.kind === 'soft') for (const [a, b, c] of triangles(r)) softTop.add(a, b, c, label(r));
  }
  // curbs, walls, steps and floors are neither paving nor soft ground: their tops count as ground, or the terrain under
  // a curb between a road and its sidewalk reads as a trench
  const built = new TopIndex(0.5);
  for (const r of local) if (!r.kind && !/bark|leaf|tree|shrub|hedge|glass|lamp|sign|rail|fence|wire/i.test(`${r.cat} ${r.mat} ${r.node}`)) for (const [a, b, c] of triangles(r)) built.add(a, b, c, label(r));
  say(`[${box}] ${paving.t.length} paving, ${softTop.t.length} soft triangles`);
  const ctx = { local, paving, softTop, built };
  if (run('ground_over_paving')) groundOverPaving(ctx);
  if (run('edge_over_ground')) edgeOverGround(ctx);
  if (run('bed_hump')) bedHump(ctx);
  if (run('dark_on_ground')) darkOnGround(ctx);
  if (run('bare_branches') && !treesDone) { treesDone = true; bareBranches(); }
  if (run('part_not_meeting')) partNotMeeting(ctx);
  if (run('roof_past_walls')) roofPastWalls(ctx);
  if (run('walk_into_shell')) walkIntoShell(ctx);
  if (run('tree_in_building')) treeInBuilding(ctx);
  if (run('tuft_through_paving')) tuftThroughPaving(ctx);
  if (run('trench_beside_paving')) trenchBesidePaving(ctx);
  if (run('ground_hole')) groundHole(ctx);
  if (run('ground_pit')) groundPit(ctx);
}

// lawn a grass tuft's height or less under paving the walker passes through (see-through paving, passable), with no
// solid surface over it: the viewer's tuft ray finds the lawn first, so tufts poke up through the paving (#307). The
// site build puts lawn DEPTH (3 cm, pave.mjs) under paving on purpose; solid paving over it stops the tuft ray
function tuftThroughPaving({ local }) {
  const clear = new TopIndex(), solid = new TopIndex(), lawn = new TopIndex(0.3);
  for (const r of local) {
    if (r.kind === 'paving') for (const [a, b, c] of triangles(r)) (passable(r) ? clear : solid).add(a, b, c, label(r));
    else if (r.kind === 'soft' && fixCat(r.mat, r.cat) === 'grass') for (const [a, b, c] of triangles(r)) lawn.add(a, b, c, label(r));
  }
  const samples = gapSamples(clear, lawn, -0.01, TUFT_H, inBox).filter(s => { const z = solid.top(s.x, s.y); return z === null || z <= s.z - s.gap; });
  for (const c of clusters(samples, 0.5)) {
    if (c.length < 2) continue;
    const s = summarize(c, p => -p.gap), pl = split(clear.at(s.top.x, s.top.y)[1]); // a grid point over the paving
    add('tuft_through_paving', split(s.label), [s.x, s.y, s.top.z], { area_m2: c.length * 0.25, min_gap_m: +s.top.gap.toFixed(3), paving: `${pl.tile}:${pl.object}` });
  }
  say(`tuft_through_paving: ${samples.length} samples`);
}

// soft ground beside a paving edge that drops steeper than 1 in 2 and rises again within 3 m: lowered terrain that
// reads as a trench (#307; pave.mjs SLOPE feathers it to a 1 in 2 bank, which this checks). The ground is the visible
// top out from the edge: paving, soft ground or a built top such as a curb
function trenchBesidePaving({ local, paving, softTop, built }) {
  const samples = [];
  for (const r of local) {
    if (r.kind !== 'paving') continue;
    const P = points(r), flat = [];
    for (let t = 0; t < r.ix.length; t += 3) if (upness(P[r.ix[t]], P[r.ix[t + 1]], P[r.ix[t + 2]]) >= 0.7) flat.push(r.ix[t], r.ix[t + 1], r.ix[t + 2]);
    for (const [i, j, k] of openEdges(P, flat)) {
      const o = outward(P, i, j, k);
      if (!o) continue;
      const m = Math.max(1, Math.round(Math.hypot(P[j][0] - P[i][0], P[j][1] - P[i][1]) / 0.5));
      for (let q = 0; q < m; q++) {
        const u = (q + 0.5) / m, x = P[i][0] + u * (P[j][0] - P[i][0]), y = P[i][1] + u * (P[j][1] - P[i][1]), z = P[i][2] + u * (P[j][2] - P[i][2]);
        if (!inBox(x, y)) continue;
        const ground = TRENCH_AT.map(d => {
          const ox = x + d * o[0], oy = y + d * o[1], h = softTop.top(ox, oy) ?? -Infinity, v = Math.max(paving.top(ox, oy) ?? -Infinity, h, built.top(ox, oy) ?? -Infinity);
          return [d, v === -Infinity ? null : v, v === h];
        });
        const t = trench(z, ground);
        if (t && !ground.find(([d]) => d === t.at)[2]) continue; // pave.mjs lowers soft ground only: a low point on paving or a built top is not its trench
        if (t) samples.push({ x, y, z, h: t.depth, at: t.at, label: label(r) });
      }
    }
  }
  for (const c of clusters(samples, 0.5)) {
    if (c.length < 3) continue;
    const s = summarize(c, p => p.h);
    add('trench_beside_paving', split(s.label), [s.x, s.y, s.top.z], { edge_m: c.length * 0.5, max_depth_m: +s.top.h.toFixed(2), low_at_m: s.top.at });
  }
  say(`trench_beside_paving: ${samples.length} samples`);
}

// a spot with no ground, paving or built top, ringed by ground within HOLE_RING metres on all four sides: the viewer
// shows the clear colour through it (#307: the white floor of a pit by Schmitt Hall). Named after the ground found nearest
function groundHole({ paving, softTop, built }) {
  // the skirt shows where no campus surface does (skirt_ground.mjs): ground there is no hole. Its triangles are large,
  // so they are not held to triNear's size limit
  const far = new TopIndex(0);
  for (const r of skirt) {
    if (r.bb[2] < box[0] - M || r.bb[0] > box[2] + M || r.bb[3] < box[1] - M || r.bb[1] > box[3] + M) continue;
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = V(r, r.ix[t]), b = V(r, r.ix[t + 1]), c = V(r, r.ix[t + 2]);
      if (Math.max(a[0], b[0], c[0]) > box[0] - M && Math.min(a[0], b[0], c[0]) < box[2] + M && Math.max(a[1], b[1], c[1]) > box[1] - M && Math.min(a[1], b[1], c[1]) < box[3] + M) far.add(a, b, c, label(r));
    }
  }
  const tops = [paving, softTop, built, far];
  const top = (x, y) => { let z = null; for (const g of tops) { const h = g.top(x, y); if (h !== null && (z === null || h > z)) z = h; } return z; };
  const samples = holes(top, box, HOLE_RING);
  for (const c of clusters(samples, 0.5)) {
    const s = summarize(c, () => 0);
    let near = null;
    for (let d = 0.5; !near && d <= HOLE_RING; d += 0.5) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const l = tops.map(g => g.at(s.x + d * dx, s.y + d * dy)).find(([z]) => z !== null);
      if (l) { near = l[1]; break; }
    }
    add('ground_hole', split(near ?? '?:no ground found|'), [s.x, s.y, s.top.z], { area_m2: c.length * 0.25 });
  }
  say(`ground_hole: ${samples.length} samples`);
}

// lawn that is the top surface with the open ground (lawn or paving, no floor or roof over it) 0.4 m or more higher
// 3 m round it in six of eight directions: a seam gap between two sources' ground that shows the terrain far under
// it (#307: a pit by Schmitt Hall with grass sides and a white floor)
function groundPit({ paving, softTop, built }) {
  const top = (x, y) => Math.max(paving.top(x, y) ?? -Infinity, softTop.top(x, y) ?? -Infinity, built.top(x, y) ?? -Infinity);
  const open = (x, y) => {
    const g = Math.max(paving.top(x, y) ?? -Infinity, softTop.top(x, y) ?? -Infinity), b = built.top(x, y);
    return g === -Infinity || (b !== null && b > g + 0.05) ? null : g;
  };
  const samples = pits((x, y) => softTop.top(x, y), top, open, box).map(p => ({ ...p, label: softTop.at(p.x, p.y)[1] }));
  for (const c of clusters(samples, 0.5)) {
    const s = summarize(c, p => -p.z);
    add('ground_pit', split(s.label), [s.x, s.y, s.top.z], { area_m2: c.length * 0.25 });
  }
  say(`ground_pit: ${samples.length} samples`);
}

// a tree whose foot stands under a built top 1 to 8 m over it: it grows out of a roof, a canopy or a deck (#247 row 7,
// a tree through the Cafe Diem pavilion). The foot is the base of the trunk: the lowest bark within FOOT_REACH of the
// tree's axis (#307)
function treeInBuilding({ local }) {
  const tops = new Ground();
  for (const r of local) {
    if (r.kind || /bark|leaf|tree|shrub|hedge|glass|lamp|sign|rail|fence|wire/i.test(`${r.cat} ${r.mat} ${r.node}`)) continue;
    const P = points(r);
    for (let t = 0; t < r.ix.length; t += 3) {
      const a = P[r.ix[t]], b = P[r.ix[t + 1]], c = P[r.ix[t + 2]];
      if (triNear(a, b, c) && upness(a, b, c) >= 0.5) tops.add(a, b, c);
    }
  }
  const seen = new Set();
  for (const r of trees) {
    if (!(r.cat === 'bark' || /bark|trunk/i.test(r.mat))) continue;
    let feet = r.low ?? r.at;
    if (r.up === 2) { const lo = axisLow(r.local, r.at[0][0], r.at[0][1], FOOT_REACH); feet = lo ? [lo] : []; }
    for (const f of feet) {
      if (!inBox(f[0], f[1])) continue;
      const k = `${r.tile}:${f[0].toFixed(1)},${f[1].toFixed(1)}`; if (seen.has(k)) continue; seen.add(k);
      const z = topBetween(tops, f[0], f[1], f[2] + 1, f[2] + 8);
      if (z !== null) add('tree_in_building', { tile: r.tile, object: r.mesh, mat: r.mat }, f, { roof_over_foot_m: +(z - f[2]).toFixed(2) });
    }
  }
}
// the lowest top of index g at (x, y) between heights lo and hi, or null
function topBetween(g, x, y, lo, hi) {
  const l = g.cells.get((Math.floor(x / 2) + 1e5) * 4e5 + Math.floor(y / 2) + 1e5);
  if (!l) return null;
  let best = null; const v = g.v;
  for (const t of l) {
    const o = 9 * t, ax = v[o], ay = v[o + 1], bx = v[o + 3], by = v[o + 4], cx = v[o + 6], cy = v[o + 7];
    const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); if (!d) continue;
    const wa = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, wb = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d, wc = 1 - wa - wb;
    if (wa < 0 || wb < 0 || wc < 0) continue;
    const z = wa * v[o + 2] + wb * v[o + 5] + wc * v[o + 8];
    if (z >= lo && z <= hi && (best === null || z < best)) best = z;
  }
  return best;
}

// 3. the box, or every REGION square over the main tiles (t_, n_t_)
if (box) region();
else {
  const xs = [], ys = [];
  for (const r of prims) if (/(^|_)t_/.test(r.tile)) { xs.push((r.bb[0] + r.bb[2]) / 2); ys.push((r.bb[1] + r.bb[3]) / 2); }
  const gx0 = Math.floor(Math.min(...xs) / REGION), gx1 = Math.floor(Math.max(...xs) / REGION);
  const gy0 = Math.floor(Math.min(...ys) / REGION), gy1 = Math.floor(Math.max(...ys) / REGION);
  for (let gx = gx0; gx <= gx1; gx++) for (let gy = gy0; gy <= gy1; gy++) {
    box = [gx * REGION, gy * REGION, (gx + 1) * REGION, (gy + 1) * REGION];
    region();
  }
}

writeFileSync(out, JSON.stringify({ dir, box: asked, findings, treeStats }, null, 1));
const by = new Map();
for (const f of findings) {
  const s = by.get(f.cls) ?? { n: 0, objects: new Set() };
  s.n++;
  s.objects.add(`${f.tile}:${f.object}`);
  by.set(f.cls, s);
}
for (const [cls, s] of by) console.log(`sweep ${cls}: ${s.n} findings, ${s.objects.size} objects`);
say(`${findings.length} findings written to ${out}`);
