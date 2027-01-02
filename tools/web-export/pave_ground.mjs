// Paving is the surface: in the site build (site.sh), every soft-ground vertex (lawn, bed, terrain, skirt) that stands
// from pave.FLUSH to pave.REACH over a walk, plaza, lot or road of any tile (pave.TERRAIN_REACH for terrain, pave.reach)
// goes to pave.DEPTH under it, so no grass shows through paving and a bed's edge runs on under the walk it meets
// (#241). Before it goes under, soft ground is split to pave.LMIN over the paving and cut exactly at the paving's outline
// (pave_cut.mjs, #269: the edges one paving triangle uses, with no paving beside them), so the part over the paving goes
// wholly under and the rest keeps its heights. Terrain that went under is feathered: its vertices off the paving within
// pave.FEATHER of them (in any primitive of its mesh) come down so that they stand at most pave.SLOPE times their plan distance over them, so the
// ground rises from the paving's edge as a bank, not a drop (#295); terrain triangles in that band, beside ground that
// went pave.DROP or more under, are split to pave.LMIN too. Moved vertices get the normals of the reshaped ground
// (pave.normals). The paving is read first from every tile (pave.kind, near-horizontal triangles only), so
// ground in one tile goes under paving in another. Runs on the committed tiles' copies in _site, so every export (the
// hourly sessions', the scripted build's, the far field's) gets it without a tile change. The paving and everything else
// stay as they are, and nothing goes up. A first pass does the same to the scripted builds' terrain paving
// (pave.sinksAsTerrain: not its asphalt) over the other sources' paving, as terrain, so the soft ground then meets it at its new heights.
//   node pave_ground.mjs MODELS_DIR [terrain | soft]   (one of the two passes alone; each can be shared out, share.mjs)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { DEPTH, DROP, FLUSH, inBand, ISLAND, kind, LAID_ON, lowered, lowPoints, normals, OUTWARD, overPaving, Points, reach, refine, settle, sinksAsTerrain, TERRAIN_PAVING, TERRAIN_REACH, TopIndex, topsOnly, under } from './pave.mjs';
import { cutOutline, Outline, stats } from './pave_cut.mjs';
import { rewrite, toModel } from './glbcut.mjs';
import { mine, out as outOf } from './share.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const [dir, pass] = process.argv.slice(2);
if (!dir || ![undefined, 'terrain', 'soft'].includes(pass)) { console.error('usage: node pave_ground.mjs MODELS_DIR [terrain | soft]'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const BESIDE = [[0.15, 0], [-0.15, 0], [0, 0.15], [0, -0.15]]; // metres: inside the paving when it lies here too
// soft ground at (x, y, z) nearly flush under paving `top` there, away from its edges: the two would flicker
const flickers = (paving, x, y, z, top) => top !== null && z <= top + FLUSH && z > top - DEPTH && BESIDE.every(([u, v]) => paving.top(x + u, y + v) !== null);
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort();
const kindOf = (mesh, prim) => kind(mesh.getName(), prim.getMaterial()?.getName(), prim.getMaterial()?.getExtras()?.cat ?? '');

const isPaving = (mesh, prim) => kindOf(mesh, prim) === 'paving';
const isTerrainPaving = (mesh, prim) => isPaving(mesh, prim) && sinksAsTerrain(mesh.getName(), prim.getMaterial()?.getExtras()?.cat ?? '');
const isSoft = (mesh, prim) => kindOf(mesh, prim) === 'soft';

// each non-instanced node with its triangle-list primitives that `want` (mesh, primitive) takes
function* nodes(doc, want) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const list = mesh.listPrimitives().filter(p => p.getMode() === 4 && p.getIndices() && want(mesh, p));
    if (list.length) yield { node, mesh, list };
  }
}
const points = (w, pos) => {
  const p = [0, 0, 0];
  return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p)));
};

