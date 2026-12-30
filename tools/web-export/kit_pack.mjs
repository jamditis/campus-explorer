// The raw street kit of tools/kit/build.py as the file the viewer loads: points shared, meshopt, small numbers.
//   node tools/web-export/kit_pack.mjs RAW.glb models/kit/street.glb viewer/kit.json      the json: size, hash, and what the viewer knows of each prop
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname } from 'node:path';

const [raw, out, about] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(raw), scene = doc.getRoot().listScenes()[0], { kinds } = scene.getExtras();
scene.setExtras({});
await doc.transform(dedup({ keepUniqueNames: true }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 12, quantizeNormal: 8, quantizeColor: 8 }));
mkdirSync(dirname(out), { recursive: true }); await io.write(out, doc);
const bytes = readFileSync(out);
writeFileSync(about, `${JSON.stringify({ about: 'The street kit (tools/kit), written by tools/web-export/kit_pack.mjs: each prop with the metres past which it is not drawn, its triangles at three levels, the box a walker cannot enter and where its lamp is', file: basename(out), bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex'), kinds }, null, 1)}\n`);
console.log(`${out}: ${bytes.length} bytes, ${Object.keys(kinds).length} props`);
