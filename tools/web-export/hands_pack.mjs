// The raw hands of tools/kit/hands.py as the files that viewer/card-held.js loads: one mesh each, colours on its points.
//   node tools/web-export/hands_pack.mjs RAW_FOLDER models/walkers
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const [raw, out] = process.argv.slice(2), TRIANGLES = { 'hand-hawk': 12000, 'hand-hawkette': 11400 }, MOST = 5000; // the feathers need more
await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
for (const file of readdirSync(raw).filter(f => /^hand-.*\.json$/.test(f)).sort()) {
  const mesh = JSON.parse(readFileSync(join(raw, file))), name = file.slice(0, -5), count = mesh.position.length / 3, seen = new Float32Array(6 * count);
  for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) { seen[6 * i + k] = Math.sqrt(mesh.color[3 * i + k]); seen[6 * i + 3 + k] = mesh.normal[3 * i + k]; } // the colour as the eye weighs it, and the way the skin faces
  const [thin] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(mesh.index), new Float32Array(mesh.position), 3, seen, 6, [0.5, 0.5, 0.5, 0.25, 0.25, 0.25], null, 3 * (TRIANGLES[name] ?? MOST), 0.01, []);
  const number = new Map(), take = a => Float32Array.from([...number.keys()].flatMap(i => a.slice(3 * i, 3 * i + 3)));
  const index = Uint16Array.from(thin, i => { if (!number.has(i)) number.set(i, number.size); return number.get(i); });
  const doc = new Document(), buffer = doc.createBuffer(), put = (type, array) => doc.createAccessor().setBuffer(buffer).setType(type).setArray(array);
  const prim = doc.createPrimitive().setIndices(put('SCALAR', index)).setMaterial(doc.createMaterial('hand').setRoughnessFactor(0.8).setMetallicFactor(0));
  for (const [key, from] of [['POSITION', mesh.position], ['NORMAL', mesh.normal], ['COLOR_0', mesh.color]]) prim.setAttribute(key, put('VEC3', take(from)));
  doc.createScene(name).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 13, quantizeNormal: 8, quantizeColor: 8 }));
  await io.write(join(out, `${name}.glb`), doc);
  const made = readFileSync(join(out, `${name}.glb`)), version = createHash('sha256').update(made).digest('hex').slice(0, 12); // goes into FILES of viewer/avatar-math.js
  console.log(`${name}.glb: ${made.length} bytes, version ${version}, ${index.length / 3} triangles`);
}
