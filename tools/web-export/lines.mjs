// The long thin parts of a file (wires, cables, rails, railings) against the grid that its points are stored on. gltf-transform
// gives a mesh 2^14 steps over its whole length: over 1.3 km of railway that is 82 mm, and a wire of 14 mm becomes a blade in
// some places and nothing in others.
//   node lines.mjs check FILE.glb [FILE.glb ...]   exit 1 and a line for each mesh of such parts whose step is over half their thickness
//   node lines.mjs put SOURCE.glb FILE.glb         takes those meshes of FILE from SOURCE (the same parts before they were compressed:
//                                                  a raw export, or line_source.py), by the name of their material, on a grid of 2^-11 m
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { pathToFileURL } from 'node:url';
import { gridExp } from './pack.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const NAMES = /wire|cable|catenary|messenger|overhead|rail_steel|railing/i, LONG = 3, THICK = 0.15, SHARE = 0.5, BITS = 11, INSTANCES = 'EXT_mesh_gpu_instancing';

/** The smallest step between two stored numbers of `values`, in the numbers' own unit: 14 bits kept in 16 make steps of 4. */
export function smallestStep(values) {
  const sorted = Float64Array.from(new Set(values)).sort(); let step = Infinity;
  for (let i = 1; i < sorted.length; i++) step = Math.min(step, sorted[i] - sorted[i - 1]);
  return step === Infinity ? 0 : step;
}

/** The thickness in metres of each part (triangles that share a place) of LONG or more: its surface, rolled up over its length.
 *  `points`: xyz in metres; `index`: triangles. Parts over THICK are no lines. */
export function thicknesses(points, index) {
  const places = new Map(), of = [], up = [];
  for (let i = 0; i < points.length; i += 3) {
    const key = `${points[i]},${points[i + 1]},${points[i + 2]}`; let at = places.get(key);
    if (at === undefined) { places.set(key, at = up.length); up.push(at); }
    of.push(at);
  }
  const root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let t = 0; t < index.length; t += 3) for (const k of [1, 2]) up[root(of[index[t + k]])] = root(of[index[t]]);
  const parts = new Map();
  for (let t = 0; t < index.length; t += 3) {
    const at = root(of[index[t]]), [a, b, c] = [0, 1, 2].map(k => points.slice(index[t + k] * 3, index[t + k] * 3 + 3));
    if (!parts.has(at)) parts.set(at, { lo: [Infinity, Infinity, Infinity], hi: [-Infinity, -Infinity, -Infinity], area: 0 });
    const part = parts.get(at), u = [0, 1, 2].map(k => b[k] - a[k]), v = [0, 1, 2].map(k => c[k] - a[k]);
    part.area += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2;
    for (const p of [a, b, c]) for (let k = 0; k < 3; k++) { part.lo[k] = Math.min(part.lo[k], p[k]); part.hi[k] = Math.max(part.hi[k], p[k]); }
  }
  return [...parts.values()].map(p => [p.area, Math.hypot(...p.hi.map((v, k) => v - p.lo[k]))])
    .filter(([, long]) => long >= LONG).map(([area, long]) => area / long / Math.PI).filter(thick => thick <= THICK);
}

/** The points of a primitive in metres, as the scene draws them. */
function world(node, prim) {
  const pos = prim.getAttribute('POSITION'), m = node.getWorldMatrix(), out = new Array(pos.getCount() * 3), p = [];
  for (let i = 0; i < pos.getCount(); i++) { pos.getElement(i, p); for (let k = 0; k < 3; k++) out[i * 3 + k] = m[k] * p[0] + m[4 + k] * p[1] + m[8 + k] * p[2] + m[12 + k]; }
  return out;
}
const triangles = prim => prim.getIndices()?.getArray() ?? Uint32Array.from({ length: prim.getAttribute('POSITION').getCount() }, (_, i) => i);

