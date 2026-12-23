// Very distant buildings (New York, Jersey City, American Dream, 10 to 31 km east of the campus) out of the campus
// export: the city on the horizon has a file of its own, models/main/skyline.glb (tools/skyline/, viewer/skyline.js),
// with the real towers, and both would stand in one place.
//   node farcut.mjs FILE.glb [FILE.glb ...]
// Every mesh whose corners all lie past FAR_M (10 km) from the campus centre goes, and so does the flat stand-in this
// step made of them until December 2026. Ground (terrain, the far-field 3DEP surface) is never cut. Of context.glb go
// also the far-field filler the viewer hides (farcut_rules.mjs isFiller) and what models/main/plain.glb draws better:
// the boxes for houses past the campus square, the radio masts and two apartment towers (replaced, isProxy); the larger of
// those towers goes from far_houses.glb as well (TWICE). Rewrites a file in place only when it holds something to drop; a
// later export brings them back and this step, run again by build_web.sh after the context tile is optimized, drops them
// again. Without skyline.glb (or plain.glb) beside the file what it would draw stays, and this says so.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { compactPrimitive, prune } from '@gltf-transform/functions';
import { existsSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { clearOf, goes, inSquare, isFiller, isProxy, replaced } from './farcut_rules.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const FAR_M = +(process.env.FAR_M || 10000);

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** World-space triangles of a node's mesh in the model frame (viewer y up, z south to z up, y north). */
function triangles(node) {
  const W = node.getWorldMatrix(), out = [];
  const tf = p => [W[0] * p[0] + W[4] * p[1] + W[8] * p[2] + W[12], W[1] * p[0] + W[5] * p[1] + W[9] * p[2] + W[13], W[2] * p[0] + W[6] * p[1] + W[10] * p[2] + W[14]];
  for (const prim of node.getMesh().listPrimitives()) {
    const pos = prim.getAttribute('POSITION'), idx = prim.getIndices(); if (!pos || prim.getMode() !== 4) continue;
    const v = [], el = [];
    for (let i = 0; i < pos.getCount(); i++) { const w = tf(pos.getElement(i, el)); v.push([w[0], -w[2], w[1]]); }
    const n = idx ? idx.getCount() : pos.getCount();
    for (let i = 0; i < n; i++) out.push(...v[idx ? idx.getScalar(i) : i]);
  }
  return out;
}

/** An instanced node keeps the instances numbered in `keep`: every list of its extension, in their order. */
function keepInstances(doc, node, keep) {
  const inst = node.getExtension('EXT_mesh_gpu_instancing');
  for (const name of inst.listSemantics()) {
    const old = inst.getAttribute(name), n = old.getElementSize(), from = old.getArray(), to = new from.constructor(keep.length * n);
    keep.forEach((i, k) => to.set(from.subarray(i * n, (i + 1) * n), k * n));
    inst.setAttribute(name, doc.createAccessor(old.getName()).setType(old.getType()).setNormalized(old.getNormalized()).setBuffer(old.getBuffer()).setArray(to));
    if (old.listParents().every(p => p.propertyType === 'Root')) old.dispose();
  }
}
/** Where each instance of a node stands, model metres [x, y]. */
function places(node) {
  const at = node.getExtension('EXT_mesh_gpu_instancing').getAttribute('TRANSLATION'), W = node.getWorldMatrix(), el = [];
  return Array.from({ length: at.getCount() }, (_, i) => {
    const p = at.getElement(i, el);
    return [W[0] * p[0] + W[4] * p[1] + W[8] * p[2] + W[12], -(W[2] * p[0] + W[6] * p[1] + W[10] * p[2] + W[14])];
  });
}

for (const f of process.argv.slice(2)) {
  const doc = await io.read(f), root = doc.getRoot(), before = statSync(f).size, { json } = await io.readAsJSON(f);
  const uris = root.listTextures().map(t => t.getURI());
  const far = [], filler = [], own = [], boxes = []; let cut = 0, gone = 0;
  const context = f.split('/').pop() === 'context.glb'; // look.js hides the filler of this tile only
  const city = existsSync(join(dirname(f), 'skyline.glb')), beside = existsSync(join(dirname(f), 'plain.glb')), plain = context && beside;
  let twice = 0;
  if (beside && f.split('/').pop() === 'far_houses.glb') for (const node of root.listNodes()) {
    const W = node.getWorldMatrix(), el = [];
    for (const prim of node.getMesh()?.listPrimitives() ?? []) {
      const pos = prim.getAttribute('POSITION'), index = prim.getIndices(), old = index.getArray();
      const at = i => { const p = pos.getElement(i, el); return [W[0] * p[0] + W[4] * p[1] + W[8] * p[2] + W[12], -(W[2] * p[0] + W[6] * p[1] + W[10] * p[2] + W[14])]; };
      const left = clearOf(old, at);
      if (left.length === old.length) continue;
      twice += (old.length - left.length) / 3; index.setArray(new old.constructor(left)); compactPrimitive(prim);
    }
  }
  for (const node of root.listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    if (node.getExtension('EXT_mesh_gpu_instancing')) {
      if (context && isFiller(mesh.getName())) filler.push(node);
      else if (plain && isProxy(mesh.getName())) {
        const at = places(node), keep = inSquare(at);
        if (keep.length < at.length) { boxes.push([node, keep]); gone += at.length - keep.length; }
      }
      continue;
    }
    if (plain && replaced(node.getName())) { own.push(node); continue; }
    const t = triangles(node);
    if (!goes(node.getName(), mesh.getName(), t, FAR_M)) continue;
    far.push(node); cut += t.length / 9;
  }
  if (far.length && !city) { console.log(`farcut ${f.split('/').pop()}: no skyline.glb beside it, so ${far.length} meshes past ${FAR_M} m stay`); far.length = 0; }
  if (!far.length && !filler.length && !own.length && !boxes.length && !twice) { console.log(`farcut ${f.split('/').pop()}: nothing to cut`); continue; }
  let note = far.length ? `${far.length} meshes past ${FAR_M} m (${cut} triangles); ` : '';
  // the filler goes whole: the viewer hides it on load, so it was downloaded and decoded for nothing
  if (filler.length) note += `${filler.length} hidden filler meshes (${filler.map(n => n.getMesh().getName()).join(', ')}); `;
  if (own.length || gone) note += `${own.map(n => n.getName()).join(', ')} and ${gone} pieces of the houses past the campus square, which plain.glb draws; `;
  if (twice) note += `an apartment tower of plain.glb (${twice} triangles); `;
  for (const [node, keep] of boxes) if (keep.length) keepInstances(doc, node, keep); else filler.push(node);
  for (const n of filler) { // the instance lists too: prune keeps what an extension still holds
    const inst = n.getExtension('EXT_mesh_gpu_instancing');
    n.setExtension('EXT_mesh_gpu_instancing', null);
    for (const a of inst.listAttributes()) a.dispose();
    inst.dispose();
  }
  for (const n of [...far, ...filler, ...own]) n.dispose();
  // only what the removed meshes leave unused: nodes the viewer reads by name stay
  await doc.transform(prune({ keepLeaves: true, keepAttributes: true, keepExtras: true, keepSolidTextures: true }));
  // write with the method the file has: filtered (optimize, lod.mjs) or plain quantized (far versions written before
  // lod.mjs used filters), so nothing loses precision
  const filtered = (json.bufferViews ?? []).some(v => (v.extensions?.EXT_meshopt_compression?.filter ?? 'NONE') !== 'NONE');
  const { FILTER, QUANTIZE } = EXTMeshoptCompression.EncoderMethod;
  root.listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: filtered ? FILTER : QUANTIZE });
  writeFileSync(f, keepShared(await io.writeBinary(doc), sharedRefs(uris, f, f)));
  const after = statSync(f).size;
  console.log(`farcut ${f.split('/').pop()}: ${note}${(before / 1e6).toFixed(2)} -> ${(after / 1e6).toFixed(2)} MB`);
}
