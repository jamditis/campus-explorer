// University Hall (north model, n_ tiles; its .blend is missing fleet-wide, so this edits the published tile).
// sbx-cenorth, Dec. 19, 2026. Run from the repository root:
//   NM=tools/web-export/node_modules node n3_universityhall_colours.mjs models/main/n_t_-1_1.glb
// 1. The walls (North_wall_UniversityHall_stucco) were a 0.41 grey; the building is white Mission stucco in every
//    photo (refs university-hall/*). They take the white of the north model's other stucco, a shade darker
//    (North_Feliciano_stucco_white is 0.86), so the clock tower trim still reads.
// 2. The courtyard hip band's eave course used North_Feliciano_frame_maroon (0.08, 0.01, 0.01), a near-black line
//    that traced every step of the eaves. It takes a copy of the band's own tile red, a little darker (the eave
//    course in shade), so the roof reads as one clay roof. Colours by eye from the photos: UNVERIFIED.
// Fails loudly when a node or material is missing.
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const require = createRequire(resolve(process.env.NM || 'tools/web-export/node_modules', 'x.js'));
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const TAG = 'FNORTH3';
const file = process.argv[2];
const doc = await io.read(file);
const root = doc.getRoot();
const die = (m) => { console.error(TAG + ' ' + m); process.exit(1); };

const wall = root.listMaterials().find((m) => m.getName() === 'North_wall_UniversityHall_stucco') ?? die('missing material North_wall_UniversityHall_stucco');
wall.setBaseColorFactor([0.78, 0.76, 0.70, 1]);

const band = root.listNodes().find((n) => n.getName().startsWith('UH L1 courtyard hip band red tile')) ?? die('missing node UH L1 courtyard hip band red tile');
const prims = band.getMesh()?.listPrimitives() ?? [];
const tile = prims.map((p) => p.getMaterial()).find((m) => m?.getName() === 'North_tile_roof_hint') ?? die('band has no North_tile_roof_hint');
let n = 0;
for (const p of prims) {
  if (p.getMaterial()?.getName() !== 'North_Feliciano_frame_maroon') continue;
  const eave = tile.clone().setName('UH_eave_course_tile_red_UNVERIFIED');
  const [r, g, b, a] = tile.getBaseColorFactor();
  eave.setBaseColorFactor([r * 0.8, g * 0.8, b * 0.8, a]);
  p.setMaterial(eave);
  n++;
}
if (!n) die('band has no North_Feliciano_frame_maroon primitive');
await io.write(file, doc);
console.log(TAG, 'University Hall walls white, eave course tile red on', n, 'primitive(s) in', file);
