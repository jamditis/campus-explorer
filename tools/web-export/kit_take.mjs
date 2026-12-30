// A ready CC0 model (glTF with pictures, far too heavy for the page) as three small bodies with a colour on each point, for the street kit.
//   node tools/web-export/kit_take.mjs MODEL.gltf NAME TRIS0 TRIS1 TRIS2 [--node REGEXP] [--turn DEGREES] [--scale K]      writes tools/kit/assets/NAME.json
// The body stands on the ground with its middle over the origin, z up. The colours are read from the model's own picture, blurred to
// about the size of a triangle. Where a model comes from is recorded in tools/kit/CREDITS.md.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import { writeFileSync } from 'node:fs';

const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(`--${k}`); return i < 0 ? d : args.splice(i, 2)[1]; };
const only = new RegExp(opt('node', '.')), turn = opt('turn', 0) * Math.PI / 180, scale = +opt('scale', 1), [file, name, ...most] = args;
await MeshoptSimplifier.ready;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(file), pos = [], col = [], tri = [];
const pictures = new Map();
async function picture(t) {
  if (!t) return null;
  if (!pictures.has(t)) pictures.set(t, await sharp(t.getImage()).resize(128, 128, { kernel: 'cubic' }).removeAlpha().raw().toBuffer());
  return pictures.get(t);
}
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh(); if (!mesh || !only.test(node.getName())) continue;
  const m = node.getWorldMatrix(), c = Math.cos(turn), s = Math.sin(turn);
  for (const p of mesh.listPrimitives()) {
    const mat = p.getMaterial(), img = await picture(mat?.getBaseColorTexture()), tint = mat?.getBaseColorFactor() ?? [1, 1, 1], P = p.getAttribute('POSITION'), U = p.getAttribute('TEXCOORD_0'), at = pos.length / 3, e = [], u = [];
    for (let i = 0; i < P.getCount(); i++) {
      P.getElement(i, e); const w = [0, 1, 2].map(k => (m[k] * e[0] + m[4 + k] * e[1] + m[8 + k] * e[2] + m[12 + k]) * scale), x = w[0], y = -w[2];
      pos.push(x * c - y * s, x * s + y * c, w[1]);
      if (img && U) { U.getElement(i, u); const q = (((Math.floor(u[1] * 128) % 128) + 128) % 128 * 128 + ((Math.floor(u[0] * 128) % 128) + 128) % 128) * 3; col.push(...[0, 1, 2].map(k => img[q + k] / 255)); } else col.push(...tint.slice(0, 3).map(v => v ** (1 / 2.2)));
    }
    for (const i of p.getIndices().getArray()) tri.push(at + i);
  }
}
const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
for (let i = 0; i < pos.length; i++) { lo[i % 3] = Math.min(lo[i % 3], pos[i]); hi[i % 3] = Math.max(hi[i % 3], pos[i]); }
for (let i = 0; i < pos.length; i += 3) { pos[i] -= (lo[0] + hi[0]) / 2; pos[i + 1] -= (lo[1] + hi[1]) / 2; pos[i + 2] -= lo[2]; }
// points at one place are one point, or the simplifier cannot cross the seams of the picture
const key = new Map(), of = [], P = [], C = [];
for (let i = 0; i < pos.length / 3; i++) {
  const k = [0, 1, 2].map(j => Math.round(pos[3 * i + j] * 5000)).join(); let n = key.get(k);
  if (n === undefined) { n = P.length / 3; key.set(k, n); P.push(...pos.slice(3 * i, 3 * i + 3)); C.push(...col.slice(3 * i, 3 * i + 3)); } of.push(n);
}
const index = new Uint32Array(tri.map(i => of[i])), points = new Float32Array(P), colours = new Float32Array(C), out = [];
for (const n of most.map(Number)) {
  let [t, err] = MeshoptSimplifier.simplifyWithAttributes(index, points, 3, colours, 3, [0.25, 0.25, 0.25], null, n * 3, 1, ['Prune']);
  if (t.length > n * 3) [t, err] = MeshoptSimplifier.simplifySloppy(index, points, 3, null, n * 3, 1);
  const map = new Map(), p = [], c = [], f = []; for (const i of t) { if (!map.has(i)) { map.set(i, map.size); p.push(...[0, 1, 2].map(k => Math.round(P[3 * i + k] * 1000))); c.push(...[0, 1, 2].map(k => Math.round(C[3 * i + k] * 255))); } f.push(map.get(i)); }
  out.push({ p, c, f }); console.log(`${name}: ${index.length / 3} to ${t.length / 3} triangles, error ${(err * 100).toFixed(1)} %`);
}
writeFileSync(new URL(`../kit/assets/${name}.json`, import.meta.url), JSON.stringify(out));
console.log(`${name}: ${hi.map((v, k) => (v - lo[k]).toFixed(2)).join(' x ')} m`);
