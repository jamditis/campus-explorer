// Words on signs: in the site build (site.sh), the signs of sign_fit.json get a margin on their boards, by the rule that
// Bloomfield has too (boards.mjs). Every word of the campus tiles is checked: one that runs past its board or is covered stops
// the build, with its tile, material and place. Letters on a wall, placed from photographs, are only checked.
//   node sign_fit.mjs MODELS_DIR [--list]     (--list: every word as JSON and nothing written)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { cross, dot, fit, isWord, sub } from './boards.mjs';
import { keepShared, sharedRefs } from './tex.mjs';

/** The triangles of a document in the viewer's metres, and its lists of points, to write them back: { tris, lists: [{ prim, w, P }, ...] }. */
function triangles(doc) {
  const tris = [], lists = [];
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const w = node.getWorldMatrix();
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4) continue;
      const pos = prim.getAttribute('POSITION'), ix = prim.getIndices()?.getArray(), v = [0, 0, 0], mat = prim.getMaterial()?.getName() ?? '';
      const P = Array.from({ length: pos.getCount() }, (_, i) => { pos.getElement(i, v); return [0, 1, 2].map(k => w[k] * v[0] + w[4 + k] * v[1] + w[8 + k] * v[2] + w[12 + k]); });
      if (isWord(mat)) lists.push({ prim, w, P });
      for (let i = 0, m = ix?.length ?? P.length; i < m; i += 3) tris.push({ mat, t: [P[ix ? ix[i] : i], P[ix ? ix[i + 1] : i + 1], P[ix ? ix[i + 2] : i + 2]] });
    }
  }
  return { tris, lists };
}

/** Writes moved corners back into a primitive's own positions. */
function write({ prim, w, P }, moved) {
  const pos = prim.getAttribute('POSITION'), [a, b, c] = [0, 4, 8].map(k => [w[k], w[k + 1], w[k + 2]]), size = dot(a, cross(b, c)), rows = [cross(b, c), cross(c, a), cross(a, b)];
  const values = P.map((p, i) => moved.has(p) ? [i, rows.map(r => dot(r, sub(p, [w[12], w[13], w[14]])) / size)] : null).filter(Boolean); if (!values.length) return;
  if (pos.getNormalized() && values.some(([, v]) => v.some(x => Math.abs(x) > 1))) { // past what the file's whole numbers reach
    const all = new Float32Array(3 * P.length); for (let i = 0, v = [0, 0, 0]; i < P.length; i++) all.set(pos.getElement(i, v), 3 * i); pos.setNormalized(false).setArray(all);
  }
  for (const [i, v] of values) pos.setElement(i, v);
  prim.setAttribute('POSITION', pos);
}

const [dir, list] = process.argv.slice(2); if (!dir) { console.error('usage: node sign_fit.mjs MODELS_DIR [--list]'); process.exit(2); }
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const { signs } = JSON.parse(readFileSync(new URL('./sign_fit.json', import.meta.url), 'utf8'));
const place = (tile, r) => `${tile}: a word of ${r.word?.length ?? r.letters} letters of ${r.mat} at ${r.at.map(v => v.toFixed(1)).join(', ')}`, rows = [], wrong = []; let n = 0, moved = 0;
for (const f of readdirSync(dir).filter(x => /t_-?\d+_-?\d+\.glb$/.test(x)).sort()) {
  const path = join(dir, f), doc = await io.read(path), tile = f.slice(0, -4); if (!doc.getRoot().listMaterials().some(m => isWord(m.getName()))) continue;
  const { tris, lists } = triangles(doc), got = fit(tris, r => !list && signs.some(s => tile.startsWith(s.tile) && s.mat === r.mat && (!s.at || Math.hypot(...sub(s.at, r.at)) < 2)));
  n += got.all.filter(r => r.word.length > 2).length; moved += got.did.length; wrong.push(...got.wrong.map(r => `${place(tile, r)} ${r.why}`));
  for (const r of got.all) if (r.word.length > 2) rows.push({ tile, mat: r.mat, letters: r.word.length, n: r.n, at: r.at, box: r.box, on: r.on, off: r.off, before: r.before, by: r.by, mats: [...r.mats] });
  if (list || !got.did.length) continue;
  for (const d of got.did) console.log(`  ${place(tile, d)}: ${d.k.toFixed(2)} of its size, ${(d.s * 100).toFixed(1)} cm aside, ${(d.z * 100).toFixed(1)} cm up`);
  const points = new Set(got.did.flatMap(d => d.points)); for (const l of lists) write(l, points);
  doc.getRoot().listExtensionsUsed().find(e => e.extensionName === 'EXT_meshopt_compression')?.setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  writeFileSync(path, keepShared(await io.writeBinary(doc), sharedRefs(doc.getRoot().listTextures().map(t => t.getURI()), path, path)));
}
if (list) console.log(JSON.stringify(rows)); else console.log(`sign fit: ${n} words, ${moved} blocks fitted to their boards`);
if (wrong.length) { console.error(`sign fit: ${wrong.length} words do not fit\n  ${wrong.join('\n  ')}`); if (!list) process.exitCode = 1; }
