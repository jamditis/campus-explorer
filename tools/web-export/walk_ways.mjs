// The joints of the campus's concrete walks: in the site build (site.sh), after the detail levels are made (no joint shows at their distance), each point of a walk (the kind `slabs` of
// viewer/surfaces.js) gets `_WAY`, the way along the walk there (walk_lines.mjs, viewer/walk-math.js). Runs on the copies in _site; no committed tile changes.
//   node walk_ways.mjs MODELS_DIR PATHS.json
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fixCat } from '../../viewer/cat.js';
import { surfaceOf } from '../../viewer/surfaces.js';
import { keepShared, sharedRefs } from './tex.mjs';
import { NONE, byWay, createWalks } from './walk_lines.mjs';

const [dir, paths] = process.argv.slice(2);
if (!paths) { console.error('usage: node walk_ways.mjs MODELS_DIR PATHS.json'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const LIES = 0.9; // the height of the normal of a face that one walks on
const STREET = 4; // a flag of paths.json

/** The walks of a tile: each primitive with its corners in the viewer's frame (x, y, z). */
function* walksOf(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue; const w = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      const m = prim.getMaterial(), name = m?.getName() ?? '', index = prim.getIndices(), pos = prim.getAttribute('POSITION');
      if (!index || surfaceOf(name, fixCat(name, m?.getExtras()?.cat ?? ''))?.kind !== 'slabs') continue;
      const e = [0, 0, 0], at = i => { pos.getElement(i, e); return [0, 1, 2].map(k => w[k] * e[0] + w[4 + k] * e[1] + w[8 + k] * e[2] + w[12 + k]); };
      yield { prim, P: Array.from({ length: pos.getCount() }, (_, i) => at(i)), ix: index.getArray() };
    }
  }
}
function lies(a, b, c) {
  const u = b.map((v, k) => v - a[k]), v = c.map((w, k) => w - a[k]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  return n[1] > LIES * Math.hypot(...n) && Math.hypot(...n) > 1e-6;
}

const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), tris = [], has = [];
for (const f of files) {
  let some = false;
  for (const { P, ix } of walksOf(await io.read(join(dir, f)))) { some = true; for (let t = 0; t < ix.length; t += 3) { const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]; if (lies(a, b, c)) tris.push([a[0], a[2], b[0], b[2], c[0], c[2]]); } }
  if (some) has.push(f);
}
if (!tris.length) { console.log('walk ways: no walk'); process.exit(0); }
const { nodes, edges } = JSON.parse(readFileSync(paths)), node = i => [nodes[2 * i], nodes[2 * i + 1]];
const walks = createWalks(tris, edges.filter(([, , flags]) => !(flags & STREET)).map(([a, b]) => [...node(a), ...node(b)]));

let points = 0, more = 0; const used = new Set();
for (const f of has) {
  const doc = await io.read(join(dir, f));
  for (const { prim, P, ix } of walksOf(doc)) {
    const sems = prim.listSemantics(), old = sems.map(s => prim.getAttribute(s)), data = old.map(a => { const n = a.getElementSize(), from = a.getArray(); return { n, from, to: [] }; });
    const index = [], ways = [], known = new Map();
    /** A point: the shares `b` of the corners `c`, with the way `w`. */
    const point = (c, b, w) => {
      const lone = b.findIndex(v => v === 1), key = lone >= 0 ? `${c[lone]}|${w}` : `${c.map((i, k) => `${i}:${b[k].toFixed(5)}`).sort()}|${w}`; let i = known.get(key); if (i !== undefined) return i;
      for (const { n, from, to } of data) for (let k = 0; k < n; k++) { const v = lone >= 0 ? from[c[lone] * n + k] : b.reduce((s, x, q) => s + x * from[c[q] * n + k], 0); to.push(from instanceof Float32Array ? v : Math.round(v)); }
      known.set(key, i = ways.length); ways.push(w); return i;
    };
    for (let t = 0; t < ix.length; t += 3) {
      const c = [ix[t], ix[t + 1], ix[t + 2]], p = c.map(i => [P[i][0], P[i][2]]), up = lies(...c.map(i => P[i])), m = [0, 1].map(k => (p[0][k] + p[1][k] + p[2][k]) / 3);
      if (!up) { const w = walks.wayAt(...m); index.push(...c.map((_, k) => point(c, [+(k === 0), +(k === 1), +(k === 2)], w))); continue; }
      for (const [b, w] of byWay(walks, p)) index.push(...b.map(s => point(c, s, w)));
    }
    points += P.length; more += ways.length - P.length; for (const w of ways) used.add(w);
    const buffer = old[0].getBuffer(), was = [...old, prim.getIndices()]; sems.forEach((s, k) => prim.setAttribute(s, old[k].clone().setArray(new data[k].from.constructor(data[k].to))));
    prim.setAttribute('_WAY', doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(ways)).setNormalized(true).setBuffer(buffer));
    prim.setIndices(prim.getIndices().clone().setArray(ways.length > 65535 ? new Uint32Array(index) : new Uint16Array(index)));
    for (const a of was) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  }
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = join(dir, f); writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
used.delete(NONE);
console.log(`walk ways: ${has.length} tiles, ${walks.pieces} pieces of walk, ${walks.places} broad places, joints ${used.size} ways, ${points} points and ${more} more where the way changes`);
