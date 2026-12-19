// Lawn in front of Feliciano (hlo-cefel, Dec. 19, 2026). It is ground of the scripted area, so this runs on the
// published tile:
//   NM=$PWD/tools/web-export/node_modules node f_feliciano_lawn.mjs models/main/sw_t_-2_1.glb
// 1. The loose 2 x 2 m slab at the edge of the round path takes the lawn's material.
// 2. The lawn under the steps and the walk south of the east door is cut out: it came up to 45 cm through them.
// Prints FHCEFELS; writes nothing if it does not find what it expects (also on a second run).
import { createRequire } from 'node:module';
const require = createRequire((process.env.NM || process.cwd() + '/tools/web-export/node_modules') + '/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const die = (m) => { console.error('FHCEFELS ' + m + '; nothing written'); process.exit(1); };
const [file] = process.argv.slice(2);
if (!file) die('usage: node f_feliciano_lawn.mjs <sw_t_-2_1.glb>');
// viewer metres
const SLAB = { x: [-166, -160.5], z: [-205.5, -200.5] }, COUNT = 8;
// footprints of WS253 (walk, steps), WS254 (walk) and the plaza corner beside them, 5 cm inside their edges
const UNDER = [{ x: [-194.85, -189.55], z: [-183.5, -163.85] }, { x: [-195.95, -194.85], z: [-169.8, -167.2] },
  { x: [-191.95, -189.55], z: [-190.95, -183.5] }];

const doc = await io.read(file);
const find = (name) => {
  const hits = doc.getRoot().listNodes().flatMap((n) => (n.getMesh()?.listPrimitives() ?? [])
    .filter((p) => p.getMaterial()?.getName() === name).map((p) => ({ n, p })));
  if (hits.length !== 1) die(`expected one ${name} primitive, found ${hits.length}`);
  const { n, p } = hits[0];
  if (n.getWorldMatrix().some((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) > 1e-6)) die(`${name} has a transform`);
  if (p.listSemantics().sort().join() !== 'NORMAL,POSITION') die(`${name} has other attributes: ${p.listSemantics()}`);
  return p;
};
const slab = find('SW_concrete_base'), lawn = find('SW_lawn_base');
const read = (p) => {
  const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL');
  return Array.from({ length: P.getCount() }, (_, i) => [...P.getElement(i, []), ...N.getElement(i, [])]);
};
const triangles = (p) => {
  const ix = p.getIndices().getArray(), out = [];
  for (let t = 0; t < ix.length; t += 3) out.push([ix[t], ix[t + 1], ix[t + 2]]);
  return out;
};

// 1. the slab
const sv = read(slab), lv = read(lawn), keep = [];
const before = triangles(lawn);
let polys = [...before], moved = 0;
for (const tri of triangles(slab)) {
  if (tri.every((i) => sv[i][0] > SLAB.x[0] && sv[i][0] < SLAB.x[1] && sv[i][2] > SLAB.z[0] && sv[i][2] < SLAB.z[1])) {
    polys.push(tri.map((i) => lv.push(sv[i]) - 1));
    moved++;
  } else keep.push(...tri);
}
if (moved !== COUNT) die(`expected ${COUNT} slab triangles, found ${moved}`);

// 2. the lawn: what lies outside a footprint stays, split at its edges
const split = (poly, k, v, sign) => { // [inside, outside] of sign * (p[k] - v) >= 0
  const sides = [[], []];
  poly.forEach((i, n) => {
    const j = poly[(n + 1) % poly.length], a = lv[i], b = lv[j], da = sign * (a[k] - v), db = sign * (b[k] - v);
    sides[da >= 0 ? 0 : 1].push(i);
    if ((da >= 0) !== (db >= 0)) {
      const id = lv.push(a.map((q, m) => q + (b[m] - q) * da / (da - db))) - 1;
      sides.forEach((s) => s.push(id));
    }
  });
  return sides;
};
let cut = 0;
for (const { x, z } of UNDER) {
  const next = [];
  for (const poly of polys) {
    const xs = poly.map((i) => lv[i][0]), zs = poly.map((i) => lv[i][2]);
    if (Math.max(...xs) <= x[0] || Math.min(...xs) >= x[1] || Math.max(...zs) <= z[0] || Math.min(...zs) >= z[1]) {
      next.push(poly);
      continue;
    }
    let inside = poly;
    const outside = [];
    for (const [k, v, sign] of [[0, x[0], 1], [0, x[1], -1], [2, z[0], 1], [2, z[1], -1]]) {
      if (inside.length < 3) break;
      const [i, o] = split(inside, k, v, sign);
      if (o.length > 2) outside.push(o);
      inside = i;
    }
    if (inside.length > 2) { cut++; next.push(...outside); } else next.push(poly);
  }
  polys = next;
}
if (!cut) die('no lawn under the steps');

const index = polys.flatMap((p) => p.slice(1, -1).flatMap((_, i) => [p[0], p[i + 1], p[i + 2]]));
for (const [name, from] of [['POSITION', 0], ['NORMAL', 3]]) {
  const a = lawn.getAttribute(name), arr = new (a.getArray().constructor)(lv.length * a.getElementSize());
  const b = a.clone().setArray(arr);
  lv.forEach((e, i) => b.setElement(i, e.slice(from, from + 3)));
  lawn.setAttribute(name, b);
}
lawn.setIndices(lawn.getIndices().clone().setArray(lv.length > 65535 ? new Uint32Array(index) : new Uint16Array(index)));
slab.setIndices(slab.getIndices().clone().setArray(new (slab.getIndices().getArray().constructor)(keep)));
await io.write(file, doc);
console.log(`FHCEFELS ${file}: ${COUNT} slab triangles now lawn; lawn cut at ${cut} places under the steps, ${before.length} -> ${index.length / 3} triangles`);
