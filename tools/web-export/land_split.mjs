// The land round the campus in pieces, so that what lies behind the visitor is not drawn. A few meshes reach over the
// whole land (the 4 km skirt, the campus terrain, the houses), so they were in view whichever way one looked: 0.66
// million triangles a frame on a phone and 1.84 million on a laptop, the mean of 60 views. Each one is halved until no
// piece holds more than the numbers below: then 0.27 and 0.87 million, for 24 and 61 more draws.
//   node land_split.mjs DIR   (DIR: models/main of the site build, after the last step that reads these files whole)
// The picture stays the same: every triangle is there once, with the stored bytes of its corners, under the same matrix
// and material. The work is done on the stored bytes (landsplit.mjs); what is not cut is copied, never decoded.
// Whole on purpose: a mesh that is not wide (the viewer hides it by its size on the screen) and an instanced one; and
// skyline.glb and plain.glb. Those two are drawn without depth, far to near, in the order of their triangles, and lie
// all round the campus: cut by place that order is lost, and cut by order no piece ever leaves the view.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { splitLand } from './landsplit.mjs';
import { buildGlb, parseGlb } from './tex.mjs';

const LAND = ['context', 'n_context', 'sw_context', 'far_houses', 'skirt'];
// Triangles in a piece at most: in a file that phones load, and in one that has a light version for them. Counted (60
// views): on a phone 6,000 in place of 8,000 saves 7,400 triangles for each further draw, 5,000 only 3,200; on a laptop
// 12,000 in place of 16,000 saves 3,100, 8,000 only 2,100. What a draw costs against that is not measured on a device.
const PHONE = 6000, LAPTOP = 12000;

const dir = process.argv[2];
if (!dir) { console.error('usage: node land_split.mjs DIR'); process.exit(64); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const codec = {
  decode(m, bytes, filter) {
    const out = new Uint8Array(m.count * m.byteStride);
    MeshoptDecoder.decodeGltfBuffer(out, m.count, m.byteStride, bytes, m.mode, filter);
    return out;
  },
  encode: (bytes, count, stride, mode) => MeshoptEncoder.encodeGltfBuffer(bytes, count, stride, mode),
};
for (const name of LAND) for (const file of [`${name}.glb`, `lite/${name}.glb`]) {
  const path = join(dir, file); if (!existsSync(path)) continue;
  const glb = readFileSync(path), { json, bin } = parseGlb(glb), light = file !== `${name}.glb` || !existsSync(join(dir, `lite/${name}.glb`));
  const cut = splitLand(json, bin, light ? PHONE : LAPTOP, codec); if (!cut) continue;
  const out = buildGlb(cut.json, cut.bin); writeFileSync(path, out);
  console.log(`land split ${file}: ${cut.meshes} meshes in ${cut.pieces} pieces, ${(glb.length / 1e6).toFixed(2)} -> ${(out.length / 1e6).toFixed(2)} MB`);
}
