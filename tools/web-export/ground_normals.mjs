// Ground normals: in the site build (site.sh), after the ground steps, the lying ground of every campus tile (lawn, beds,
// paving) is lit as lying ground up to its edges (normals.mjs): a corner whose normal leans toward a steep face
// beside it, or that a cut took from such a corner, showed as a dark line along the seams of the scripted areas. A
// standing face is lit from above only where it is ground itself (volume.mjs groundTest): a wall under a coping has
// paving-like ground over both its sides, and lit as ground its brick came out in upright streaks.
// Runs on the committed tiles' copies in _site; no committed tile changes.
//   node ground_normals.mjs MODELS_DIR      (can be shared out, share.mjs)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { kind, upness } from './pave.mjs';
import { toModel } from './glbcut.mjs';
import { Cells, Ground, UP } from './edges.mjs';
import { ASTRAY, inOrder, probes, straighten, underSeam } from './normals.mjs';
import { having } from './outline.mjs';
import { groundTest } from './volume.mjs';
import { mine, out as outOf } from './share.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node ground_normals.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const isGround = groundTest(JSON.parse(readFileSync(new URL('../../blender/scripted/ground_patterns.json', import.meta.url), 'utf8')));
const SCRIPTED = /^SW_ground_/; // the scripted ground by its name: 'tree' of not_ground also matches its street meshes
const PLANT = 0.7; // soft ground whose middle triangle stands steeper than this is a plant (grass blades)
const WIDE = /^(context|skirt)\.glb$/; // the wide LiDAR terrain: rough, mostly under the campus's own ground: no seam is looked for in it, and the skirt is left as it is

/** The ground of a mesh as one surface: points and normals in the model frame, triangles, and each primitive's part. */
function surface(mesh, w) {
  const P = [], N = [], tris = [], parts = [], turn = [w[0], w[1], w[2], 0, w[4], w[5], w[6], 0, w[8], w[9], w[10], 0, 0, 0, 0, 1], e = [0, 0, 0];
  for (const prim of mesh.listPrimitives()) {
    const pos = prim.getAttribute('POSITION'), nor = prim.getAttribute('NORMAL'), mat = prim.getMaterial();
    if (prim.getMode() !== 4 || !prim.getIndices() || !nor) continue;
    const what = kind(mesh.getName(), mat?.getName() ?? '', mat?.getExtras()?.cat ?? '');
    if (what !== 'soft' && what !== 'paving') continue;
    const ix = prim.getIndices().getArray(), Q = Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, e)));
    const ups = [];
    for (let t = 0; t < ix.length; t += 3) ups.push(upness(Q[ix[t]], Q[ix[t + 1]], Q[ix[t + 2]]));
    if (what === 'soft' && ups.sort((a, b) => a - b)[ups.length >> 1] < PLANT) continue;
    parts.push({ prim, off: P.length, n: Q.length, t0: tris.length, t1: tris.length + ix.length, own: SCRIPTED.test(mesh.getName()) || isGround(mesh.getName(), mat?.getName() ?? '') });
    for (const i of ix) tris.push(P.length + i);
    Q.forEach((p, i) => {
      const v = toModel(turn, nor.getElement(i, e)), l = Math.hypot(...v) || 1;
      P.push(p); N.push(v.map(x => x / l));
    });
  }
  return { P, N, tris, parts };
}

/** Each mesh of a tile with ground in it: { w, P, N, tris, parts }. */
function* grounds(doc) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing') || mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) continue;
    const s = surface(mesh, node.getWorldMatrix());
    if (s.parts.length) yield { w: node.getWorldMatrix(), ...s };
  }
}