/** The largest step in metres of the grid that a primitive's points lie on; 0 for floats, which are far finer. */
function gridStep(node, prim) {
  const pos = prim.getAttribute('POSITION'), values = pos.getArray(); if (values instanceof Float32Array) return 0;
  const m = node.getWorldMatrix(), scale = Math.max(...[0, 4, 8].map(k => Math.hypot(m[k], m[k + 1], m[k + 2])));
  return smallestStep(values) * scale * (pos.getNormalized() ? 1 / (2 ** (8 * values.BYTES_PER_ELEMENT - 1) - 1) : 1);
}

/** The meshes of thin long parts in a document whose step is over SHARE of the thickness: [{ node, prim, material, step, thick }].
 *  Instanced meshes are small and have a fine grid of their own. */
export function coarse(doc) {
  const out = [];
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getMesh() || node.getExtension(INSTANCES)) continue;
    for (const prim of node.getMesh().listPrimitives()) {
      const material = prim.getMaterial()?.getName() ?? '';
      if (prim.getMode() !== 4 || !NAMES.test(`${node.getName()} ${material}`)) continue;
      const step = gridStep(node, prim); if (!step) continue;
      const thick = Math.min(...thicknesses(world(node, prim), triangles(prim)));
      if (thick < Infinity && step > SHARE * thick) out.push({ node, prim, material, step, thick });
    }
  }
  return out;
}

const box = lists => [0, 1, 2].map(k => lists.reduce(([lo, hi], l) => { for (let i = k; i < l.length; i += 3) { lo = Math.min(lo, l[i]); hi = Math.max(hi, l[i]); } return [lo, hi]; }, [Infinity, -Infinity]));
const prims = (doc, material) => doc.getRoot().listNodes().filter(n => n.getMesh() && !n.getExtension(INSTANCES))
  .flatMap(node => node.getMesh().listPrimitives().filter(p => p.getMaterial()?.getName() === material).map(prim => ({ node, prim })));

/** The same triangles with each vertex (a place with its normal) once, in the order that compresses well; those without surface go. */
function shared(points, normals, index) {
  const ids = new Map(), from = [], of = [];
  for (let i = 0; i < points.length / 3; i++) {
    const key = `${points.subarray(i * 3, i * 3 + 3)}/${normals.subarray(i * 3, i * 3 + 3)}`;
    if (!ids.has(key)) { ids.set(key, from.length); from.push(i); }
    of.push(ids.get(key));
  }
  const place = i => `${points.subarray(from[i] * 3, from[i] * 3 + 3)}`, list = [];
  for (let t = 0; t < index.length; t += 3) { const three = [0, 1, 2].map(k => of[index[t + k]]); if (new Set(three.map(place)).size === 3) list.push(...three); }
  const sorted = Uint32Array.from(list), [moved, count] = MeshoptEncoder.reorderMesh(sorted, true, true), out = { points: new Float32Array(count * 3), normals: new normals.constructor(count * 3), index: sorted };
  from.forEach((i, k) => { if (moved[k] < count) { out.points.set(points.subarray(i * 3, i * 3 + 3), moved[k] * 3); out.normals.set(normals.subarray(i * 3, i * 3 + 3), moved[k] * 3); } });
  return out;
}

