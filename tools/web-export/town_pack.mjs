// The raw model of tools/town/build.py as the files the viewer loads: points shared, meshopt, 16-bit places.
//   node tools/web-export/town_pack.mjs RAW_DIR OUT_DIR ABOUT.json
// A file for each square of the map, and a second one of what only a near eye sees there (`near`); the json lists them, each square with its middle, and has what the viewer needs of the place.
import { NodeIO, getBounds } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { packFar } from '../../viewer/trees-math.js';
import { liteTrees } from './farlite.mjs';
import { settle } from './settle.mjs';
import { joinTwins } from './twins.mjs';

const [raw, out, about] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/**
 * Writes each document of `docs` ({ name: document }: a square, and what only a near eye sees of it), its meshes on one grid of a few millimetres, so that two that meet
 * leave no gap, and gives for each its size and hash. The faces of all of them are put apart together, as they are drawn together.
 */
async function pack(docs) {
  const list = Object.values(docs), files = {}; let apart = 0, most = 0;
  for (let k = 0, moved = 1; moved && k < 3; k++) { const did = settle(list); apart += moved = did.moved; most = Math.max(most, did.most); } // a face that came forward can meet the next one
  for (const [name, doc] of Object.entries(docs)) {
    const to = join(out, name);
    // names kept: the viewer picks a surface by a material's name, and two alike in all but that are not one (a wall drawn as a roof)
    await doc.transform(dedup({ keepUniqueNames: true })); joinTwins(doc); // a measured part and its guesses are one mesh
    await doc.transform(weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizationVolume: 'scene', quantizeNormal: 8 }));
    await io.write(to, doc);
    const bytes = readFileSync(to); files[name] = { file: name, bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') };
    console.log(`${to}: ${bytes.length} bytes, ${doc.getRoot().listMeshes().length} meshes`);
  }
  console.log(`  ${apart} faces out of another's plane, by ${Math.round(most * 1000)} mm at the most`);
  return files;
}
/** The middle of a document's ground. */
const middle = doc => { const { min, max } = getBounds(doc.getRoot().listScenes()[0]); return [0, 2].map(k => Math.round((min[k] + max[k]) / 2)); };

rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
const squares = [], names = readdirSync(raw).filter(f => f.endsWith('.glb')).sort(); let far;
for (const name of names) {
  if (name.includes('_near_')) continue; // with its square
  const doc = await io.read(join(raw, name)), at = middle(doc), near = name.replace(/_(?=-?\d+_-?\d+\.glb$)/, '_near_'), some = names.includes(near) && near !== name;
  const done = await pack({ [name]: doc, ...(some && { [near]: await io.read(join(raw, near)) }) });
  if (name.endsWith('_far.glb')) far = done[name]; else squares.push({ ...done[name], at, ...(some && { near: done[near] }) });
}
const { about: text, ...place } = JSON.parse(readFileSync(join(raw, 'place.json')));
/** The trees of the land round the place (tools/town/woods.py) as two packed lists, all of them and a phone's share, in a frame of their own. */
function packWoods(file) {
  const b = readFileSync(file), all = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), { min, max } = place.bounds, box = { x0: min[0], z0: min[2], x1: max[0], z1: max[2] };
  let x = Infinity, z = Infinity, wide = 0; for (let i = 0; i < all.length; i += 5) { x = Math.min(x, all[i]); z = Math.min(z, all[i + 2]); }
  x = Math.floor(x); z = Math.floor(z); for (let i = 0; i < all.length; i += 5) wide = Math.max(wide, all[i] - x, all[i + 2] - z);
  const frame = { x, z, per: Math.min(16, Math.floor(65535 / wide)) }, off = (a, c) => Math.hypot(Math.max(0, box.x0 - a, a - box.x1), Math.max(0, box.z0 - c, c - box.z1)); // metres from the place
  const put = (name, rows) => { const bytes = packFar(rows, frame); writeFileSync(join(out, name), bytes); console.log(`${name}: ${rows.length / 5} trees, ${bytes.length} bytes`); return { file: name, bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') }; };
  return { ...put('woods.bin', all), frame, lite: put('woods_lite.bin', liteTrees(all, off)) };
}
const woods = existsSync(join(raw, 'woods.bin')) ? packWoods(join(raw, 'woods.bin')) : undefined;
if (about) writeFileSync(about, `${JSON.stringify({ about: text, ...place, far, woods, squares }, null, 1)}\n`);
