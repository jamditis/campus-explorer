// Ground edges: in the site build (site.sh), every open edge of a soft-ground mesh (lawn, beds, terrain, skirt; an
// edge one triangle uses) that has lower ground beside it, or none, gets a face down from it in the mesh's own
// material, facing away from the mesh (edges.mjs). Such an edge showed as a gap: a dark line where one source's cut
// ground stands over another's (#244, the core area's edge by Sprague Library), or ground that seems to float over
// the far field. The ground beside an edge is read from every tile, so a tile seam or a flush neighbour gets no face.
// Runs on the committed tiles' copies in _site; no committed tile changes.
//   node ground_edges.mjs MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { kind, upness } from './pave.mjs';
import { Cells, Ground, OUT, drop, openEdges, outward } from './edges.mjs';
import { toModel } from './glbcut.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node ground_edges.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort();
// water is ground beside an edge too (a pond's shore meets it), but has no edges of its own to close
const kindOf = (mesh, prim) => {
  const cat = prim.getMaterial()?.getExtras()?.cat ?? '';
  return cat === 'water' ? 'water' : kind(mesh.getName(), prim.getMaterial()?.getName(), cat);
};
const UP = 0.34, FLAT_GROUND = 0.7;
const points = (w, pos) => {
  const p = [0, 0, 0];
  return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p)));
};
function* grounds(doc, kinds) {
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const list = mesh.listPrimitives().filter(p => p.getMode() === 4 && p.getIndices() && kinds.includes(kindOf(mesh, p)));
    if (list.length) yield { node, mesh, list };
  }
}

// each soft mesh's open edges as [owner primitive, end, end, outward normal, midpoint], the mesh's soft primitives
// taken as one surface, so a material seam is not an open edge
function edgesOf(w, list) {
  const P = [], tris = [], owner = [];
  for (const [k, prim] of list.entries()) {
    const pts0 = points(w, prim.getAttribute('POSITION')), ix0 = prim.getIndices().getArray(), ups = [];
    for (let t = 0; t < ix0.length; t += 3) ups.push(upness(pts0[ix0[t]], pts0[ix0[t + 1]], pts0[ix0[t + 2]]));
    ups.sort((a, b) => a - b);
    // a soft primitive whose triangles mostly stand up is a plant (ornamental grass blades), not ground
    if (ups.length && ups[ups.length >> 1] < FLAT_GROUND) continue;
    const off = P.length, pts = pts0;
    pts.forEach((p, i) => { P.push(p); owner.push([k, i]); });
    for (const i of prim.getIndices().getArray()) tris.push(off + i);
  }
  const out = [];
  for (const [i, j, k] of openEdges(P, tris)) {
    // ground, not a plant's leaf or a bank's face: a triangle steeper than about 70 degrees is not an edge of ground
    if (upness(P[i], P[j], P[k]) < UP) continue;
    const n = outward(P, i, j, k);
    if (!n || owner[i][0] !== owner[j][0]) continue;
    out.push([owner[i][0], owner[i][1], owner[j][1], n, [(P[i][0] + P[j][0]) / 2, (P[i][1] + P[j][1]) / 2, (P[i][2] + P[j][2]) / 2]]);
  }
  return out;
}

// 1. where the ground beside an open edge is read (the index below holds only the ground near those points)
const near = new Cells();
let open = 0;
for (const f of files) {
  const doc = await io.read(`${dir}/${f}`);
  for (const { node, list } of grounds(doc, ['soft'])) for (const [, , , n, m] of edgesOf(node.getWorldMatrix(), list)) {
    near.add(m[0] + n[0] * OUT, m[1] + n[1] * OUT);
    open++;
  }
}
// 2. the ground (soft and paving) of every tile near those points
const ground = new Ground();
for (const f of files) {
  const doc = await io.read(`${dir}/${f}`);
  for (const { node, list } of grounds(doc, ['soft', 'paving', 'water'])) for (const prim of list) {
    const P = points(node.getWorldMatrix(), prim.getAttribute('POSITION')), ix = prim.getIndices().getArray();
    for (let t = 0; t < ix.length; t += 3) if (near.meets(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]])) ground.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]);
  }
}
console.log(`ground edges: ${open} open soft-ground edges, ${ground.n} ground triangles near them`);