/** Puts the exact parts of `source` in place of the coarse ones of `doc`. Returns the materials it did. */
export function put(source, doc) {
  const materials = [...new Set(coarse(doc).map(c => c.material))];
  for (const material of materials) {
    const old = prims(doc, material), from = prims(source, material), points = from.map(f => world(f.node, f.prim));
    const was = box(old.map(o => world(o.node, o.prim))), now = box(points), slack = 3 * Math.max(...old.map(o => gridStep(o.node, o.prim))) + 0.05;
    if (!from.length || was.some((w, k) => w.some((v, e) => Math.abs(v - now[k][e]) > slack))) throw new Error(`${material}: the source does not have the same parts (${JSON.stringify(now)}, in the file ${JSON.stringify(was)})`);
    const normals = [], index = []; let first = 0;
    for (const { node, prim } of from) {
      const m = node.getWorldMatrix(), flip = m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]) < 0;
      const normal = prim.getAttribute('NORMAL'), n = [], list = triangles(prim), count = prim.getAttribute('POSITION').getCount();
      for (let i = 0; i < count; i++) { normal.getElement(i, n); const w = [0, 1, 2].map(k => m[k] * n[0] + m[4 + k] * n[1] + m[8 + k] * n[2]), l = Math.hypot(...w) || 1; normals.push(...w.map(v => v / l)); }
      for (let t = 0; t < list.length; t += 3) index.push(...(flip ? [0, 2, 1] : [0, 1, 2]).map(k => list[t + k] + first));
      first += count;
    }
    const [{ node, prim }, ...rest] = old, kind = prim.getAttribute('NORMAL').getArray(), make = (type, array, unit) => doc.createAccessor().setType(type).setArray(array).setNormalized(unit).setBuffer(doc.getRoot().listBuffers()[0]);
    if (node.getMesh().listPrimitives().length > 1 || node.getMesh().listParents().filter(p => p.propertyType === 'Node').length > 1 || prim.listSemantics().some(s => s !== 'POSITION' && s !== 'NORMAL')) throw new Error(`${node.getName()}: its mesh holds more than these parts`);
    const on = gridExp(points.flat(), BITS).floats, lit = kind instanceof Float32Array ? Float32Array.from(normals) : kind.constructor.from(normals, v => Math.round(v * (2 ** (8 * kind.BYTES_PER_ELEMENT - 1) - 1)));
    const mesh = shared(on, lit, index);
    prim.setAttribute('POSITION', make('VEC3', mesh.points, false));
    prim.setAttribute('NORMAL', make('VEC3', mesh.normals, prim.getAttribute('NORMAL').getNormalized()));
    prim.setIndices(make('SCALAR', mesh.points.length > 3 * 65535 ? mesh.index : Uint16Array.from(mesh.index), false));
    node.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); // the points are where the scene has them
    if (node.getParentNode()) throw new Error(`${node.getName()}: it stands under another node`);
    for (const o of rest) o.prim.dispose();
  }
  return materials;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [what, ...files] = process.argv.slice(2);
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), mm = v => `${(v * 1000).toFixed(1)} mm`;
  if (what === 'check' && files.length) {
    let bad = 0;
    for (const f of files) for (const c of coarse(await io.read(f))) { bad++; console.log(`${basename(f)}: ${c.node.getName()} (${c.material}), points on steps of ${mm(c.step)}, parts of ${mm(c.thick)}`); }
    console.log(`lines: ${files.length} files, ${bad} meshes of thin parts on a grid too coarse for them`);
    process.exitCode = bad ? 1 : 0;
  } else if (what === 'put' && files.length === 2) {
    const [from, f] = files, doc = await io.read(f), uris = doc.getRoot().listTextures().map(t => t.getURI()), { json } = await io.readAsJSON(f), done = put(await io.read(from), doc);
    if (done.length) {
      await doc.transform(prune({ propertyTypes: ['Accessor', 'Mesh'], keepAttributes: true }));
      const filtered = (json.bufferViews ?? []).some(v => (v.extensions?.EXT_meshopt_compression?.filter ?? 'NONE') !== 'NONE'), { FILTER, QUANTIZE } = EXTMeshoptCompression.EncoderMethod; // the method the file has
      doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: filtered ? FILTER : QUANTIZE });
      const before = readFileSync(f).length; writeFileSync(f, keepShared(await io.writeBinary(doc), sharedRefs(uris, f, f)));
      console.log(`lines ${basename(f)}: ${done.join(', ')} from ${basename(from)}, ${before} -> ${readFileSync(f).length} bytes`);
    } else console.log(`lines ${basename(f)}: no mesh of thin parts on too coarse a grid`);
  } else { console.error('usage: node lines.mjs check FILE.glb ... | put SOURCE.glb FILE.glb'); process.exitCode = 64; }
}
