// FNORTH7 University Hall, east entrance (n_t_-1_1): open the arched glass entrance and give the
// gable its quatrefoil, as in Joe's photo 20261201_113303.
//
// The entrance bay is a stucco box (viewer x -116.45..-115.82, z -287.55..-278.75, y 140.15..159.5)
// whose closed front face stood 0.3 m in front of the entrance glass and its maroon frame, so the
// entrance showed only as hairlines. This script:
//   1. takes the box's front face (2 triangles at x -115.82) out of the stucco primitive of node
//      "UH belfry arch sill (UNVERIFIED)";
//   2. puts stucco back round the glass on the same plane (jambs either side, a band over the arch
//      head), so the glass and its frame sit in a 0.3 m reveal;
//   3. adds a dark quatrefoil window (4 lobes, 1.1 m radius) centred in that band, into the
//      primitive of node "UH clock dial dark" (its dark material, North_UH_clock_dial_dark).
// New faces go into existing primitives: no new draw calls, materials or textures.
// Triangles: -2 +6 (stucco) +64 (quatrefoil) = +68 on n_t_-1_1. Quatrefoil size and height UNVERIFIED.
// Size: the tile's quantised storage is kept and the replaced accessors are disposed: 246,568 bytes
// against 243,312 for a plain read and write of the same tile (236,452 published).
// Apply after n3_universityhall_colours.mjs (n3 turns the entrance's maroon frames tile red).
//
// usage: NM=tools/web-export/node_modules node n7_universityhall_east_entrance.mjs models/main/n_t_-1_1.glb
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const require = createRequire(resolve(process.env.NM || 'tools/web-export/node_modules', 'x.js'));
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const file = process.argv[2];
const doc = await io.read(file);
const fail = (m) => { console.error('FNORTH7 FAIL ' + m); process.exit(1); };
const node = (name) => doc.getRoot().listNodes().find((n) => n.getName() === name) || fail('no node ' + name);
const primOf = (n, mat) => n.getMesh()?.listPrimitives().find((p) => p.getMaterial()?.getName() === mat) || fail('no ' + mat + ' in ' + n.getName());

// world <-> local for a node with translation and scale only (the tiles' quantisation transform)
function frame(n) {
  const m = n.getWorldMatrix();
  if ([1, 2, 4, 6, 8, 9].some((i) => Math.abs(m[i]) > 1e-9)) fail('rotated node ' + n.getName());
  return { toW: (p) => [p[0] * m[0] + m[12], p[1] * m[5] + m[13], p[2] * m[10] + m[14]], toL: (p) => [(p[0] - m[12]) / m[0], (p[1] - m[13]) / m[5], (p[2] - m[14]) / m[10]] };
}

// rewrite a primitive with float attributes: keep triangles `keep(worldTri)` says yes to, append `add` (world triangles)
function rewrite(n, prim, keep, add) {
  const f = frame(n);
  const pos = prim.getAttribute('POSITION');
  const count = pos.getCount();
  const buf = pos.getBuffer();
  const idx = prim.getIndices() ? Array.from(prim.getIndices().getArray()) : [...Array(count).keys()];
  const world = (i) => f.toW(pos.getElement(i, []));
  const kept = [];
  let dropped = 0;
  for (let t = 0; t < idx.length; t += 3) {
    const tri = [idx[t], idx[t + 1], idx[t + 2]];
    if (keep(tri.map(world))) kept.push(...tri); else dropped++;
  }
  const newV = add.flat();
  for (const sem of prim.listSemantics()) {
    const a = prim.getAttribute(sem);
    const size = a.getElementSize();
    const out = new Float32Array((count + newV.length) * size);
    for (let i = 0; i < count; i++) out.set(a.getElement(i, []), i * size);
    for (let k = 0; k < newV.length; k++) {
      const tri = add[Math.floor(k / 3)];
      let v;
      if (sem === 'POSITION') v = f.toL(newV[k]);
      else if (sem === 'NORMAL') {
        const [p0, p1, p2] = tri;
        const u = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]], w = [p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]];
        const c = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
        const l = Math.hypot(...c) || 1;
        v = c.map((x) => x / l);
      } else if (sem.startsWith('TEXCOORD')) v = [newV[k][2], newV[k][1]]; // metres on the wall plane
      else v = a.getElement(0, []);
      out.set(v, (count + k) * size);
    }
    // keep the tile's quantised storage where the new values fit it (smaller download), else float
    const Arr = a.getArray().constructor, norm = a.getNormalized();
    const lim = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 }[Arr.name];
    const lo = Arr.name.startsWith('Uint') ? 0 : -lim;
    let arr = out;
    if (lim) {
      const q = out.map((v) => Math.round(norm ? v * lim : v));
      if (q.every((v) => v >= lo && v <= lim) && (norm ? out.every((v) => Math.abs(v) <= 1.0001) : true)) arr = Arr.from(q);
    }
    const acc = doc.createAccessor().setType(a.getType()).setArray(arr).setNormalized(arr !== out && norm).setBuffer(a.getBuffer());
    prim.setAttribute(sem, acc);
    if (a.listParents().every((p) => p === doc.getRoot())) a.dispose(); // no dead copy left in the tile
  }
  const oldIdx = prim.getIndices();
  const all = kept.concat(newV.map((_, k) => count + k));
  const I = count + newV.length < 65536 ? Uint16Array : Uint32Array;
  prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new I(all)).setBuffer(oldIdx?.getBuffer() || buf));
  if (oldIdx && oldIdx.listParents().every((p) => p === doc.getRoot())) oldIdx.dispose();
  return dropped;
}

