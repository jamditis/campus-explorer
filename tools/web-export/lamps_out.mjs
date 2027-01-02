// Where the plain before New York has lamps, [x, z] in metres of the viewer's frame, for tools/skyline/wide.py.
//   node lamps_out.mjs plain.glb OUT.json
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { writeFileSync } from 'node:fs';

const [IN, OUT] = process.argv.slice(2);
if (!IN || !OUT) { console.error('usage: node lamps_out.mjs plain.glb OUT.json'); process.exit(64); }
await MeshoptDecoder.ready;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).read(IN);
const node = doc.getRoot().listNodes().find(n => n.getName() === 'BD_plain_lamps'), at = node.getMesh().listPrimitives()[0].getAttribute('POSITION'), t = node.getTranslation(), s = node.getScale();
const out = Array.from({ length: at.getCount() }, (_, i) => { const p = at.getElement(i, []); return [0, 2].map(k => Math.round(p[k] * s[k] + t[k])); });
writeFileSync(OUT, JSON.stringify(out)); console.log(`lamps_out: ${out.length} lamps`);
