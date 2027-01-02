// Raised ground: in the site build (site.sh), a lawn that was modelled lower than the real ground comes up to it. For
// each place of raise_ground.json the soft ground inside its ring goes out of every tile, cut exactly at the ring
// (volume.mjs) a little inside it, and one lawn sheet takes its place, stretched between the heights the ring meets
// (raise.mjs), just under the lawn or paving there. The sheet runs on under what is left of the old ground, so no crack
// can open between the two. Paving, walls, plants and trees stay as
// they are, but for the sunk walks that a place names in `clears`: a plaza (`paving`: true) is laid over those.
// Old terrain drawn from the air counts as soft ground whatever its category, as it does in the viewer (look.js decorate). Runs on the committed tiles' copies in _site, after join_walks.mjs and before pave_ground.mjs.
//   node raise_ground.mjs MODELS_DIR [PLACES.json]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { getBounds } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { DEPTH, FLAT, kind, TERRAIN_REACH, TopIndex, upness } from './pave.mjs';
import { OUT, STEP } from './edges.mjs';
import { climb, meshName, sheet } from './raise.mjs';
import { cutVolume, inset, region } from './volume.mjs';
import { boxMeets, rewrite, toModel } from './glbcut.mjs';
import { having } from './outline.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const [dir, file = new URL('./raise_ground.json', import.meta.url)] = process.argv.slice(2);
if (!dir) { console.error('usage: node raise_ground.mjs MODELS_DIR [PLACES.json]'); process.exit(2); }
const LAP = 0.03; // metres: how far the sheet runs on under the old ground round it (0.2 m left steps up to 6 cm, as the two slope apart)
const UNDER = 0.002; // metres: how far under that ground its edge lies: nearly flush, as slope adds to the step that ground_edges.mjs reads
const places = JSON.parse(readFileSync(file, 'utf8')).places.map(p => ({ ...p, reg: region(p.ring), hole: region(inset(p.ring, p.walled ? -LAP : LAP)), removed: 0, cut: 0 }));
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort();
const OVER = 0.5; // metres over the rim's highest point up to which soft ground goes: what stands higher is a bank of its own.
// `over` gives a place its own: at a seam whose edge itself stands too high, that ridge is what has to go.
// A `walled` place has its ring inside walls: there the higher lawn goes too, cut just past the ring. Any of it left
// over the court would go under by pave_ground.mjs, which then banks the lawn behind the wall down to it

const clears = (p, mesh) => p.clears?.includes(mesh.getName()) ?? false; // old paving that sank with the ground, by mesh name
const points = (w, pos) => { const p = [0, 0, 0]; return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))); };
/** The primitives of `doc` that are paving or soft ground near a place, with their corners in the model frame. */
function* grounds(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const { min, max } = getBounds(node), near = places.filter(p => boxMeets([min[0], -max[2]], [max[0], -min[2]], p.reg.bx));
    if (!near.length) continue;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4 || !prim.getIndices()) continue;
      const m = prim.getMaterial(), mat = m?.getName() ?? '';
      const what = kind(mesh.getName(), mat, m?.getExtras()?.cat ?? '');
      if (!what) continue;
      const P = points(node.getWorldMatrix(), prim.getAttribute('POSITION')), ix = prim.getIndices().getArray();
      if (what === 'soft') { // a soft primitive whose triangles mostly stand up is a plant, not ground
        const ups = [];
        for (let t = 0; t < ix.length; t += 3) ups.push(upness(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]));
        ups.sort((a, b) => a - b);
        if (ups[ups.length >> 1] < FLAT) continue;
      }
      yield { node, mesh, prim, what, P, ix, near };
    }
  }
}

