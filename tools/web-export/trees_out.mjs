// The tree meshes of a tile leave the published site, and a list of the trees takes their place (scene extras `treeList`,
// viewer/trees-math.js treeRows). The viewer grows its own trees: it took from the file where each one stands, how high and
// wide it is and its kind, and threw the meshes away, a third of all tile bytes. The viewer's own code finds the trees here
// (viewer/trees-find.js takeTrees), so each one is the same as before. The trunk of a plain tree (a mesh of its own) stays
// as a bare solid named Bark_tree, for the walker meets it. The tile's far version gets the same list, so a tile that
// comes in changes none of its trees; nobody walks in it, so it keeps no trunks. Shrubs and hedges stay.
//   node trees_out.mjs TILE.glb   (rewrites it and lod/TILE.glb beside it; a second run changes nothing)
// site.sh runs it after the far versions are built and before the images and the geometry are shared: it needs them inside.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { register } from 'node:module';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { buildGlb, keepShared, parseGlb, sharedRefs } from './tex.mjs';

register('../../tests/three-hook.mjs', import.meta.url); // the page's import map
globalThis.self ??= globalThis; // the loader looks for its page
const { GLTFLoader } = await import('../../vendor/addons/loaders/GLTFLoader.js');
const { takeTrees, SOLID } = await import('../../viewer/trees-find.js'), { treeRows } = await import('../../viewer/trees-math.js');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), INST = 'EXT_mesh_gpu_instancing';

/** A tile as the viewer gets it, without its pictures; each object says which node of the file it is (userData `node`). */
async function sceneOf(file) {
  const { json, bin } = parseGlb(readFileSync(file));
  if (json.buffers?.some(b => b.uri)) throw new Error(`${file}: its geometry is shared already (share_geo.mjs)`);
  for (const k of ['images', 'textures', 'samplers']) delete json[k];
  json.materials = json.materials?.map(({ name }) => ({ name })); // the name says bark or leaf
  json.nodes?.forEach((n, i) => { n.extras = { node: i }; });
  for (const k of ['extensionsUsed', 'extensionsRequired']) json[k] = json[k]?.filter(e => !/^(EXT_texture|KHR_texture|KHR_materials)/.test(e));
  const glb = buildGlb(json, bin);
  return (await loader.parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '')).scene;
}
/** Every mesh with its part of the file. The loader makes a node of one part a mesh, and a node of several parts a group with a mesh for each, in their order. */
const partsOf = root => { const out = []; root.traverse(o => { if (o.isMesh) out.push(o.userData.node !== undefined ? { o, node: o.userData.node, prim: 0 } : { o, node: o.parent.userData.node, prim: o.parent.children.indexOf(o) }); }); return out; };

/** The trees that the viewer finds in a tile's file. */
export async function readTrees(file) { return takeTrees(await sceneOf(file)); }

/** Takes the parts that the viewer took (`gone`: they left the scene; `solid`: trunks) out of the file, and puts the list in. */
async function rewrite(io, file, { gone, solid }, list, trunks) {
  const doc = await io.read(file), root = doc.getRoot(), nodes = root.listNodes(), out = new Set(gone.map(p => `${p.node}:${p.prim}`)), wood = new Set(solid.map(p => `${p.node}:${p.prim}`));
  let bark = null;
  for (const [n, node] of nodes.entries()) {
    const mesh = node.getMesh(), prims = mesh?.listPrimitives() ?? []; if (!prims.some((_, i) => out.has(`${n}:${i}`) || wood.has(`${n}:${i}`))) continue;
    const own = doc.createMesh(mesh.getName()).setExtras(mesh.getExtras()); // other nodes may draw the same mesh
    prims.forEach((p, i) => {
      if (wood.has(`${n}:${i}`)) { if (trunks) own.addPrimitive(doc.createPrimitive().setAttribute('POSITION', p.getAttribute('POSITION')).setIndices(p.getIndices()).setMaterial(bark ??= doc.createMaterial(SOLID.name))); }
      else if (!out.has(`${n}:${i}`)) own.addPrimitive(p);
    });
    if (own.listPrimitives().length) node.setMesh(own); else { node.setMesh(null).setExtension(INST, null); own.dispose(); if (!node.listChildren().length) node.dispose(); }
  }
  const scene = root.listScenes()[0]; scene.setExtras({ ...scene.getExtras(), ...(list.rows.length && { treeList: list }) });
  await doc.transform(prune({ propertyTypes: [PropertyType.MESH, PropertyType.PRIMITIVE, PropertyType.MATERIAL, PropertyType.TEXTURE, PropertyType.ACCESSOR], keepAttributes: true, keepLeaves: true, keepSolidTextures: true }));
  root.listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const glb = keepShared(await io.writeBinary(doc), sharedRefs(root.listTextures().map(t => t.getURI()), file, file)); writeFileSync(file, glb); return glb.length;
}
/** The viewer's look for trees in a file: the trees, and the parts that it takes for them. */
async function find(file) {
  const scene = await sceneOf(file), all = partsOf(scene), trees = takeTrees(scene), left = new Set(partsOf(scene).map(p => p.o));
  return { trees, gone: all.filter(p => !left.has(p.o)), solid: all.filter(p => left.has(p.o) && p.o.material === SOLID) };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const file = process.argv[2]; if (!file) { console.error('usage: node trees_out.mjs TILE.glb'); process.exit(64); }
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const has = f => parseGlb(readFileSync(f)).json.scenes[0].extras?.treeList, was = readFileSync(file).length, name = basename(file), far = join(dirname(file), 'lod', name);
  if (!has(file)) {
    const full = await find(file);
    if (full.trees.length) {
      const now = await rewrite(io, file, full, treeRows(full.trees), true);
      if (existsSync(far)) await rewrite(io, far, await find(far), treeRows(full.trees, { far: true }), false);
      console.log(`trees out: ${name}: ${full.trees.length} trees, ${(was / 1e6).toFixed(2)} -> ${(now / 1e6).toFixed(2)} MB`);
    }
  }
}
