// Lighter levels of the land's ground, for the full profile: far ground whose bumps are smaller than half a pixel does
// not need its triangles. A 1 m LiDAR terrain and the skirt round it were 0.61 of the 0.87 million triangles of land in a
// laptop's picture (the mean of 60 views, after land_split.mjs); with these levels they are 0.37 million, the draws the same.
//   node land_levels.mjs DIR   (DIR: models/main of the site build, right after land_split.mjs)
// Every piece of the ground (a `cell`: its number stands in the node's extras, here and in the file it comes from) gets the
// levels ERRORS, a file for each: DIR/land/<file>_<error>cm.glb. DIR/land/levels.json tells manifest.py which cells have
// which level, and the box of each cell; viewer/level-math.js `levelFor` picks one by its error on the screen.
// - A level is measured, and made again until no part of the ground lies farther from it than its error (landlevels.mjs
//   `thinned`); only loose specks of about that size go. Its shade counts too, by SHADE: a patch whose normal is 60
//   degrees off may be about 1.8 times the error wide, under a pixel. Without that the shade of a bank spread over the flat
//   ground at its foot.
// - Neighbours meet: a level keeps every corner that its cell shares with another one, so no crack opens whichever levels
//   stand side by side. Its corners are corners of the whole, with their stored bytes, so the light on them is the same.
// - Up and down a level is FLAT times closer than sideways. Roads, walks and floors lie a few centimetres over this ground,
//   and with the full error it came up through them in streaks. At 4 it still does through 0.1 % of that paving at 12 cm,
//   1 % at 50 cm and 10 % at 2 m, but by less than a pixel from where these levels are taken.
// - The last level holds every cell: with that file in (1.5 MB for all three), the land is there whole.
// The light profile has none: its ground (lite/) is lighter than these levels (0.27 million triangles a picture with it,
// 0.41 with them).
// The whole pieces stay what a walker stands on, and what is drawn close by.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { levelsOf } from './landlevels.mjs';
import { buildGlb, parseGlb } from './tex.mjs';

const LAND = ['context', 'n_context', 'skirt'], ERRORS = [0.03, 0.12, 0.5, 2], FLAT = 4, SHADE = 0.25; // metres, finest first

const dir = process.argv[2];
if (!dir) { console.error('usage: node land_levels.mjs DIR'); process.exit(64); }
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const tools = {
  decode(m, bytes, filter) {
    const out = new Uint8Array(m.count * m.byteStride);
    MeshoptDecoder.decodeGltfBuffer(out, m.count, m.byteStride, bytes, m.mode, filter);
    return out;
  },
  encode: (bytes, count, stride, mode) => MeshoptEncoder.encodeGltfBuffer(bytes, count, stride, mode),
  simplify: (index, P, lock, err, N) =>
    MeshoptSimplifier.simplifyWithAttributes(index, P, 3, N, 3, [SHADE, SHADE, SHADE], lock, 0, err, ['ErrorAbsolute', 'Prune'])[0],
};
const cm = err => `${Math.round(err * 100)}cm`, list = {};
mkdirSync(join(dir, 'land'), { recursive: true });
for (const name of LAND) {
  const path = join(dir, `${name}.glb`); if (!existsSync(path)) continue;
  const { json, bin } = parseGlb(readFileSync(path)), made = levelsOf(json, bin, { errors: ERRORS, flat: FLAT, ...tools });
  if (!made) continue;
  const levels = made.levels.map(l => {
    const file = `land/${name}_${cm(l.err)}.glb`, glb = buildGlb(l.json, l.bin); writeFileSync(join(dir, file), glb);
    return { file, bytes: glb.length, err: l.err, cells: l.cells, triangles: l.triangles };
  });
  writeFileSync(path, buildGlb(made.json, bin)); // the same meshes, now with the numbers of their cells
  list[`${name}.glb`] = { cells: made.boxes, levels: levels.map(({ triangles, ...l }) => l) };
  const told = levels.map(l => `${cm(l.err)} ${l.cells.length} cells, ${l.triangles} triangles, ${(l.bytes / 1e6).toFixed(2)} MB`);
  console.log(`land levels ${name}.glb: ${made.boxes.length} cells; ${told.join('; ')}`);
}
if (!Object.keys(list).length) { console.error(`land levels: no pieces of ground in ${dir} (land_split.mjs runs first)`); process.exit(1); }
writeFileSync(join(dir, 'land', 'levels.json'), JSON.stringify(list));