// 1. what each ring meets: the top paving, or the top soft ground where there is none
const paving = new TopIndex(), soft = new TopIndex(0.3);
const M = 2; // metres round a place's box that the ground is read in
const beside = having(dir, files, (_, [x0, y0, x1, y1]) => places.some(p => boxMeets([x0, y0], [x1, y1], p.reg.bx)));
const docs = new Map(), open = async f => docs.get(f) ?? docs.set(f, await io.read(`${dir}/${f}`)).get(f);
for (const f of beside) for (const { mesh, what, P, ix, near } of grounds(await open(f))) {
  const boxes = near.map(p => p.reg.bx);
  const gone = near.filter(p => clears(p, mesh)).map(p => p.reg.bx); // old paving that goes is no rim to meet
  for (let t = 0; t < ix.length; t += 3) {
    const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]];
    const lo = [Math.min(a[0], b[0], c[0]), Math.min(a[1], b[1], c[1])], hi = [Math.max(a[0], b[0], c[0]), Math.max(a[1], b[1], c[1])];
    if (gone.some(x => boxMeets(lo, hi, x))) continue;
    if (boxes.some(x => boxMeets(lo, hi, [x[0] - M, x[1] - M, x[2] + M, x[3] + M]))) (what === 'paving' ? paving : soft).add(a, b, c);
  }
}
const rim = (x, y) => {
  const p = paving.top(x, y), s = soft.top(x, y);
  return p !== null ? p - DEPTH : s !== null ? s - UNDER : null;
};
for (const p of places) {
  p.sheet = sheet(p.ring, rim, p.side);
  const up = climb(p.sheet);
  if (up) throw new Error(`${p.name}: the sheet climbs ${up.rise.toFixed(1)} m at ${up.at.map(v => v.toFixed(1)).join(', ')}: its rim meets a building there, not the ground`);
  // the step from the old ground, where it is cut, down to the sheet beside it, read as ground_edges.mjs reads it:
  // it hangs a dark face on a step over STEP
  const over = new TopIndex(0.3), { P, tris } = p.sheet, r = p.hole.ring;
  for (let t = 0; t < tris.length; t += 3) over.add(P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]);
  const turn = Math.sign(r.reduce((s, [x, y], i) => { const [u, v] = r[(i + 1) % r.length]; return s + x * v - u * y; }, 0));
  p.steps = r.flatMap(([x, y], i) => {
    const [u, v] = r[(i + 1) % r.length], l = Math.hypot(u - x, v - y), n = Math.ceil(l / 0.1), out = [];
    const into = [-turn * (v - y) / l * OUT, turn * (u - x) / l * OUT];
    for (let k = 0; k < n; k++) {
      const q = [x + (u - x) * k / n, y + (v - y) * k / n], old = soft.top(...q), z = over.top(q[0] + into[0], q[1] + into[1]);
      if (old !== null && z !== null && paving.top(...q) === null && old - z > STEP) out.push([...q, old - z]);
    }
    return out;
  });
  p.top = Math.max(...p.sheet.P.map(q => q[2])) + (p.over ?? (p.walled ? TERRAIN_REACH : OVER));
}

// 2. the old soft ground out of each ring, and the sheet into its own tile
for (const f of files.filter(f => beside.includes(f) || places.some(p => p.tile === f))) {
  const doc = await open(f); docs.delete(f);
  let changed = false;
  for (const { node, mesh, prim, what, P, ix, near } of [...grounds(doc)]) {
    const go = near.filter(p => what === 'soft' || clears(p, mesh));
    if (!go.length) continue;
    if (mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) throw new Error(`${f} ${mesh.getName()}: two nodes share this ground mesh`);
    const pts = { X: P.map(q => q[0]), Y: P.map(q => q[1]), Z: P.map(q => q[2]) }, added = [];
    let keep = Array.from(ix), n = 0;
    for (const p of go) {
      const r = cutVolume(pts, added, keep, p.hole, null, p.top);
      if (!r.removed && !r.cut) continue;
      keep = r.keep; n += r.removed + r.cut; p.removed += r.removed; p.cut += r.cut;
    }
    if (!n) continue;
    if (keep.length) rewrite(prim, P.length, added, keep);
    else { mesh.removePrimitive(prim); prim.dispose(); if (!mesh.listPrimitives().length) node.setMesh(null); }
    changed = true;
    console.log(`raise ground ${f} ${mesh.getName()}: ${n} triangles`);
  }
  for (const p of places.filter(p => p.tile === f)) {
    const root = doc.getRoot(), mat = root.listMaterials().find(m => m.getName() === p.material);
    if (!mat) throw new Error(`${p.name}: no material ${p.material} in ${f}`);
    const { P, tris } = p.sheet, nrm = P.map(() => [0, 0, 0]);
    for (let t = 0; t < tris.length; t += 3) {
      const [a, b, c] = [P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]], u = b.map((v, k) => v - a[k]), v = c.map((x, k) => x - a[k]);
      const g = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      for (let k = 0; k < 3; k++) for (let q = 0; q < 3; q++) nrm[tris[t + k]][q] += g[q];
    }
    const view = ([x, y, z]) => [x, z, -y], unit = q => { const l = Math.hypot(...q) || 1; return q.map(x => x / l); };
    const buffer = root.listBuffers()[0], name = meshName(p);
    const vec = a => doc.createAccessor().setType('VEC3').setArray(new Float32Array(a.flat())).setBuffer(buffer);
    const prim = doc.createPrimitive().setMaterial(mat).setAttribute('POSITION', vec(P.map(view))).setAttribute('NORMAL', vec(nrm.map(q => view(unit(q)))))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(P.length > 65535 ? new Uint32Array(tris) : new Uint16Array(tris)).setBuffer(buffer));
    (root.getDefaultScene() ?? root.listScenes()[0]).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
    p.placed = changed = true;
  }
  if (!changed) continue;
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
for (const p of places) {
  if (!p.placed) throw new Error(`${p.name}: no tile ${p.tile}`);
  const zs = p.sheet.P.map(q => q[2]);
  console.log(`raise ground: ${p.name}: ${p.removed} triangles out, ${p.cut} cut, a sheet of ${p.sheet.tris.length / 3} at ${Math.min(...zs).toFixed(2)} to ${Math.max(...zs).toFixed(2)} m; ${(p.steps.length / 10).toFixed(1)} m of its edge steps down 2 cm or more${p.steps.length ? `, ${Math.max(...p.steps.map(q => q[2])).toFixed(2)} m at most` : ''}`);
  if (process.env.STEPS) for (const q of p.steps) console.log(q.map(v => v.toFixed(2)).join(' '));
}
