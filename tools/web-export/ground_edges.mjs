// Ground edges: in the site build (site.sh), every open edge of a soft-ground mesh (lawn, beds, terrain, skirt; an
// edge one triangle uses) that has lower ground beside it, or none, gets a face down from it in the mesh's own
// material, facing away from the mesh (edges.mjs). Such an edge showed as a gap: a dark line where one source's cut
// ground stands over another's (#244, the core area's edge by Sprague Library), or ground that seems to float over
// the far field. The ground beside an edge is read from every tile, so a tile seam or a flush neighbour gets no face.
// Runs on the committed tiles' copies in _site; no committed tile changes.
//   node ground_edges.mjs MODELS_DIR      (can be shared out, share.mjs)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { kind, upness } from './pave.mjs';
import { Cells, Ground, OUT, RUN, UP, corners, drop, fan, flat, foot, openEdges, outward } from './edges.mjs';
import { toModel } from './glbcut.mjs';
import { having } from './outline.mjs';
import { mine, out as outOf } from './share.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

const dir = process.argv[2];
if (!dir) { console.error('usage: node ground_edges.mjs MODELS_DIR'); process.exit(2); }
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const files = readdirSync(dir).filter(f => f.endsWith('.glb')).sort(), todo = mine(dir, files);
// water is ground beside an edge too (a pond's shore meets it), but has no edges of its own to close. So is terrain that
// the exporter called asphalt for its aerial photo: its rim lies on other lawn, and faces there stood out as dark teeth
const kindOf = (mesh, prim) => {
  const cat = prim.getMaterial()?.getExtras()?.cat ?? '', mat = prim.getMaterial()?.getName() ?? '';
  if (cat === 'water') return 'water';
  const what = kind(mesh.getName(), mat, cat);
  return what === 'soft' && cat === 'asphalt' ? 'aerial' : what;
};
const FLAT_GROUND = 0.7;
const SKIRTED = /^SW_ground_/;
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

// each soft mesh's open edges as [owner primitive, end, end, outward normal, midpoint, both ends' points, hung], the mesh's soft primitives
// taken as one surface, so a material seam is not an open edge
// The scripted ground hangs a skirt of its own from its edges (`skirted`): there an edge is `hung`, open but for that
function edgesOf(w, list, skirted) {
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
  const id = (i, j) => [i, j].map(q => P[q].map(v => Math.round(v * 1000)).join()).sort().join('|');
  const full = openEdges(P, tris), open = skirted && new Set(full.map(([i, j]) => id(i, j)));
  for (const [i, j, k] of skirted ? openEdges(P, flat(P, tris)) : full) {
    // ground, not a plant's leaf or a bank's face: a triangle steeper than about 70 degrees is not an edge of ground
    if (upness(P[i], P[j], P[k]) < UP) continue;
    const n = outward(P, i, j, k);
    if (!n || owner[i][0] !== owner[j][0]) continue;
    out.push([owner[i][0], owner[i][1], owner[j][1], n, [(P[i][0] + P[j][0]) / 2, (P[i][1] + P[j][1]) / 2, (P[i][2] + P[j][2]) / 2], P[i], P[j], skirted && !open.has(id(i, j))]);
  }
  return out;
}

// 1. where the ground beside an open edge is read (the index below holds only the ground near those points)
const near = new Cells(), kept = new Map(); // each mesh's edges, by its file and place in it, for part 3
let open = 0;
for (const f of todo) {
  const doc = await io.read(`${dir}/${f}`);
  kept.set(f, Array.from(grounds(doc, ['soft']), ({ node, mesh, list }) => edgesOf(node.getWorldMatrix(), list, SKIRTED.test(mesh.getName()))));
  for (const edges of kept.get(f)) for (const [, , , n, m, p, q] of edges) {
    near.add(m[0] + n[0] * OUT, m[1] + n[1] * OUT);
    for (const e of [m, p, q]) near.around(e[0], e[1], RUN); // a slope runs any way out of a corner, and round an end
    open++;
  }
}
// 2. the ground (soft and paving) of every tile near those points
const lawn = new Ground(), hard = new Ground();
const top = (x, y) => { const a = lawn.top(x, y), b = hard.top(x, y); return a === null ? b : b === null ? a : Math.max(a, b); };
for (const f of having(dir, files, (_, [x0, y0, x1, y1]) => near.meets([x0, y0], [x1, y1], [x0, y0]))) {
  const doc = await io.read(`${dir}/${f}`);
  for (const { node, mesh, list } of grounds(doc, ['soft', 'aerial', 'paving', 'water'])) for (const prim of list) {
    const P = points(node.getWorldMatrix(), prim.getAttribute('POSITION')), ix = prim.getIndices().getArray(), into = ['soft', 'aerial'].includes(kindOf(mesh, prim)) ? lawn : hard;
    for (let t = 0; t < ix.length; t += 3) if (near.meets(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]])) into.add(P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]);
  }
}
console.log(`ground edges: ${open} open soft-ground edges, ${lawn.n + hard.n} ground triangles near them`);