// 3. faces down from the open edges of soft ground
let total = 0, tilesChanged = 0;
for (const f of files) {
  const doc = await io.read(`${dir}/${f}`);
  const what = new Map();
  for (const { node, mesh, list } of grounds(doc, ['soft'])) {
    const w = node.getWorldMatrix();
    const faces = list.map(() => []);
    for (const [k, a, b, n, m] of edgesOf(w, list)) {
      let beside = ground.top(m[0] + n[0] * OUT, m[1] + n[1] * OUT);
      if (beside !== null && beside > m[2] + 0.3) beside = m[2];  // a slab or bridge over the edge, not ground beside it
      const d = drop(m[2], beside);
      if (d) faces[k].push([a, b, d, n]);
    }
    if (!faces.some(x => x.length)) continue;
    // a model-frame vector (x, y, z) is (x, z, -y) in the viewer frame; in the node's space, through the inverse 3x3
    const m = [w[0], w[1], w[2], w[4], w[5], w[6], w[8], w[9], w[10]];
    const det = m[0] * (m[4] * m[8] - m[5] * m[7]) - m[3] * (m[1] * m[8] - m[2] * m[7]) + m[6] * (m[1] * m[5] - m[2] * m[4]);
    const inv = [
      (m[4] * m[8] - m[5] * m[7]) / det, (m[2] * m[7] - m[1] * m[8]) / det, (m[1] * m[5] - m[2] * m[4]) / det,
      (m[5] * m[6] - m[3] * m[8]) / det, (m[0] * m[8] - m[2] * m[6]) / det, (m[2] * m[3] - m[0] * m[5]) / det,
      (m[3] * m[7] - m[4] * m[6]) / det, (m[1] * m[6] - m[0] * m[7]) / det, (m[0] * m[4] - m[1] * m[3]) / det,
    ]; // column-major like m: local = inv * viewer
    const local = ([x, y, z]) => [inv[0] * x + inv[3] * y + inv[6] * z, inv[1] * x + inv[4] * y + inv[7] * z, inv[2] * x + inv[5] * y + inv[8] * z];
    const down = local([0, 1, 0]);
    // a mesh that two nodes share gets a copy of its own first
    let own = list;
    if (mesh.listParents().filter(x => x.propertyType === 'Node').length > 1) {
      const copy = doc.createMesh(mesh.getName());
      own = [];
      for (const p of mesh.listPrimitives()) { const c = p.clone(); copy.addPrimitive(c); if (list.includes(p)) own.push(c); }
      node.setMesh(copy);
    }
    own.forEach((prim, k) => {
      const add = faces[k];
      if (!add.length) return;
      const n0 = prim.getAttribute('POSITION').getCount(), extra = add.length * 4;
      // every attribute grows by four corners per face, copied from the edge's ends (positions lowered, normals
      // outward); an accessor keeps its quantised type unless a lowered point falls outside its range
      for (const sem of prim.listSemantics()) {
        const old = prim.getAttribute(sem), size = old.getElementSize(), e = [], vals = [];
        add.forEach(([a, b, d, n]) => {
          for (const [src, low] of [[a, 0], [b, 0], [b, d], [a, d]]) {
            old.getElement(src, e);
            if (sem === 'POSITION') e.splice(0, 3, e[0] - down[0] * low, e[1] - down[1] * low, e[2] - down[2] * low);
            if (sem === 'NORMAL') { const l = local([n[0], 0, -n[1]]), s = Math.hypot(...l) || 1; e.splice(0, 3, l[0] / s, l[1] / s, l[2] / s); }
            vals.push(e.slice());
          }
        });
        const T = old.getArray().constructor, isInt = !(T === Float32Array || T === Float64Array);
        const lim = isInt ? (old.getNormalized() ? [T === Int8Array || T === Int16Array ? -1 : 0, 1] : [-(2 ** (8 * T.BYTES_PER_ELEMENT - 1)), 2 ** (8 * T.BYTES_PER_ELEMENT - 1) - 1]) : null;
        const fits = !lim || vals.every(v => v.every(c => c >= lim[0] && c <= lim[1]));
        const acc = old.clone(), arr = fits ? new T((n0 + extra) * size) : new Float32Array((n0 + extra) * size);
        for (let v = 0; v < n0; v++) { old.getElement(v, e); if (fits && !isInt) arr.set(e, v * size); else if (!fits) arr.set(e, v * size); }
        if (fits && isInt) arr.set(old.getArray().subarray(0, n0 * size));
        acc.setArray(arr);
        if (!fits) acc.setNormalized(false);
        vals.forEach((v, q) => acc.setElement(n0 + q, v));
        prim.setAttribute(sem, acc);
        if (!old.listParents().some(x => x.propertyType !== 'Root')) old.dispose();
      }
      // two triangles per face, wound to face outward (a, b run along the edge in its triangle's winding)
      const idx = prim.getIndices(), oldIx = Array.from(idx.getArray()), tot = n0 + extra;
      add.forEach((_, q) => { const o = n0 + q * 4; oldIx.push(o + 1, o, o + 3, o + 1, o + 3, o + 2); });
      prim.setIndices(idx.clone().setArray(tot > 65535 ? new Uint32Array(oldIx) : new Uint16Array(oldIx)));
      what.set(mesh.getName(), (what.get(mesh.getName()) ?? 0) + add.length);
    });
  }
  if (!what.size) continue;
  for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose();
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const path = `${dir}/${f}`;
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
  tilesChanged++;
  for (const [k, n] of what) { console.log(`ground edges ${f} ${k}: ${n} faces`); total += n; }
}
console.log(`ground edges: ${total} faces down from open soft-ground edges, in ${tilesChanged} tiles`);
