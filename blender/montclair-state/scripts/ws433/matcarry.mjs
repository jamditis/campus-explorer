// usage: node matcarry.mjs <original.glb> <edited.glb> <out.glb>
// Carries material edits (factors, extras, alpha, doubleSided, removed texture slots) from a gltf-transform rewrite back
// onto the original file's JSON chunk, matching materials by position (gltf-transform keeps their order; names are
// carried too), so the binary chunk (meshopt-encoded geometry) stays
// byte for byte. Refuses when the edit changes the material count or adds a texture slot.
import { readFileSync, writeFileSync } from 'node:fs';
const [a, b, out] = process.argv.slice(2);
const read = f => { const buf = readFileSync(f), n = buf.readUInt32LE(12); return { buf, json: JSON.parse(buf.subarray(20, 20 + n).toString()), rest: buf.subarray(20 + n) }; };
const A = read(a), B = read(b);
if ((B.json.materials ?? []).length !== (A.json.materials ?? []).length) throw new Error('material count differs');
const SLOTS = ['baseColorTexture', 'metallicRoughnessTexture'], TOP = ['normalTexture', 'occlusionTexture', 'emissiveTexture'];
let changed = 0;
for (const [i, m] of (A.json.materials ?? []).entries()) {
  const e = B.json.materials[i];
  const before = JSON.stringify(m);
  m.name = e.name;
  const pa = (m.pbrMetallicRoughness ??= {}), pb = e.pbrMetallicRoughness ?? {};
  for (const k of ['baseColorFactor', 'metallicFactor', 'roughnessFactor']) { if (k in pb) pa[k] = pb[k]; else delete pa[k]; }
  for (const k of SLOTS) { if (k in pb && !(k in pa)) throw new Error('edit adds ' + k + ' to ' + m.name); if (!(k in pb)) delete pa[k]; }
  for (const k of TOP) { if (k in e && !(k in m)) throw new Error('edit adds ' + k + ' to ' + m.name); if (!(k in e)) delete m[k]; }
  for (const k of ['extras', 'alphaMode', 'alphaCutoff', 'doubleSided', 'emissiveFactor']) { if (k in e) m[k] = e[k]; else delete m[k]; }
  if (JSON.stringify(m) !== before) changed++;
}
let js = Buffer.from(JSON.stringify(A.json));
const pad = (4 - (js.length % 4)) % 4; js = Buffer.concat([js, Buffer.alloc(pad, 0x20)]);
const head = Buffer.alloc(20); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(20 + js.length + A.rest.length, 8);
head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4e4f534a, 16);
writeFileSync(out, Buffer.concat([head, js, A.rest]));
console.log('MATCARRY', out, 'materials changed', changed);