// the paving primitives of every tile, each as its label and triangles in the model frame
async function pavingOf() {
  const out = [];
  for (const f of files) {
    const doc = await io.read(`${dir}/${f}`);
    for (const { node, mesh, list } of nodes(doc, isPaving)) for (const prim of list) {
      const P = points(node.getWorldMatrix(), prim.getAttribute('POSITION')), ix = prim.getIndices().getArray(), tris = [];
      for (let t = 0; t < ix.length; t += 3) tris.push([P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]);
      out.push({ label: `${f}:${mesh.getName()}`, terrain: TERRAIN_PAVING.test(mesh.getName()), tris: topsOnly(tris, OUTWARD.test(mesh.getName())) });
    }
  }
  return out;
}
const indexOf = prims => {
  const idx = new TopIndex();
  for (const { label, tris } of prims) for (const [a, b, c] of tris) idx.add(a, b, c, label);
  return idx;
};

// 1. terrain paving (pave.sinksAsTerrain) goes under the other sources' paving; 2. soft ground goes under all paving,
// the terrain paving at its new heights
if (pass !== 'soft') await sink(indexOf((await pavingOf()).filter(p => !p.terrain)), isTerrainPaving, 'terrain paving', false);
if (pass !== 'terrain') await sink(indexOf(await pavingOf()), isSoft, 'soft', true);

