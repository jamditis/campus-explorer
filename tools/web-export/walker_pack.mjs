// The raw walkers of tools/walker/build.py as the files the viewer loads: one skinned mesh with one material, and the clips.
//   node tools/web-export/walker_pack.mjs RAW_FOLDER models/walkers
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const [raw, out] = process.argv.slice(2);
await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const SHADE = 0.3, SHADE_OFF = 0.02; // the share of the triangles that throws the shadow, and how far off it may be, as a share of the height
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
mkdirSync(out, { recursive: true });
for (const file of readdirSync(raw).filter(f => f.endsWith('.json')).sort()) {
  const { bones, clips, mesh } = JSON.parse(readFileSync(join(raw, file))), name = file.slice(0, -5);
  const doc = new Document(), buffer = doc.createBuffer(), put = (type, array) => doc.createAccessor().setBuffer(buffer).setType(type).setArray(array);
  const nodes = bones.map(b => doc.createNode(b.name).setTranslation(b.at)), at = [];
  bones.forEach((b, i) => { if (b.parent !== null) nodes[b.parent].addChild(nodes[i]); at.push(b.at.map((v, k) => v + (b.parent === null ? 0 : at[b.parent][k]))); });
  const inverse = new Float32Array(16 * bones.length);
  at.forEach((p, i) => inverse.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -p[0], -p[1], -p[2], 1], 16 * i));
  const skin = doc.createSkin(name).setInverseBindMatrices(put('MAT4', inverse)).setSkeleton(nodes[0]); for (const n of nodes) skin.addJoint(n);
  const prim = doc.createPrimitive().setIndices(put('SCALAR', new Uint16Array(mesh.index))).setMaterial(doc.createMaterial('walker').setRoughnessFactor(0.85).setMetallicFactor(0).setDoubleSided(true))
    .setAttribute('POSITION', put('VEC3', new Float32Array(mesh.position))).setAttribute('NORMAL', put('VEC3', new Float32Array(mesh.normal))).setAttribute('COLOR_0', put('VEC4', new Float32Array(mesh.color)))
    .setAttribute('JOINTS_0', put('VEC4', new Uint8Array(mesh.joints))).setAttribute('WEIGHTS_0', put('VEC4', new Float32Array(mesh.weights)));
  doc.createScene(name).setExtras({ strides: Object.fromEntries(Object.entries(clips).filter(([, c]) => c.stride).map(([n, c]) => [n, c.stride])) }).addChild(nodes[0]).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)).setSkin(skin));
  for (const [clip, c] of Object.entries(clips)) {
    const n = c.hips.length / 3, times = put('SCALAR', Float32Array.from({ length: n }, (_, i) => c.seconds * i / (n - 1))), anim = doc.createAnimation(clip);
    const track = (node, path, type, array) => { const s = doc.createAnimationSampler().setInput(times).setOutput(put(type, new Float32Array(array))); anim.addSampler(s).addChannel(doc.createAnimationChannel().setTargetNode(node).setTargetPath(path).setSampler(s)); };
    track(nodes[0], 'translation', 'VEC3', c.hips); bones.forEach((b, i) => { if (c.turns[b.name]) track(nodes[i], 'rotation', 'VEC4', c.turns[b.name]); if (c.moves?.[b.name]) track(nodes[i], 'translation', 'VEC3', c.moves[b.name]); });
  }
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 13, quantizeNormal: 8, quantizeColor: 8, quantizeWeight: 8 }));
  // the same points in fewer triangles: what the viewer draws into the shadow map (viewer/avatar.js)
  const place = prim.getAttribute('POSITION'), points = new Float32Array(3 * place.getCount()); for (let i = 0; i < place.getCount(); i++) points.set(place.getElement(i, []), 3 * i);
  const [thin] = MeshoptSimplifier.simplify(new Uint32Array(prim.getIndices().getArray()), points, 3, Math.round(mesh.triangles * SHADE) * 3, SHADE_OFF, ['Prune']);
  doc.getRoot().listMeshes()[0].addPrimitive(prim.clone().setIndices(put('SCALAR', new Uint16Array(thin))));
  await io.write(join(out, `${name}.glb`), doc);
  const made = readFileSync(join(out, `${name}.glb`)), version = createHash('sha256').update(made).digest('hex').slice(0, 12); // goes into FILES of viewer/avatar-math.js
  console.log(`${name}.glb: ${made.length} bytes, version ${version}, ${mesh.triangles} triangles, ${thin.length / 3} for the shadow`);
}