// 3. faces down from the open edges of soft ground
let total = 0, slopes = 0, tilesChanged = 0;
for (const f of todo) {
  const doc = await io.read(`${dir}/${f}`);
  const what = new Map(), all = kept.get(f); let turn = 0; kept.delete(f);
  for (const { node, mesh, list } of grounds(doc, ['soft'])) {
    const w = node.getWorldMatrix();
    const faces = list.map(() => []), edges = all[turn++], way = corners(edges.map(([, , , n, , p, q]) => [p, q, n]));
    // a face's four corners: the edge's end each comes from, its move from there and its normal (none: the end's own)
    const behind = [], ends = new Map(), stands = new Set(), upright = (a, b, d, n) => [[a, [0, 0, 0], n], [b, [0, 0, 0], n], [b, [0, 0, -d], n], [a, [0, 0, -d], n]];
    for (const [k, a, b, n, m, p, q, hung] of edges) {
      let beside = top(m[0] + n[0] * OUT, m[1] + n[1] * OUT);
      if (beside !== null && beside > m[2] + 0.3) beside = m[2];  // a slab or bridge over the edge, not ground beside it
      const d = drop(m[2], beside);
      if (!d) continue;
      // a small step to lower lawn: a slope out from the edge, with the lawn's own normals, so no dark line shows
      const [np, nq] = [way(p), way(q)], fp = np && foot(p, np, lawn, hard), fq = nq && foot(q, nq, lawn, hard);
      if (fp && fq && foot(m, n, lawn, hard)) {
        faces[k].push([[a, [0, 0, 0]], [b, [0, 0, 0]], [b, fq.map((v, i) => v - q[i])], [a, fp.map((v, i) => v - p[i])]]);
        slopes++;
        const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        for (const [e, end, dir, s] of [[a, p, np, -1], [b, q, nq, 1]]) ends.set(end.join(), [...ends.get(end.join()) ?? [], [k, e, end, dir, [(q[0] - p[0]) / l * s, (q[1] - p[1]) / l * s], s]]);
        if (!hung) behind.push([k, p, q, upright(a, b, d, n)]);
      } else {
        for (const e of [p, q]) stands.add(e.join());
        if (!hung) faces[k].push(upright(a, b, d, n));
      }
    }
    // an end that one slope only comes to: its side goes round, so no wedge stays open to a neighbour mesh's slope
    for (const at of ends.values()) if (at.length === 1) {
      const [[k, e, end, dir, along, s]] = at, feet = fan(end, dir, along, lawn, hard);
      if (!feet) { stands.add(end.join()); continue; } // no room for it (paving beside the slope): the face behind closes it
      const [f0, f1, f2] = feet.map(f => [e, f.map((v, i) => v - end[i])]);
      faces[k].push(s > 0 ? [[e, [0, 0, 0]], f2, f1, f0] : [[e, [0, 0, 0]], f0, f1, f2]);
    }
    // behind a slope the upright face stays only where the slope ends beside an edge with none, or with
    // no way round: its side is open there
    for (const [k, p, q, face] of behind) if (stands.has(p.join()) || stands.has(q.join())) faces[k].push(face);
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
      // every attribute grows by four corners per face, copied from the edge's ends (positions moved, normals
      // outward); an accessor keeps its quantised type unless a lowered point falls outside its range
      for (const sem of prim.listSemantics()) {
        const old = prim.getAttribute(sem), size = old.getElementSize(), e = [], vals = [];
        add.forEach(face => {
          for (const [src, by, n] of face) {
            old.getElement(src, e);
            if (sem === 'POSITION') { const l = local([by[0], by[2], -by[1]]); e.splice(0, 3, e[0] + l[0], e[1] + l[1], e[2] + l[2]); }
            if (sem === 'NORMAL' && n) { const l = local([n[0], 0, -n[1]]), s = Math.hypot(...l) || 1; e.splice(0, 3, l[0] / s, l[1] / s, l[2] / s); }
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
  writeFileSync(`${outOf(dir)}/${f}`, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
  tilesChanged++;
  for (const [k, n] of what) { console.log(`ground edges ${f} ${k}: ${n} faces`); total += n; }
}
console.log(`ground edges: ${total} faces from open soft-ground edges, ${slopes} of them slopes to lower lawn, in ${tilesChanged} tiles`);
