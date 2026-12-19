// FNORTH12 cream walls on the published sw_ tiles (stands in for the plan patches n5, n9 and n10,
// which need a scripted rebuild that no host can run tonight; keep those patches for the next one).
//
//  - Dinallo and Machuga Heights (northeast): red brick becomes cream precast; the Machuga dining
//    shed roofs become clay tile red. MSU and Montclarion photos.
//  - Hawk Crossings (village): brown brick becomes cream siding; its coping maroon. Montclarion photos.
//  - Fenwick, Williams, Paul, Count Basie, Sinatra and Abbott-Costello (village): the brick texture
//    (read as grey stone blocks) becomes cream stucco. MSU aerial and Williams courtyard photos.
//
// In these tiles each material is used only by those buildings (the export joins one node per
// material per tile; checked over every sw_t_ tile and every plan file). The same brick colour on the
// north-east plant enclosure (sw_t_-1_3) is left alone. Colour and category only: no geometry, no new
// material, texture or draw call (the plaster and rooftile textures are already loaded).
// Shades UNVERIFIED.
//
// usage: NM=tools/web-export/node_modules node n12_sw_cream_walls.mjs models/main
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { existsSync } from 'node:fs';
const require = createRequire(resolve(process.env.NM || 'tools/web-export/node_modules', 'x.js'));
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const lin = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const CREAM = { name: 'SW_plaster_wall_ece6d8', hex: '#ece6d8', cat: 'plaster' };
const TILE_RED = { name: 'SW_rooftile_roof_a5543e', hex: '#a5543e', cat: 'rooftile' };
const MAROON = { name: 'SW_concrete_trim_7a2a2c', hex: '#7a2a2c', cat: 'concrete' };
const PLAN = {
  'sw_t_0_3.glb': { SW_brick_wall_8e4f3c: CREAM },
  'sw_t_1_4.glb': { SW_brick_wall_8e4f3c: CREAM, SW_metal_roof_876957: TILE_RED, SW_metal_roof_7a5a4c: TILE_RED },
  'sw_t_-2_3.glb': { SW_brick_wall_b39a80: CREAM, SW_concrete_trim_8c6e62: MAROON },
  'sw_t_-2_4.glb': { SW_brick_wall_b39a80: CREAM, SW_concrete_trim_8c6e62: MAROON },
  'sw_t_-2_5.glb': { SW_brick_wall_b39a80: CREAM, SW_concrete_trim_8c6e62: MAROON, SW_brick_wall_d3c2a2: CREAM },
  'sw_t_-2_6.glb': { SW_brick_wall_d8c6a4: CREAM, SW_brick_wall_d3c2a2: CREAM },
  'sw_t_-2_7.glb': { SW_brick_wall_d8c6a4: CREAM },
  'sw_t_-1_6.glb': { SW_brick_wall_d8c6a4: CREAM },
  'sw_t_-1_7.glb': { SW_brick_wall_d8c6a4: CREAM },
};

const dir = process.argv[2];
let total = 0;
for (const [tile, spec] of Object.entries(PLAN)) {
  const f = dir + '/' + tile;
  if (!existsSync(f)) { console.error('FNORTH12 FAIL missing tile ' + f); process.exit(1); }
  const doc = await io.read(f);
  const mats = doc.getRoot().listMaterials();
  for (const [from, to] of Object.entries(spec)) {
    const m = mats.find((x) => x.getName() === from);
    if (!m) { console.error(`FNORTH12 FAIL ${tile} has no ${from} (already applied?)`); process.exit(1); }
    if (m.getBaseColorTexture()) { console.error(`FNORTH12 FAIL ${from} has a texture`); process.exit(1); }
    m.setName(to.name).setBaseColorFactor([...lin(to.hex), 1]).setExtras({ ...m.getExtras(), cat: to.cat });
    total++;
  }
  await io.write(f, doc);
}
console.log(`FNORTH12 recoloured ${total} materials in ${Object.keys(PLAN).length} sw_ tiles (Heights, Hawk Crossings, Village)`);