// a quad on the plane x = X facing +x (toward the courtyard), from (z0, y0) to (z1, y1)
const X = -115.82;
const quad = (x, z0, z1, y0, y1) => [[[x, y0, z0], [x, y1, z0], [x, y1, z1]], [[x, y0, z0], [x, y1, z1], [x, y0, z1]]];
const facing = (tri) => {
  const [p0, p1, p2] = tri;
  const nx = (p1[1] - p0[1]) * (p2[2] - p0[2]) - (p1[2] - p0[2]) * (p2[1] - p0[1]);
  return nx > 0 ? tri : [p0, p2, p1];
};

// 1 + 2: the entrance bay's front face out, stucco back round the glass
const near = (a, b, e = 0.02) => Math.abs(a - b) < e;
const front = (tri) => tri.every((p) => near(p[0], X) && p[2] > -287.57 && p[2] < -278.73 && p[1] > 140.13 && p[1] < 159.52);
const bay = node('UH belfry arch sill (UNVERIFIED)');
const stucco = [
  ...quad(X, -287.55, -286.05, 140.15, 159.5), // south jamb
  ...quad(X, -279.95, -278.75, 140.15, 159.5), // north jamb
  ...quad(X, -286.05, -279.95, 156.05, 159.5), // band over the arch head (the glass rises to 156.0)
].map(facing);
const dropped = rewrite(bay, primOf(bay, 'North_Feliciano_stucco_white'), (tri) => !front(tri), stucco);
if (dropped !== 2) fail('expected the 2 front triangles, found ' + dropped);

// 3: a quatrefoil (four lobes of radius r round the centre) in the band, 2 cm proud of it
const cz = -283.0, cy = 157.8, r = 0.55, N = 64, XQ = X + 0.02;
const lobes = [[r, 0], [-r, 0], [0, r], [0, -r]];
const rim = [];
for (let k = 0; k < N; k++) {
  const a = (2 * Math.PI * k) / N, dz = Math.cos(a), dy = Math.sin(a);
  let best = 0; // the farthest point of the union of the lobes along this ray
  for (const [oz, oy] of lobes) {
    const b = dz * oz + dy * oy, c = oz * oz + oy * oy - r * r;
    const disc = b * b - c;
    if (disc >= 0) best = Math.max(best, b + Math.sqrt(disc));
  }
  rim.push([XQ, cy + dy * best, cz + dz * best]);
}
const foil = rim.map((p, k) => facing([[XQ, cy, cz], p, rim[(k + 1) % N]]));
const dial = node('UH clock dial dark');
rewrite(dial, primOf(dial, 'North_UH_clock_dial_dark'), () => true, foil);

await io.write(file, doc);
console.log(`FNORTH7 opened the east entrance (-${dropped} +${stucco.length} stucco tris) and added a quatrefoil (+${foil.length} tris) in ${file}`);
