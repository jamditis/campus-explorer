// Every surface of the campus's tiles that a vertical line through each point meets, for build_parking.py: stdin [[x, z], ...] in viewer metres,
// stdout for each point [[height, "object material"], ...]. Needs `npm ci --prefix tools/web-export`.
import { readFileSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../', import.meta.url).pathname, req = createRequire(`${root}tools/web-export/package.json`);
const { NodeIO } = req('@gltf-transform/core'), { ALL_EXTENSIONS } = req('@gltf-transform/extensions'), { MeshoptDecoder } = req('meshoptimizer');
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const CELL = 4, points = JSON.parse(readFileSync(0)), cells = new Map(), hits = points.map(() => []);
points.forEach(([x, z], i) => { const k = `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(i); });

const v = [0, 0, 0];
for (const file of readdirSync(`${root}models/main`).filter(f => f.endsWith('.glb') && f !== 'far_houses.glb').sort()) {
  const doc = await io.read(`${root}models/main/${file}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const m = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      const at = prim.getAttribute('POSITION'), ix = prim.getIndices(); if (!at || prim.getMode() !== 4) continue;
      const n = at.getCount(), P = new Float64Array(n * 3), name = `${node.getName()} ${prim.getMaterial()?.getName()}`;
      for (let i = 0; i < n; i++) { at.getElement(i, v); for (let r = 0; r < 3; r++) P[i * 3 + r] = m[r] * v[0] + m[4 + r] * v[1] + m[8 + r] * v[2] + m[12 + r]; }
      const count = ix ? ix.getCount() : n;
      for (let t = 0; t + 2 < count; t += 3) triangle(P, [0, 1, 2].map(k => 3 * (ix ? ix.getScalar(t + k) : t + k)), name);
    }
  }
}
function triangle(P, [a, b, c], name) {
  const x0 = Math.min(P[a], P[b], P[c]), x1 = Math.max(P[a], P[b], P[c]), z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]), z1 = Math.max(P[a + 2], P[b + 2], P[c + 2]);
  const d = (P[b + 2] - P[c + 2]) * (P[a] - P[c]) + (P[c] - P[b]) * (P[a + 2] - P[c + 2]); if (Math.abs(d) < 1e-9) return; // a wall seen from above is a line
  for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(z0 / CELL); j <= Math.floor(z1 / CELL); j++) {
    for (const q of cells.get(`${i},${j}`) ?? []) {
      const [x, z] = points[q]; if (x < x0 || x > x1 || z < z0 || z > z1) continue;
      const u = ((P[b + 2] - P[c + 2]) * (x - P[c]) + (P[c] - P[b]) * (z - P[c + 2])) / d, w = ((P[c + 2] - P[a + 2]) * (x - P[c]) + (P[a] - P[c]) * (z - P[c + 2])) / d;
      if (u >= -1e-6 && w >= -1e-6 && u + w <= 1 + 1e-6) hits[q].push([Math.round((u * P[a + 1] + w * P[b + 1] + (1 - u - w) * P[c + 1]) * 1000) / 1000, name]);
    }
  }
}
process.stdout.write(JSON.stringify(hits));
