// The town's trees as the viewer loads them: far_trees.bin packed (viewer/trees-math.js packFar: 8 bytes a tree, not 20),
// and a share of them for the lite profile, wider and a little higher, so that a phone sees the woods and yards round the
// campus and not bare lawn: one in two near the campus, where they stand behind its fields and halls, one in five farther
// off. They are taken along a Morton curve (near trees follow each other on it), so every part of the town keeps its share.
// Pure, and run by site.sh after ground_far.mjs:
//   node farlite.mjs DIR       (DIR: models/main of the site build; writes far_trees.bin and lite/far_trees.bin)
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { farRows, packFar } from '../../viewer/trees-math.js';

/** The middle line of the campus (town.py AXIS, z south), and what stays up to `reach` metres from it: one tree in `keep`, `wider` and `higher` (UNVERIFIED, set by eye: they cover about what all of them cover). */
const AXIS = [[-50, 300], [0, -1000]];
export const SHARES = [{ reach: 520, keep: 2, wider: 1.35, higher: 1.05 }, { reach: Infinity, keep: 5, wider: 1.95, higher: 1.2 }];
const R_OF_H = 0.7; // a crown is at most so wide for its height

/** The bits of a 16-bit number, each followed by a 0. */
const spread = n => { let v = n & 0xffff; v = (v | v << 8) & 0x00ff00ff; v = (v | v << 4) & 0x0f0f0f0f; v = (v | v << 2) & 0x33333333; return (v | v << 1) & 0x55555555; };
/** Metres from (x, z) to the campus's middle line. */
export function offAxis(x, z) {
  const [[ax, az], [bx, bz]] = AXIS, dx = bx - ax, dz = bz - az, t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
  return Math.hypot(x - ax - t * dx, z - az - t * dz);
}

/** Rows of float32 [x, y, z, crown radius, height] in three.js axes, as farRows gives them. `off(x, z)`: metres from where the visitors are. */
export function liteTrees(a, off = offAxis) {
  const n = Math.floor(a.length / 5), out = [], sets = SHARES.map(() => []);
  const code = i => (spread(Math.round(a[i * 5]) + 32768) | spread(Math.round(a[i * 5 + 2]) + 32768) << 1) >>> 0;
  for (let i = 0; i < n; i++) sets[SHARES.findIndex(s => off(a[i * 5], a[i * 5 + 2]) < s.reach)].push([code(i), i]);
  sets.forEach((set, s) => {
    const { keep, wider, higher } = SHARES[s]; set.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    for (let k = 0; k < set.length; k += keep) {
      const [x, y, z, r, h] = a.subarray(set[k][1] * 5, set[k][1] * 5 + 5), high = h * higher;
      out.push(x, y, z, Math.min(r * wider, high * R_OF_H), high);
    }
  });
  return new Float32Array(out);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const dir = process.argv[2]; if (!dir) { console.error('usage: node farlite.mjs DIR'); process.exit(64); }
  const file = `${dir}/far_trees.bin`;
  if (existsSync(file)) {
    const b = readFileSync(file), all = farRows(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), lite = liteTrees(all), full = packFar(all), small = packFar(lite);
    writeFileSync(file, full); writeFileSync(`${dir}/lite/far_trees.bin`, small);
    console.log(`farlite: ${all.length / 5} trees (${Math.round(full.length / 1024)} KB) -> ${lite.length / 5} for the lite profile (${Math.round(small.length / 1024)} KB)`);
  }
}
