// Store the positions of the tiles on a grid of 2^-11 m through meshopt's EXPONENTIAL filter, so no point moves more
// than 0.25 mm. They went in as raw floats, whose last bits are noise that does not compress: positions were 79 % of
// what a visitor downloads in tiles, and this takes a quarter off a tile's gzip bytes. The viewer decodes them to the
// same Float32 attributes in the same workers (vendor's meshopt decoder), and a point that two tiles share stays shared.
//   node pos_grid.mjs FILE.glb [FILE.glb ...]   (rewrites a file in place only when it gets smaller)
// Byte-level: the rest of the file is copied, never decoded. Run it after the last step that writes tiles through
// gltf-transform and before share_geo.mjs, which stores equal views once. Points beyond 4 km (the far ground) move by
// no more than the last step of their own float (pack.mjs gridExp). Views with another filter or type are left alone.
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { parseGlb, buildGlb } from './tex.mjs';
import { compactBin } from './geoshare.mjs';
import { gridExp } from './pack.mjs';

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const BITS = 11, MESHOPT = 'EXT_meshopt_compression', FLOAT = 5126, STRIDE = 12;
const wire = u8 => gzipSync(u8, { level: 6 }).byteLength; // what GitHub Pages sends

/** The accessors of each view that holds nothing but unfiltered float positions in the file's own binary chunk. */
function positionViews(json) {
  const positions = new Set(), of = new Map(), other = new Set();
  for (const m of json.meshes || []) for (const p of m.primitives) {
    positions.add(p.attributes.POSITION);
    for (const [k, a] of Object.entries(p.attributes)) if (k !== 'POSITION') other.add(a);
    for (const t of p.targets || []) for (const a of Object.values(t)) other.add(a);
  }
  json.accessors?.forEach((a, i) => {
    if (a.bufferView === undefined) return;
    const m = json.bufferViews[a.bufferView].extensions?.[MESHOPT], good = positions.has(i) && !other.has(i) && !a.sparse
      && a.type === 'VEC3' && a.componentType === FLOAT && m?.buffer === 0 && m.mode === 'ATTRIBUTES'
      && (m.filter ?? 'NONE') === 'NONE' && m.byteStride === STRIDE && (a.byteOffset || 0) % STRIDE === 0;
    of.set(a.bufferView, good && of.get(a.bufferView) !== null ? [...(of.get(a.bufferView) ?? []), a] : null);
  });
  return [...of].filter(([, accessors]) => accessors);
}

let before = 0, after = 0, views = 0, most = 0;
for (const f of process.argv.slice(2)) {
  const raw = readFileSync(f), { json, bin } = parseGlb(raw), put = new Map();
  for (const [i, accessors] of positionViews(json)) {
    const m = json.bufferViews[i].extensions[MESHOPT], from = m.byteOffset || 0, was = new Uint8Array(m.count * STRIDE);
    MeshoptDecoder.decodeGltfBuffer(was, m.count, STRIDE, bin.subarray(from, from + m.byteLength), m.mode, 'NONE');
    const old = new Float32Array(was.buffer), { words, floats } = gridExp(old, BITS);
    const packed = MeshoptEncoder.encodeGltfBuffer(new Uint8Array(words.buffer), m.count, STRIDE, 'ATTRIBUTES');
    const back = new Uint8Array(was.length);
    MeshoptDecoder.decodeGltfBuffer(back, m.count, STRIDE, packed, m.mode, 'EXPONENTIAL');
    const now = new Float32Array(back.buffer);
    if (now.some((v, k) => v !== floats[k])) throw new Error(`pos_grid ${f}: view ${i} does not decode to what was stored`);
    if (packed.byteLength >= m.byteLength) continue;
    for (let k = 0; k < now.length; k++) if (Math.abs(old[k]) < 4096) most = Math.max(most, Math.abs(now[k] - old[k]));
    for (const a of accessors) { // the boxes the viewer culls by
      const start = (a.byteOffset || 0) / 4; a.min = [Infinity, Infinity, Infinity]; a.max = [-Infinity, -Infinity, -Infinity];
      for (let k = 0; k < a.count * 3; k++) { const v = now[start + k], c = k % 3; a.min[c] = Math.min(a.min[c], v); a.max[c] = Math.max(a.max[c], v); }
    }
    m.filter = 'EXPONENTIAL'; put.set(m, packed); views++;
  }
  const size = wire(raw); before += size;
  const out = put.size ? buildGlb(json, compactBin(json, bin, put)) : raw, small = put.size ? wire(out) : size;
  if (small >= size) { after += size; continue; }
  writeFileSync(f + '.part', out); renameSync(f + '.part', f); after += small;
}
console.log(`pos_grid: ${views} views, ${(before / 1e6).toFixed(1)} -> ${(after / 1e6).toFixed(1)} MB gzip, no point moved more than ${(most * 1000).toFixed(3)} mm`);
