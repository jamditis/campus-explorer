// The stone band on the plaza at Cole Hall's north door, as the photos show it: a square with crisp corners and a round
// lobe on each side. Its source is blender/alumni_green_fixes.py (band_uv); this puts the same band in the published
// scripted tile, so the other areas in that tile need no new export:
//   node blender/montclair-state/scripts/ws445/t445_cole_plaza_band.mjs models/main/sw_t_-1_-1.glb
// tile_scripts.json lists it, so build_web.sh runs it on every fresh export; a tile that has this band is left alone.
// The pavers and the band are drawn again at the heights of the old ones; the brick edge course stays.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { ShapeUtils, Vector2 } from '../../../../vendor/three.module.js';
const require = createRequire((process.env.NM || process.cwd() + '/tools/web-export/node_modules') + '/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const die = m => { console.error(`FTBAND ${m}; nothing written`); process.exit(1); };

const [file] = process.argv.slice(2);
const py = `import sys, json; sys.path.insert(0, sys.argv[1]); import alumni_green_fixes as g
print(json.dumps([[g.L(*p) for p in r] for r in (g.outline_uv(g.RING), *g.band_uv())]))`;
const [field, outer, inner] = JSON.parse(execFileSync('python3', ['-c', py, fileURLToPath(new URL('../../../', import.meta.url))]));

const doc = await io.read(file);
const node = doc.getRoot().listNodes().find(n => n.getName().startsWith('SW_adopt_WS5_Cole_plaza_circle'));
if (!node) die('no plaza in this tile');
const prim = name => node.getMesh().listPrimitives().find(p => p.getMaterial()?.getName().startsWith(name)) ?? die(`no ${name}`);
const pavers = prim('GRN_Plaza_pavers'), band = prim('WS5_Quatrefoil');
{
  const P = band.getAttribute('POSITION'), near = ([x, y]) => Array.from({ length: P.getCount() }, (_, i) => P.getElement(i, []))
    .some(v => Math.hypot(v[0] - x, v[2] + y) < 0.02);
  if (outer.every(near) && inner.every(near)) { console.log('FTBAND the tile has this band already'); process.exit(0); }
}

// heights: the old triangles; a point on their outer edge takes the nearest corner
const tris = [pavers, band].flatMap(p => {
  const P = p.getAttribute('POSITION'), ix = p.getIndices().getArray();
  return Array.from({ length: ix.length / 3 }, (_, t) => [0, 1, 2].map(k => P.getElement(ix[3 * t + k], [])));
});
function height(x, z) {
  let near = [Infinity, 0];
  for (const [a, b, c] of tris) {
    const det = (b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0]);
    if (Math.abs(det) > 1e-9) {
      const r = ((x - a[0]) * (c[2] - a[2]) - (z - a[2]) * (c[0] - a[0])) / det, q = ((b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0])) / det;
      if (r >= -1e-4 && q >= -1e-4 && r + q <= 1 + 1e-4) return a[1] + r * (b[1] - a[1]) + q * (c[1] - a[1]);
    }
    for (const v of [a, b, c]) { const d = Math.hypot(v[0] - x, v[2] - z); if (d < near[0]) near = [d, v[1]]; }
  }
  if (near[0] > 0.1) die(`no old paving at ${x.toFixed(2)}, ${z.toFixed(2)}`);
  return near[1];
}

/** Writes the area between `ring` and `hole` (or all of `ring`) for every pair of `parts` into primitive p. */
function draw(p, parts) {
  const pos = [], index = [];
  for (const [ring, hole] of parts) {
    const rings = [ring, hole ?? []].map(r => r.map(([x, y]) => new Vector2(x, y))), base = pos.length / 3;
    for (const { x, y } of rings.flat()) pos.push(x, height(x, -y), -y);
    for (const [a, b, c] of ShapeUtils.triangulateShape(rings[0], hole ? [rings[1]] : [])) {
      const at = i => [pos[3 * (base + i)], -pos[3 * (base + i) + 2]], [A, B, C] = [at(a), at(b), at(c)];
      const up = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) > 0; // anticlockwise from above
      index.push(...(up ? [a, b, c] : [a, c, b]).map(i => base + i));
    }
  }
  const was = p.getIndices().getCount() / 3, P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL');
  p.setAttribute('POSITION', P.clone().setArray(new Float32Array(pos)));
  p.setAttribute('NORMAL', N.clone().setNormalized(false).setArray(new Float32Array(pos.map((_, i) => i % 3 === 1 ? 1 : 0))));
  p.setIndices(p.getIndices().clone().setArray(new Uint16Array(index)));
  return `${was} -> ${index.length / 3}`;
}
const a = draw(pavers, [[field, outer], [inner]]), b = draw(band, [[outer, inner]]);
await io.write(file, doc);
console.log(`FTBAND pavers ${a} triangles, band ${b}`);
