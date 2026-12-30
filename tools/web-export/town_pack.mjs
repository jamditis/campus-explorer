// The raw model of tools/town/build.py as the files the viewer loads: points shared, meshopt, 16-bit places.
//   node tools/web-export/town_pack.mjs RAW.glb OUT.glb ABOUT.json      one file (Newark); writes the json: its size and hash, and what the viewer needs of the place
//   node tools/web-export/town_pack.mjs RAW_DIR OUT_DIR ABOUT.json      a file for each square of the map (Bloomfield); the json lists them, each with its middle
import { NodeIO, getBounds } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { settle } from './settle.mjs';

const [raw, out, about] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** Writes `to` (all its meshes on one grid of a few millimetres, so that two that meet leave no gap), and gives its size and hash, the place that the raw file carries, and the middle of its ground. */
async function pack(from, to) {
  const doc = await io.read(from), scene = doc.getRoot().listScenes()[0], { place, ...extras } = scene.getExtras(); // the place is for the json
  scene.setExtras(extras);
  const { min, max } = getBounds(scene); let apart = 0;
  let most = 0; for (let k = 0, moved = 1; moved && k < 3; k++) { const did = settle(doc); apart += moved = did.moved; most = Math.max(most, did.most); } // a face that came forward can meet the next one
  await doc.transform(dedup(), weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizationVolume: 'scene', quantizeNormal: 8 }));
  await io.write(to, doc);
  const bytes = readFileSync(to);
  console.log(`${to}: ${bytes.length} bytes, ${doc.getRoot().listMeshes().length} meshes, ${apart} faces out of another's plane, by ${Math.round(most * 1000)} mm at the most`);
  return { file: { file: basename(to), bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') }, place, at: [0, 2].map(k => Math.round((min[k] + max[k]) / 2)) };
}
const save = data => about && writeFileSync(about, `${JSON.stringify(data, null, 1)}\n`);

if (!statSync(raw).isDirectory()) {
  const { file, place } = await pack(raw, out);
  save({ ...file, ...place });
} else {
  rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
  const squares = []; let far;
  for (const name of readdirSync(raw).filter(f => f.endsWith('.glb')).sort()) {
    const { file, at } = await pack(join(raw, name), join(out, name));
    if (name.endsWith('_far.glb')) far = file; else squares.push({ ...file, at });
  }
  const { about: text, ...place } = JSON.parse(readFileSync(join(raw, 'place.json')));
  save({ about: text, ...place, far, squares });
}
