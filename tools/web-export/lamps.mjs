// The campus's lamps as one list for the viewer (viewer/lamp-math.js): each tile's lamp heads and festoon bulbs, and the
// light they throw on the ground. The viewer keeps only the tiles near the eye in memory, and a detail level has no lamp heads:
// without the list only the ground near the visitor was lit after dark, and least of all on a phone.
//   node lamps.mjs DIR    (DIR: models/main of the site build, after the last cut; writes lamps.json, which manifest.py
//                          puts into manifest.json)
import { readdirSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { apply, compose, mul } from './mat4.mjs';
import { lampKind, lampsOf, packLamps, postHead } from '../../viewer/lamp-math.js';

const DIR = process.argv[2];
if (!DIR) { console.error('usage: node lamps.mjs DIR'); process.exit(64); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const found = { glows: [], lights: [] };
let tiles = 0;
for (const file of readdirSync(DIR).filter(f => /^([a-z0-9]+_)*t_-?\d+_-?\d+\.glb$/.test(f)).sort()) {
  const meshes = [];
  for (const node of (await io.read(`${DIR}/${file}`)).getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh) continue;
    const name = node.getName() || mesh.getName(), w = node.getWorldMatrix(), inst = node.getExtension('EXT_mesh_gpu_instancing');
    if (inst && !/^Lamp_/i.test(name)) continue;
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION'), glass = prim.getMaterial()?.getName();
      if (inst) {
        const [t, q, s] = ['TRANSLATION', 'ROTATION', 'SCALE'].map(k => inst.getAttribute(k)), posts = [];
        const head = postHead(pos.getMinNormalized([]), pos.getMaxNormalized([]));
        for (let i = 0; i < t.getCount(); i++) posts.push(...apply(mul(w, compose(t.getElement(i, []), q?.getElement(i, []), s?.getElement(i, []))), head));
        meshes.push({ name, posts });
      } else if (lampKind(glass, name)) {
        meshes.push({ name, glass, index: prim.getIndices()?.getArray() ?? null, xyz: Array.from({ length: pos.getCount() }, (_, i) => apply(w, pos.getElement(i, []))).flat() });
      }
    }
  }
  const { glows, lights } = lampsOf(meshes); // tile by tile, as the viewer does
  if (glows.length) tiles++;
  found.glows.push(...glows); found.lights.push(...lights);
}
writeFileSync(`${DIR}/lamps.json`, JSON.stringify(packLamps(found)));
console.log(`lamps: ${found.glows.length} heads and bulbs, ${found.lights.length} lights, in ${tiles} tiles`);
