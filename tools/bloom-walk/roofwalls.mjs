// Upright area (|normal y| < 0.2) of faces whose material is named as a roof, over a folder of packed squares.
import { readdirSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const dir = process.argv[2], by = {};
for (const f of readdirSync(dir).filter(f => /^bloomfield_-?\d+_-?\d+\.glb$/.test(f))) {
  const doc = await io.read(`${dir}/${f}`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh) continue; const m = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      const name = prim.getMaterial()?.getName() ?? ''; if (!/roof/i.test(name)) continue;
      const P = prim.getAttribute('POSITION'), I = prim.getIndices(), n = I ? I.getCount() : P.getCount(), v = [];
      const at = (i, o) => { P.getElement(I ? I.getScalar(i) : i, o); const [x, y, z] = o; return [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]]; };
      for (let i = 0; i + 2 < n; i += 3) {
        const a = at(i, []), b = at(i + 1, []), c = at(i + 2, []), u = b.map((x, k) => x - a[k]), w = c.map((x, k) => x - a[k]);
        const N = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], L = Math.hypot(...N);
        if (L > 0 && Math.abs(N[1] / L) < 0.2) by[name] = (by[name] ?? 0) + L / 2;
      }
    }
  }
}
console.log(Math.round(Object.values(by).reduce((a, b) => a + b, 0)), Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([k, v]) => `${k} ${Math.round(v)}`).join(', '));
