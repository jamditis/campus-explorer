// University Hall: take the old building out of the north tiles (hlo-ceuh, Dec. 19, 2026).
// The exterior is rebuilt whole in the main model (uh_exterior.py). The north tiles still hold the old shell, its
// clock tower, caps and 525 window units; this removes every node that carries a University Hall part and fails
// if a tile holds none, or if a node mixes it with something else. Replaces ws431 n7 and ws438 t438_uh_gable.
//   NM=$PWD/tools/web-export/node_modules node uh_strip_old.mjs models/main/n_t_-1_1.glb models/main/n_t_-2_1.glb
import { createRequire } from 'node:module';
const require = createRequire((process.env.NM || process.cwd() + '/tools/web-export/node_modules') + '/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { prune, getBounds } = require('@gltf-transform/functions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const die = (m) => { console.error('FUH2 ' + m); process.exit(1); };
const OURS = /^(UH[ _]|University Hall )/;
const PART = /^(UH_win_|North_UH_clock|North_wall_UniversityHall|Clock (pale|dark))/;
const SITE = { x: [-201, -114], z: [-310, -219] }; // viewer metres, the building and its canopy
const files = process.argv.slice(2);
if (!files.length) die('usage: node uh_strip_old.mjs <tile.glb> [...]');
for (const file of files) {
  const doc = await io.read(file);
  let nodes = 0, tris = 0;
  for (const n of doc.getRoot().listNodes()) {
    const mesh = n.getMesh();
    if (!mesh) continue;
    const mats = mesh.listPrimitives().map((p) => p.getMaterial()?.getName() ?? '');
    const inst = n.getExtension('EXT_mesh_gpu_instancing');
    // the window units' glass uses a shared material: an instanced set that fills the units is theirs
    const ours = OURS.test(n.getName()) || mats.some((m) => PART.test(m)) || (inst && mats.every((m) => m === 'North_Feliciano_glass_dark' || m === 'UH_win_glass_thin'));
    if (!ours) continue;
    if (!inst) {
      const b = getBounds(n);
      if (b.min[0] < SITE.x[0] || b.max[0] > SITE.x[1] || b.min[2] < SITE.z[0] || b.max[2] > SITE.z[1]) die(`${n.getName()} reaches past University Hall in ${file}; nothing written`);
    }
    const per = mesh.listPrimitives().reduce((a, p) => a + (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3, 0);
    tris += per * (inst ? inst.getAttribute('TRANSLATION').getCount() : 1);
    nodes++;
    n.dispose();
  }
  // a fresh export after the main scene's new University Hall has none of the old one left: nothing to do
  if (!nodes) { console.log(`FUH2 ${file}: no old University Hall part; unchanged`); continue; }
  await doc.transform(prune());
  const left = doc.getRoot().listNodes().filter((n) => n.getMesh());
  await io.write(file, doc);
  console.log(`FUH2 ${file}: -${nodes} nodes, -${tris} triangles drawn; ${left.length} mesh nodes left` + (left.length ? ': ' + left.slice(0, 8).map((n) => n.getName() || n.getMesh().listPrimitives()[0].getMaterial()?.getName()).join(', ') : ''));
}
