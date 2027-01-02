// The iron covers, grates and plates of the scripted areas lie in the ground: in the site build (site.sh), each leans as the ground under it does.
// The scripted build lays them level (details.py cover), so on a slope one side went under and the other stood in the air.
//   node covers.mjs MODELS_DIR
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { kind, TopIndex } from './pave.mjs';
import { TILES } from './loose.mjs';
import { boxMeets, toModel } from './glbcut.mjs';
import { having } from './outline.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

export const COVER = /^SW_metal_cover_/; // its material
const OVER = 0.012, NEAR = 0.3, MOST = 0.25, LEAST = 0.004; // metres: its top over the ground (details.py), and how far off the ground under it can be; the steepest lean; a smaller change is none

/** The pieces of a mesh, each the list of its points: corners at one place are one. `P` [x, y, z], `ix` the triangles. */
export function piecesOf(P, ix) {
  const ids = new Map(), up = [], find = a => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; };
  const id = P.map(p => { const k = p.map(v => Math.round(v * 1000)).join(); if (!ids.has(k)) { ids.set(k, up.length); up.push(up.length); } return ids.get(k); });
  for (let t = 0; t < ix.length; t += 3) { up[find(id[ix[t]])] = find(id[ix[t + 1]]); up[find(id[ix[t + 1]])] = find(id[ix[t + 2]]); }
  const out = new Map(); id.forEach((k, i) => { const r = find(k); if (!out.has(r)) out.set(r, []); out.get(r).push(i); }); return [...out.values()];
}

/** The heights of a cover's points `pts` [x, y, z] when it lies as the ground does, with `by`, the climb along x and y that this adds, or null when it does so already. `ground(x, y)`: the heights there.
 *  Along each of its two ways the gentler side of the two counts, so a kerb or a wall at one edge does not tip it. */
export function leaning(pts, ground) {
  const key = p => `${Math.round(p[0] * 200)},${Math.round(p[1] * 200)}`, lid = new Map(); for (const p of pts) { const k = key(p); if (!lid.has(k) || lid.get(k)[2] < p[2]) lid.set(k, p); } // the highest point of each place
  const L = [...lid.values()], c = [0, 1].map(k => (Math.min(...L.map(p => p[k])) + Math.max(...L.map(p => p[k]))) / 2), top = L.reduce((n, p) => n + p[2], 0) / L.length;
  const at = (x, y) => { const h = ground(x, y).filter(z => Math.abs(z - top) < NEAR); return h.length ? Math.max(...h) : null; }, mid = at(...c); if (mid === null) return null;
  const a = L.length < 12 ? Math.atan2(L[1][1] - L[0][1], L[1][0] - L[0][0]) : 0; // a plate lies along its first edge, a round one any way
  const lean = [a, a + Math.PI / 2].map(w => {
    const u = [Math.cos(w), Math.sin(w)], r = Math.max(...L.map(p => Math.abs((p[0] - c[0]) * u[0] + (p[1] - c[1]) * u[1])));
    const s = [1, -1].map(d => { const h = at(c[0] + d * r * u[0], c[1] + d * r * u[1]); return h === null ? null : d * (h - mid) / r; }).filter(v => v !== null).sort((p, q) => Math.abs(p) - Math.abs(q));
    return [u, Math.max(-MOST, Math.min(MOST, s[0] ?? 0))];
  });
  const z = pts.map(p => p[2] - lid.get(key(p))[2] + OVER + mid + lean.reduce((n, [u, s]) => n + s * ((p[0] - c[0]) * u[0] + (p[1] - c[1]) * u[1]), 0));
  const was = [0, 1].map(k => { let n = 0, m = 0; for (const p of L) { n += (p[k] - c[k]) * (p[2] - top); m += (p[k] - c[k]) ** 2; } return m ? n / m : 0; }); // how it leaned
  return z.some((v, i) => Math.abs(v - pts[i][2]) > LEAST) ? Object.assign(z, { by: [0, 1].map(k => lean.reduce((n, [u, s]) => n + s * u[k], 0) - was[k]) }) : null;
}

