// The red maple at Cole Hall's west end, 5 % inside the hall (#243). Its plan point moved (core_trees.json, Tree_001); this
// moves the same tree in the published scripted tile, so the area needs no new export:
//   node blender/montclair-state/scripts/ws444/t444_cole_maple.mjs models/main/sw_t_-2_-1.glb
// tile_scripts.json lists it, so build_web.sh runs it on every fresh export; a tile with the tree at its new place is left
// alone, and a tile with no such tree at either place stops the export.
import { createRequire } from 'node:module';
const require = createRequire((process.env.NM || process.cwd() + '/tools/web-export/node_modules') + '/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const OLD = [-174.2, 105.2], MOVE = [-5.2, -0.52, -3.0]; // viewer metres: x east, y up, z south

const [file] = process.argv.slice(2);
const doc = await io.read(file);
const maples = ([x, z]) => doc.getRoot().listNodes().filter(n => {
  const t = n.getWorldMatrix().slice(12, 15);
  return n.getMesh()?.getName().startsWith('Tree_RedMaple') && Math.hypot(t[0] - x, t[2] - z) < 0.1;
});
const nodes = maples(OLD);
if (!nodes.length && maples([OLD[0] + MOVE[0], OLD[1] + MOVE[2]]).length) { console.log('FTMAPLE the tree is at its new place already'); process.exit(0); }
if (!nodes.length) { console.error('FTMAPLE no red maple at the old or the new place; nothing written'); process.exit(1); }
for (const n of nodes) {
  if (n.getParentNode()?.getWorldMatrix().some((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) > 1e-6)) { console.error('FTMAPLE its parent has a transform; nothing written'); process.exit(1); }
  n.setTranslation(n.getTranslation().map((v, i) => v + MOVE[i]));
}
await io.write(file, doc);
console.log(`FTMAPLE moved ${nodes.length} node(s), now at ${nodes[0].getTranslation().map(v => v.toFixed(2))}`);
