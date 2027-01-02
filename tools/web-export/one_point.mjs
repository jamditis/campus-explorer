// Points that stand twice in a mesh, alike to the last bit in all that they carry (place, normal, colour, place in a picture), become one. In the site build (site.sh): the town's squares
// before their lists for the distance are made, the campus's files after the last step that cuts them. The ground steps give each piece of a cut its own corners, and packing puts points
// on a grid after it looked for twins. No triangle changes: each must have the same numbers at its three corners as before, or the build stops. The chip and the download have less to hold.
//   node one_point.mjs MODELS_DIR...
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { createHash } from 'node:crypto';
import { readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { keepShared, sharedRefs } from './tex.mjs';

const MANY = 100; // fewer than this are not worth a new file

/** The numbers at the corners of a mesh, triangle after triangle: one hash for all, whatever the points' order. */
function corners(prim) {
  const h = createHash('sha256'), index = prim.getIndices()?.getArray();
  for (const name of prim.listSemantics().sort()) {
    const a = prim.getAttribute(name), from = a.getArray(), n = a.getElementSize(), count = index?.length ?? a.getCount(), all = new from.constructor(count * n);
    for (let i = 0; i < count; i++) { const p = (index ? index[i] : i) * n; for (let k = 0; k < n; k++) all[i * n + k] = from[p + k]; }
    h.update(`${name} ${n} ${a.getNormalized()} ${from.constructor.name}`).update(new Uint8Array(all.buffer));
  }
  return h.digest('hex');
}
const prims = doc => doc.getRoot().listMeshes().flatMap(m => m.listPrimitives());
const points = doc => [...new Set(prims(doc).map(p => p.getAttribute('POSITION')))].reduce((n, a) => n + (a?.getCount() ?? 0), 0);

/** Makes twins one in `doc`: [points before, points after]. */
export async function unTwin(doc) {
  const was = points(doc), before = prims(doc).map(corners); await doc.transform(weld());
  prims(doc).forEach((p, i) => { if (corners(p) !== before[i]) throw new Error(`one_point: ${p.getMaterial()?.getName()} has another corner than before`); }); return [was, points(doc)];
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dirs = process.argv.slice(2); if (!dirs.length) { console.error('usage: node one_point.mjs MODELS_DIR...'); process.exit(2); }
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  for (const dir of dirs) {
    let all = 0, gone = 0, files = 0;
    for (const f of readdirSync(dir).filter(f => f.endsWith('.glb')).sort()) {
      const path = join(dir, f), doc = await io.read(path), [was, now] = await unTwin(doc); all += was; if (was - now < MANY) continue; gone += was - now; files++;
      doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE }); // no filter: it would round the normals again
      writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
    }
    console.log(`one_point: ${dir.split('/').slice(-2).join('/')}: ${gone} of ${all} points stood twice, in ${files} files`);
  }
}
