// Export check: a roof tile material must not export grey. A material the exporter tags `cat: rooftile` whose
// base colour has no texture and no hue (channels within GREY of each other) fails, unless the viewer draws it grey
// on purpose (barrel_tile, tile_course, eave_tile, SW_rooftile_cap_: viewer/tone.js). Catches a tile colour built
// from a noise chain, which the export flattens to 0.45 grey (MSU_Clay_Tile_Red on the Kasser roofs, #545).
//   node check_rooftile.mjs DIR      (DIR: models/main; reads DIR/*.glb)
// Exit 1 and a line per grey tile material when any is found; prints one summary line.
import { readdirSync } from 'node:fs';

export const GREY = 0.04;
const GREY_ON_PURPOSE = /barrel_tile|tile_course|eave_tile|^SW_rooftile_cap_/i;

/** True when a rooftile material would show grey: untextured base colour with no hue. */
export function greyTile(name, cat, rgba, textured) {
  if (cat !== 'rooftile' || textured || GREY_ON_PURPOSE.test(name)) return false;
  const [r, g, b] = rgba;
  return Math.max(r, g, b) - Math.min(r, g, b) < GREY;
}

async function main(dir) {
  // the glTF packages load only for the CLI: tests import greyTile without the export dependencies
  const { NodeIO } = await import('@gltf-transform/core');
  const { ALL_EXTENSIONS } = await import('@gltf-transform/extensions');
  const { MeshoptDecoder } = await import('meshoptimizer');
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  let n = 0; const bad = [];
  for (const f of readdirSync(dir).filter((x) => x.endsWith('.glb')).sort()) {
    for (const m of (await io.read(`${dir}/${f}`)).getRoot().listMaterials()) {
      n++;
      const cat = m.getExtras()?.cat;
      if (greyTile(m.getName(), cat, m.getBaseColorFactor(), !!m.getBaseColorTexture()))
        bad.push(`${f} ${m.getName()} ${m.getBaseColorFactor().slice(0, 3).map((v) => v.toFixed(3)).join(',')}`);
    }
  }
  for (const b of bad) console.log('grey roof tile:', b);
  console.log(`check_rooftile: ${n} materials, ${bad.length} roof tile materials grey`);
  process.exit(bad.length ? 1 : 0);
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node check_rooftile.mjs DIR'); process.exit(64); }
  await main(dir);
}
