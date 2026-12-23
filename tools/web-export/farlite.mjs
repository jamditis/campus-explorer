// The town's trees for the lite profile: one in KEEP of far_trees.bin, wider and a little higher, so that a phone sees
// woods and yards round the campus and not bare lawn. They are taken along a Morton curve (near trees follow each
// other on it), so every part of the town keeps its share. Pure, and run by site.sh after ground_far.mjs:
//   node farlite.mjs DIR       (DIR: models/main of the site build; writes lite/far_trees.bin)
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const KEEP = 4;
const WIDER = 1.8, HIGHER = 1.2; // UNVERIFIED, set by eye: four crowns of radius r cover what one of 2 r covers
const R_OF_H = 0.7; // a crown is at most so wide for its height

/** The bits of a 16-bit number, each followed by a 0. */
const spread = n => { let v = n & 0xffff; v = (v | v << 8) & 0x00ff00ff; v = (v | v << 4) & 0x0f0f0f0f; v = (v | v << 2) & 0x33333333; return (v | v << 1) & 0x55555555; };

/** Rows of float32 [x, y, z, crown radius, height] in three.js axes, as in far_trees.bin. */
export function liteTrees(a) {
  const n = Math.floor(a.length / 5), out = [];
  const code = i => (spread(Math.round(a[i * 5]) + 32768) | spread(Math.round(a[i * 5 + 2]) + 32768) << 1) >>> 0;
  const order = Array.from({ length: n }, (_, i) => [code(i), i]).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  for (let k = 0; k < n; k += KEEP) {
    const [x, y, z, r, h] = a.subarray(order[k][1] * 5, order[k][1] * 5 + 5), high = h * HIGHER;
    out.push(x, y, z, Math.min(r * WIDER, high * R_OF_H), high);
  }
  return new Float32Array(out);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const dir = process.argv[2]; if (!dir) { console.error('usage: node farlite.mjs DIR'); process.exit(64); }
  const file = `${dir}/far_trees.bin`;
  if (existsSync(file)) {
    const b = readFileSync(file), all = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), lite = liteTrees(all);
    writeFileSync(`${dir}/lite/far_trees.bin`, Buffer.from(lite.buffer));
    console.log(`farlite: ${all.length / 5} trees -> ${lite.length / 5} for the lite profile (${Math.round(lite.byteLength / 1024)} KB)`);
  }
}
