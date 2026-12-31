// The raw model of tools/town/build.py as the files the viewer loads: points shared, meshopt, 16-bit places.
//   node tools/web-export/town_pack.mjs RAW_DIR OUT_DIR ABOUT.json
// A file for each square of the map, and a second one of what only a near eye sees there (`near`); the json lists them, each square with its middle, and has what the viewer needs of the place.
import { NodeIO, getBounds } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { settle } from './settle.mjs';

const [raw, out, about] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** Writes `to` (all its meshes on one grid of a few millimetres, so that two that meet leave no gap), and gives its size and hash, and the middle of its ground. */
async function pack(from, to) {
  const doc = await io.read(from), { min, max } = getBounds(doc.getRoot().listScenes()[0]); let apart = 0, most = 0;
  for (let k = 0, moved = 1; moved && k < 3; k++) { const did = settle(doc); apart += moved = did.moved; most = Math.max(most, did.most); } // a face that came forward can meet the next one
  await doc.transform(dedup(), weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizationVolume: 'scene', quantizeNormal: 8 }));
  await io.write(to, doc);
  const bytes = readFileSync(to);
  console.log(`${to}: ${bytes.length} bytes, ${doc.getRoot().listMeshes().length} meshes, ${apart} faces out of another's plane, by ${Math.round(most * 1000)} mm at the most`);
  return { file: { file: basename(to), bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') }, at: [0, 2].map(k => Math.round((min[k] + max[k]) / 2)) };
}

rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
const squares = [], near = new Map(); let far;
for (const name of readdirSync(raw).filter(f => f.endsWith('.glb')).sort()) {
  const { file, at } = await pack(join(raw, name), join(out, name));
  if (name.endsWith('_far.glb')) far = file; else if (/_near_/.test(name)) near.set(name.replace('_near_', '_'), file); else squares.push({ ...file, at });
}
for (const s of squares) if (near.has(s.file)) s.near = near.get(s.file);
const { about: text, ...place } = JSON.parse(readFileSync(join(raw, 'place.json')));
if (about) writeFileSync(about, `${JSON.stringify({ about: text, ...place, far, squares }, null, 1)}\n`);