// the lying ground of every tile beside the standing faces: both sides of a seam may be in different tiles
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), todo = mine(dir, files), beside = new Cells(), lying = new Ground();
const each = (P, tris, fn) => { for (let t = 0; t < tris.length; t += 3) fn(P[tris[t]], P[tris[t + 1]], P[tris[t + 2]]); };
for (const f of todo) if (!WIDE.test(f)) for (const { P, tris } of grounds(await io.read(`${dir}/${f}`))) {
  each(P, tris, (a, b, c) => { if (Math.abs(upness(a, b, c)) < UP) for (const p of probes(a, b, c) ?? []) beside.add(...p); });
}
for (const f of having(dir, files, (_, [x0, y0, x1, y1]) => beside.meets([x0, y0], [x1, y1], [x0, y0]))) for (const { P, tris } of grounds(await io.read(`${dir}/${f}`))) {
  each(P, tris, (a, b, c) => { if (upness(a, b, c) >= UP && beside.meets(a, b, c)) lying.add(a, b, c); });
}
const hidden = (a, b, c) => underSeam(a, b, c, (x, y) => lying.all(x, y));

let corners = 0, tiles = 0;
for (const f of todo.filter(f => f !== 'skirt.glb')) {
  const doc = await io.read(`${dir}/${f}`);
  let here = 0;
  for (const { w, P, N, tris, parts } of grounds(doc)) {
    const own = parts.flatMap(p => Array((p.t1 - p.t0) / 3).fill(p.own));
    const now = WIDE.test(f) ? straighten(P, N, tris, undefined, ASTRAY) : straighten(P, N, tris, (a, b, c, k) => own[k] && hidden(a, b, c));
    if (!now.changed) continue;
    here += now.changed;
    for (const { prim, off, n, t0, t1 } of parts) {
      const more = now.from.flatMap((i, k) => k >= P.length && i >= off && i < off + n ? [[k, i - off]] : []), total = n + more.length;
      if (!more.length && now.N.slice(off, off + n).every((m, i) => m === N[off + i])) continue; // nothing changed: it keeps what it shares
      const local = new Map(more.map(([k], q) => [k, n + q])), idx = prim.getIndices(), to = now.tris.slice(t0, t1).map(i => local.get(i) ?? i - off);
      // with new corners, all are numbered again in the order of their first use: the packing of the triangles counts on it
      const order = more.length ? inOrder(to, total) : null, place = [];
      order?.forEach((v, i) => { place[v] = i; });
      for (const sem of prim.listSemantics()) {
        if (!order && sem !== 'NORMAL') continue;
        const old = prim.getAttribute(sem), size = old.getElementSize(), acc = old.clone(), arr = new (old.getArray().constructor)(total * size);
        for (let v = 0; v < total; v++) { const i = v < n ? v : more[v - n][1]; arr.set(old.getArray().subarray(i * size, (i + 1) * size), (order ? place[v] : v) * size); }
        acc.setArray(arr);
        if (sem === 'NORMAL') {
          // back to the node's space: its turn undone (the tiles' nodes turn and scale all axes alike)
          for (let v = 0; v < total; v++) {
            const k = v < n ? off + v : more[v - n][0], m = now.N[k];
            if (v < n && m === N[k]) continue;
            const g = [m[0], m[2], -m[1]], b = [0, 4, 8].map(c => w[c] * g[0] + w[c + 1] * g[1] + w[c + 2] * g[2]), l = Math.hypot(...b);
            acc.setElement(order ? place[v] : v, b.map(x => x / l));
          }
        }
        prim.setAttribute(sem, acc);
        if (!old.listParents().some(x => x.propertyType !== 'Root')) old.dispose();
      }
      if (!order) continue;
      prim.setIndices(idx.clone().setArray(new (total > 65535 ? Uint32Array : Uint16Array)(to.map(v => place[v]))));
      if (!idx.listParents().some(x => x.propertyType !== 'Root')) idx.dispose();
    }
  }
  if (!here) continue;
  corners += here;
  tiles++;
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(`${outOf(dir)}/${f}`, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
console.log(`ground normals: ${corners} corners lit as the ground they lie in, in ${tiles} tiles`);
