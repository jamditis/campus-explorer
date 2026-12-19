// University Hall east gable: remove the two floating roof caps on either side of the gable (n_ tiles).
// sbx-cenorth, Dec. 19, 2026. Run from the repository root, on every tile that carries the node:
//   NM=$PWD/tools/web-export/node_modules node n17_uh_gable_floating_caps.mjs models/main/n_t_-1_1.glb [more .glb]
// "UH L1 courtyard hip band red tile (ortho ring)" holds two short tile caps, 3.0 x 1.9 m, at eave height
// (159.3-160.45) just north and south of the curved gable (x -118.5..-115.5, z -289.7..-287.8 and -278.2..-276.4),
// each with an eave-course box under it. No wall stands under them (the nearest geometry below is the
// L0 roof at 145.85), so from the east lawn they read as red slabs hanging in the air beside the gable.
// This removes those four pieces (tile + eave course, 12 triangles each). It finds them by shape and place,
// welds at 2 cm, and fails if it does not find exactly 4.
// It also clips the ring's south-east corner, where the band runs diagonally into the clock tower: the part in
// front of the tower's east face (x -116.95, z -302..-288.75) stuck out up to 0.84 m as a dark loose flag on
// the white tower. Triangles of the band whose centre lies in front of that face at the corner (z -293..-290.2,
// y 158.5..161.2) go; the rest of the ring runs on inside the tower. No new vertices, materials or draw calls.
import { createRequire } from 'node:module';
const require = createRequire((process.env.NM || process.cwd() + '/tools/web-export/node_modules') + '/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const TAG = 'FNORTH17';
const NODE = 'UH L1 courtyard hip band red tile';
const BOX = { x: [-118.6, -115.4], y: [158.9, 160.6], z: [-289.8, -276.3] };
const TOWER_X = -116.95, CORNER = { y: [158.5, 161.2], z: [-293, -290.2] };
const die = (m) => { console.error(TAG + ' ' + m); process.exit(1); };
const files = process.argv.slice(2);
if (!files.length) die('usage: node n17_uh_gable_floating_caps.mjs <tile.glb> [...]');
const mul = (m, p) => [m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12], m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13], m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]];
let seen = 0;
for (const file of files) {
  const doc = await io.read(file);
  const band = doc.getRoot().listNodes().find((n) => n.getName().startsWith(NODE));
  if (!band) { console.log(TAG, 'no', NODE, 'in', file, '(skipped)'); continue; }
  seen++;
  const mesh = band.getMesh() ?? die('node has no mesh in ' + file);
  if (mesh.listParents().filter((p) => p.propertyType === 'Node').length > 1) die('band mesh is shared in ' + file);
  if (mesh.getExtras()?.fnorth17) die('already applied to ' + file);
  const M = band.getWorldMatrix();
  let pieces = 0, tris = 0, clipped = 0;
  for (const p of mesh.listPrimitives()) {
    const pos = p.getAttribute('POSITION'), idx = p.getIndices();
    if (!idx) continue;
    const V = []; for (let i = 0; i < pos.getCount(); i++) V.push(mul(M, pos.getElement(i, [])));
    const key = (v) => v.map((x) => Math.round(x * 50)).join(',');
    const par = new Map(); const f = (k) => { while (par.get(k) !== k) { par.set(k, par.get(par.get(k))); k = par.get(k); } return k; };
    for (const v of V) { const k = key(v); if (!par.has(k)) par.set(k, k); }
    const n = idx.getCount();
    for (let i = 0; i < n; i += 3) { const a = f(key(V[idx.getScalar(i)])); for (let j = 1; j < 3; j++) { const b = f(key(V[idx.getScalar(i + j)])); if (a !== b) par.set(b, a); } }
    const comps = new Map();
    for (let i = 0; i < n; i += 3) {
      const r = f(key(V[idx.getScalar(i)])); let c = comps.get(r);
      if (!c) comps.set(r, c = { tris: [], lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9] });
      c.tris.push(i);
      for (let j = 0; j < 3; j++) { const v = V[idx.getScalar(i + j)]; for (let k = 0; k < 3; k++) { c.lo[k] = Math.min(c.lo[k], v[k]); c.hi[k] = Math.max(c.hi[k], v[k]); } }
    }
    const drop = new Set();
    for (const c of comps.values()) {
      const inBox = c.lo[0] >= BOX.x[0] && c.hi[0] <= BOX.x[1] && c.lo[1] >= BOX.y[0] && c.hi[1] <= BOX.y[1] && c.lo[2] >= BOX.z[0] && c.hi[2] <= BOX.z[1];
      if (!inBox || c.hi[2] - c.lo[2] > 2.0 || c.tris.length !== 12) continue;
      // the caps sit beside the gable, never across it
      if (c.lo[2] < -279 && c.hi[2] > -287.5) continue;
      c.tris.forEach((i) => drop.add(i)); pieces++;
    }
    for (let i = 0; i < n; i += 3) {
      if (drop.has(i)) continue;
      const c = [0, 1, 2].map((k) => (V[idx.getScalar(i)][k] + V[idx.getScalar(i + 1)][k] + V[idx.getScalar(i + 2)][k]) / 3);
      if (c[0] > TOWER_X && c[1] >= CORNER.y[0] && c[1] <= CORNER.y[1] && c[2] >= CORNER.z[0] && c[2] <= CORNER.z[1]) { drop.add(i); clipped++; }
    }
    if (!drop.size) continue;
    const keep = [];
    for (let i = 0; i < n; i += 3) if (!drop.has(i)) keep.push(idx.getScalar(i), idx.getScalar(i + 1), idx.getScalar(i + 2));
    const Arr = idx.getArray().constructor;
    const old = idx;
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Arr(keep)).setBuffer(old.getBuffer()));
    if (!old.listParents().some((q) => q.propertyType !== 'Root')) old.dispose();
    tris += drop.size;
  }
  if (pieces !== 4) die(`expected 4 floating caps, found ${pieces} in ${file}; nothing written`);
  if (clipped < 2 || clipped > 40) die(`expected 2-40 corner triangles in front of the tower, found ${clipped} in ${file}; nothing written`);
  mesh.setExtras({ ...(mesh.getExtras() ?? {}), fnorth17: true });
  await io.write(file, doc);
  console.log(TAG, `removed ${pieces} floating gable caps and clipped ${clipped} corner triangles at the tower (-${tris} tris) from ${file}`);
}
if (!seen) die('no tile carries ' + NODE);