// Everything in `want` (soft ground, or terrain paving) that stands a little over `paving` (a TopIndex) goes under it;
// `subject` names it in the log. With `keepIslands`, a primitive laid on the paving (a median island, a planter) stays
// whole; terrain paving has none: a primitive of it lying on another source's paving is that paving drawn twice.
async function sink(paving, want, subject, keepIslands) {
  // its outline: the edges one paving triangle uses, merged across meshes and tiles, with no paving beside them and no
  // higher paving just inside them (pave_cut.Outline)
  const outline = new Outline(paving.t, paving.label, (x, y) => paving.top(x, y));
  stats.fine = stats.plain = 0;
  console.log(`pave ground: ${subject}: ${paving.t.length} paving triangles, ${outline.size} outline segments`);

  // 2. the soft ground near it, to tell the top soft ground from ground under it
  const soft = new TopIndex(0);
  for (const f of files) {
    const doc = await io.read(`${dir}/${f}`);
    for (const { node, mesh, list } of nodes(doc, want)) for (const prim of list) {
      const P = points(node.getWorldMatrix(), prim.getAttribute('POSITION')), ix = prim.getIndices().getArray();
      const r = reach(mesh.getName(), prim.getMaterial()?.getExtras()?.cat ?? '');
      for (let t = 0; t < ix.length; t += 3) {
        const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
        if (paving.meets(a, b, c)) soft.add(a, b, c, r);
      }
    }
  }
  console.log(`pave ground: ${subject}: ${soft.t.length} triangles near paving`);

  // 3. the top soft ground over paving goes under it
  let total = 0, added = 0, feathered = 0, cutTris = 0, trisBefore = 0, trisAfter = 0;
  const islands = new Set();
  for (const f of mine(dir, files)) {
    const doc = await io.read(`${dir}/${f}`);
    const what = new Map(); // 'soft mesh material <- paving' -> vertices moved
    for (const { node, mesh, list } of nodes(doc, want)) {
      const w = node.getWorldMatrix();
      // per primitive: its name, reach and model-frame vertices, or null when it is laid on paving (an island)
      const prims = list.map(prim => {
        const name = `${mesh.getName()} ${prim.getMaterial()?.getName() ?? ''}`;
        const r = reach(mesh.getName(), prim.getMaterial()?.getExtras()?.cat ?? '');
        const P0 = points(w, prim.getAttribute('POSITION')), n = P0.length;
        const tops = P0.map(([x, y]) => paving.top(x, y));
        if (keepIslands && (LAID_ON.test(name) || tops.filter(t => t !== null).length >= ISLAND * n)) {
          islands.add(`${f} ${name}`);
          return null;
        }
        return { prim, name, r, P0, n, tops, goes: P0.some(([x, y, z], i) => under(z, tops[i], r) !== z || flickers(paving, x, y, z, tops[i])) };
      });
      // terrain: the points of all its primitives that go DROP or more under, so the band beside them is split as well
      // (pave.inBand), across the seams of a mesh split by material too
      const low = new Points();
      for (const q of prims) if (q?.r === TERRAIN_REACH) {
        const ix = q.prim.getIndices().getArray();
        for (let t = 0; t < ix.length; t += 3) {
          const [a, b, c] = [q.P0[ix[t]], q.P0[ix[t + 1]], q.P0[ix[t + 2]]];
          if (paving.meets(a, b, c)) for (const p of lowPoints(paving, a, b, c, q.r, DROP)) low.add(...p);
        }
      }
      // per primitive: its triangles split over the paving (pave.refine), and whether any vertex of it, one the split
      // added included, goes under (paving can cross a coarse triangle and cover none of its corners)
      const splits = prims.map(q => {
        if (!q) return null;
        const { prim, r, P0, n, goes } = q;
        const P = { X: P0.map(p => p[0]), Y: P0.map(p => p[1]), Z: P0.map(p => p[2]) }, ix = Array.from(prim.getIndices().getArray());
        const split = refine(P, ix, (a, b, c) => overPaving(paving, soft, a, b, c, r) || (r === TERRAIN_REACH && inBand(paving, soft, low, a, b, c)));
        // then cut exactly at the paving's outline where any of it over the paving goes under (pave_cut.cutOutline), so
        // the part over the paving goes wholly under and the rest keeps its heights
        const c = cutOutline(P, split.tris, outline, (x, y) => paving.top(x, y), r, split.added);
        split.tris = c.tris;
        split.onLine = c.onLine;
        split.cut = c.cut;
        split.before = ix.length / 3;
        let sinks = goes;
        for (let i = n; !sinks && i < P.X.length; i++) sinks = under(P.Z[i], paving.top(P.X[i], P.Y[i]) ?? c.onLine.get(i)?.[0] ?? null, r) !== P.Z[i];
        return { split, sinks };
      });
      // terrain that goes under anywhere in this mesh feathers every terrain primitive of it
      const feather = prims.some((q, k) => q?.r === TERRAIN_REACH && splits[k].sinks);
      // per primitive: its plan, or null when nothing of it changes
      const plans = prims.map((q, k) => {
        if (!q) return null;
        const { name, r, n } = q, { split, sinks } = splits[k];
        return split.added.length || sinks || (feather && r === TERRAIN_REACH) ? { name, n, r, ...split } : null;
      });
      if (!plans.some(Boolean)) continue;
      // a mesh that two nodes share is changed for this node only: it gets a copy of its own first
      let own = list;
      if (mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) {
        const copy = doc.createMesh(mesh.getName());
        own = [];
        for (const p of mesh.listPrimitives()) {
          const c = p.clone();
          copy.addPrimitive(c);
          if (list.includes(p)) own.push(c);
        }
        node.setMesh(copy);
      }
      // a model-frame rise dz is (0, dz, 0) in the viewer frame; in the node's space, that through its inverse 3x3
      const m = [w[0], w[1], w[2], w[4], w[5], w[6], w[8], w[9], w[10]];
      const det = m[0] * (m[4] * m[8] - m[5] * m[7]) - m[3] * (m[1] * m[8] - m[2] * m[7]) + m[6] * (m[1] * m[5] - m[2] * m[4]);
      const up = [(m[5] * m[6] - m[3] * m[8]) / det, (m[0] * m[8] - m[2] * m[6]) / det, (m[2] * m[3] - m[0] * m[5]) / det];
      // the split triangles and their new corners (every attribute interpolated), on accessors of each primitive's own,
      // and its vertices in the model frame with the paving over each
      const done = [];
      own.forEach((prim, k) => {
        const plan = plans[k];
        if (!plan) return;
        rewrite(prim, plan.n, plan.added, plan.tris);
        const acc = prim.getAttribute('POSITION'), p = [0, 0, 0], m = acc.getCount();
        const X = new Array(m), Y = new Array(m), Z = new Array(m), tops = new Array(m), labels = new Array(m);
        for (let i = 0; i < m; i++) {
          [X[i], Y[i], Z[i]] = toModel(w, acc.getElement(i, p));
          [tops[i], labels[i]] = paving.at(X[i], Y[i]);
        }
        // a vertex the cut put on the outline takes the paving's height there when, stored, it lies a hair off the paving
        // (and so finds no paving, or an old walk under that paving's edge, to which it would go down: a dark opening)
        // (glbcut.rewrite compacts the vertices in the order the triangles first use them)
        if (plan.onLine.size) {
          const remap = new Int32Array(plan.n + plan.added.length).fill(-1);
          let next = 0;
          for (const v of plan.tris) if (remap[v] < 0) remap[v] = next++;
          for (const [v, [t, label]] of plan.onLine) {
            const i = remap[v];
            if (i >= 0 && (tops[i] === null || tops[i] < t)) [tops[i], labels[i]] = [t, label];
          }
        }
        cutTris += plan.cut;
        trisBefore += plan.before;
        trisAfter += plan.tris.length / 3;
        done.push({ prim, plan, X, Y, Z, tops, labels });
      });
      // the terrain vertices of all this mesh's primitives that go under, for the feather (pave.lowered)
      const sunk = new Points();
      for (const e of done) if (e.plan.r === TERRAIN_REACH) lowered(e.X, e.Y, e.Z, e.tops, e.plan.r, sunk);
      for (const e of done) {
        const { prim, plan, X, Y, Z, tops, labels } = e;
        // vertices over paving go down (pave.settle), and terrain beside them comes down to a bank; no triangle crosses
        // the paving's outline where it goes under (the cut above), so none rises over the paving from a lowered corner
        const acc = prim.getAttribute('POSITION'), p = [0, 0, 0], m = acc.getCount();
        const Z2 = settle(X, Y, Z, tops, plan.r, plan.r === TERRAIN_REACH ? sunk : undefined);
        // ground nearly flush under the paving, away from its edges, goes down to DEPTH under it too, or the two flicker
        for (let i = 0; i < m; i++) if (Z2[i] === Z[i] && flickers(paving, X[i], Y[i], Z[i], tops[i])) Z2[i] = tops[i] - DEPTH;
        const moved = new Uint8Array(m);
        for (let i = 0; i < m; i++) {
          const d = Z2[i] - Z[i];
          if (!d) continue;
          moved[i] = 1;
          acc.getElement(i, p);
          acc.setElement(i, [p[0] + up[0] * d, p[1] + up[1] * d, p[2] + up[2] * d]);
          const k2 = tops[i] === null ? `${plan.name}: feathered` : `${plan.name} <- ${labels[i]}`;
          what.set(k2, (what.get(k2) ?? 0) + 1);
          if (tops[i] === null) feathered++;
        }
        added += plan.added.length;
        if (plan.added.length) console.log(`pave ground ${f} ${plan.name}: ${plan.added.length} vertices added`);
        e.P = new Float64Array(3 * m);
        for (let i = 0; i < m; i++) e.P.set(acc.getElement(i, p), 3 * i);
        e.tris = prim.getIndices().getArray();
        e.moved = moved;
      }
      // the moved vertices, and those at the same position, get the normals of the reshaped ground (pave.normals, in the
      // node's own space); the others keep theirs
      normals(done).forEach((out, k) => {
        const nrm = done[k].prim.getAttribute('NORMAL');
        if (nrm) for (const [i, v] of out) nrm.setElement(i, v);
      });
    }
    if (!what.size) continue;
    for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
    // same encoding as `gltf-transform optimize --compress meshopt` wrote
    doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    const path = `${dir}/${f}`;
    writeFileSync(`${outOf(dir)}/${f}`, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
    for (const [k, n] of what) { console.log(`pave ground ${f} ${k}: ${n} vertices`); total += n; }
  }
  for (const k of [...islands].sort()) console.log(`pave ground: ${subject}: kept ${k} (laid on paving)`);
  console.log(`pave ground: ${subject}: ${cutTris} triangles cut at the paving's outline, ${stats.plain} split only at its edges where its runs were not plain (${stats.fine} vertices added to split them finer first); ${trisBefore} triangles split or cut became ${trisAfter}`);
  console.log(`pave ground: ${subject}: ${added} vertices added where triangles over paving or beside it were split or cut; ${total - feathered} vertices moved under paving, ${feathered} terrain vertices beside it feathered down`);
}