/** The normal `n` of a tile's point (y up, z south) where the cover now climbs `by` more along the model's x and y. */
export function turned([x, y, z], by) { const t = [x - by[0] * y, y, z + by[1] * y], l = Math.hypot(...t) || 1; return t.map(v => v / l); }

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dir = process.argv[2]; if (!dir) { console.error('usage: node covers.mjs MODELS_DIR'); process.exit(2); }
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
  const files = readdirSync(dir).filter(f => TILES.test(f)).sort(), docs = new Map(), boxes = [];
  function* prims(doc, want) { for (const node of doc.getRoot().listNodes()) { const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue; for (const prim of mesh.listPrimitives()) if (prim.getMode() === 4 && prim.getIndices() && want(mesh, prim.getMaterial())) yield { node, mesh, prim }; } }
  const placed = ({ node, prim }) => { const w = node.getWorldMatrix(), pos = prim.getAttribute('POSITION'), p = [0, 0, 0]; return Array.from({ length: pos.getCount() }, (_, i) => toModel(w, pos.getElement(i, p))); };
  for (const f of having(dir, files, mat => COVER.test(mat))) {
    const doc = await io.read(`${dir}/${f}`), list = [...prims(doc, (_, m) => COVER.test(m?.getName() ?? ''))].map(o => { const P = placed(o); return { ...o, P, pieces: piecesOf(P, o.prim.getIndices().getArray()) }; }); docs.set(f, { doc, list });
    for (const { P, pieces } of list) for (const q of pieces) boxes.push([[0, 1].map(k => Math.min(...q.map(i => P[i][k])) - 0.1), [0, 1].map(k => Math.max(...q.map(i => P[i][k])) + 0.1)]);
  }
  const near = new Map(), key = (x, y) => `${Math.floor(x / 4)},${Math.floor(y / 4)}`; for (const [lo, hi] of boxes) for (let x = lo[0]; x < hi[0] + 4; x += 4) for (let y = lo[1]; y < hi[1] + 4; y += 4) near.set(key(Math.min(x, hi[0]), Math.min(y, hi[1])), true);
  const meets = (lo, hi) => { for (let x = Math.floor(lo[0] / 4); x <= Math.floor(hi[0] / 4); x++) for (let y = Math.floor(lo[1] / 4); y <= Math.floor(hi[1] / 4); y++) if (near.has(`${x},${y}`)) return true; return false; }, top = new TopIndex(0.5);
  for (const f of having(dir, files, (_, [x0, y0, x1, y1]) => boxes.some(([lo, hi]) => boxMeets([x0, y0], [x1, y1], [...lo, ...hi])))) for (const o of prims(docs.get(f)?.doc ?? await io.read(`${dir}/${f}`), (mesh, m) => kind(mesh.getName(), m?.getName() ?? '', m?.getExtras()?.cat ?? ''))) {
    const P = placed(o), ix = o.prim.getIndices().getArray(); for (let t = 0; t < ix.length; t += 3) { const [a, b, c] = [P[ix[t]], P[ix[t + 1]], P[ix[t + 2]]]; if (meets([0, 1].map(k => Math.min(a[k], b[k], c[k])), [0, 1].map(k => Math.max(a[k], b[k], c[k])))) top.add(a, b, c, ''); }
  }
  let all = 0, moved = 0, most = 0; const ground = (x, y) => top.all(x, y).map(([z]) => z);
  for (const [f, { doc, list }] of docs) {
    let changed = false;
    for (const { node, prim, P, pieces } of list) {
      const w = node.getWorldMatrix(); if (Math.abs(w[5] - w[0]) > 1e-6 * Math.abs(w[0]) || w[1] || w[2] || w[4] || w[6]) throw new Error(`covers: ${f} holds a turned cover`); // its heights are those of the file, times the scale
      const old = prim.getAttribute('POSITION'), arr = new Float32Array(old.getCount() * 3), e = [0, 0, 0], light = prim.getAttribute('NORMAL'), lit = light && new Float32Array(light.getCount() * 3); let any = false; for (let i = 0; lit && i < light.getCount(); i++) { light.getElement(i, e); lit.set(e, 3 * i); } for (let i = 0; i < old.getCount(); i++) { old.getElement(i, e); arr.set(e, 3 * i); }
      for (const q of pieces) { all++; const z = leaning(q.map(i => P[i]), ground); if (!z) continue; moved++; any = true; q.forEach((i, n) => { most = Math.max(most, Math.abs(z[n] - P[i][2])); arr[3 * i + 1] += (z[n] - P[i][2]) / w[5]; if (lit) lit.set(turned(lit.subarray(3 * i, 3 * i + 3), z.by), 3 * i); }); }
      if (any) { changed = true; for (const [name, a, data] of [['POSITION', old, arr], ['NORMAL', light, lit]]) if (data) { prim.setAttribute(name, doc.createAccessor().setType('VEC3').setArray(data).setBuffer(a.getBuffer())); if (!a.listParents().some(x => x.propertyType !== 'Root')) a.dispose(); } }
    }
    if (!changed) continue; const path = `${dir}/${f}`;
    doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
    writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
  }
  console.log(`covers: ${moved} of ${all} lean as the ground does now, the farthest point moved ${(most * 100).toFixed(1)} cm`);
}
