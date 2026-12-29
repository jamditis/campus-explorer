// The raw model of tools/newark/build.py as the file the viewer loads: points shared, meshopt, 16-bit places.
//   node tools/web-export/newark_pack.mjs RAW.glb OUT.glb NEWARK.json      (writes the json: the file's size and hash, and what the viewer needs of the place)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';

const [raw, out, about] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(raw);
const scene = doc.getRoot().listScenes()[0], { place, ...extras } = scene.getExtras(); // the place is for newark.json
scene.setExtras(extras);
await doc.transform(dedup(), weld(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 14, quantizeNormal: 8 }));
await io.write(out, doc);
const bytes = readFileSync(out);
if (about) writeFileSync(about, `${JSON.stringify({ file: basename(out), bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex'), about: 'Downtown Newark for the NJ Transit ride (viewer/ride.js), written by tools/web-export/newark_pack.mjs. Its own origin: Broad Street at Washington Park; x east, y up, z south, metres, NAVD88.', ...place }, null, 1)}\n`);
console.log(`${out}: ${bytes.length} bytes, ${doc.getRoot().listMeshes().length} meshes`);
