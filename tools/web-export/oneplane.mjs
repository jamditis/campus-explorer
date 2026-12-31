// Faces that lie in one plane over each other, look the same way and differ in what they show: which of the two a pixel
// gets changes with every move of the camera, so they flicker (issue #782).
//   usage: node oneplane.mjs [models/bloomfield | FILE.glb ...] [--gap 0.004] [--least 0.01] [--limit N] [--all] [--json OUT.json]
// Reads the files as the viewer gets them. --gap: metres between two faces that still count as one plane (the packing
// moves a corner by up to 1.3 mm). --least: square metres of a place that is worth a line. Exits 1 with more than
// --limit places. Two faces of one material and one colour are left out, and so is what another face hides within 0.6 m.
import { existsSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { overlaps } from './oneplane_geom.mjs';

const args = process.argv.slice(2), option = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args.splice(i, 2)[1]; };
const gap = +option('--gap', 0.004), least = +option('--least', 0.01), limit = +option('--limit', 0), json = option('--json', null);
const all = args.includes('--all'), given = args.filter(a => a !== '--all');
const FAR = /^(?!.*(^|_)t_)(?!bloomfield_-?\d)/; // of a folder: the campus's tiles and the town's squares, not the country round them
const NEAR = /_near_(?=-?\d)/; // what only a near eye sees of a square is looked at together with the square
const files = (given.length ? given : [new URL('../../models/bloomfield', import.meta.url).pathname])
  .flatMap(p => statSync(p).isDirectory() ? readdirSync(p).filter(f => f.endsWith('.glb') && !FAR.test(f) && !NEAR.test(f)).sort().map(f => join(p, f)) : [p]);

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

/** The solid triangles of `files` together, x east, y north, z up: { P: nine numbers each, look: what each shows, looks: their names }. */
export async function soup(files) {
  const docs = await Promise.all(files.map(f => io.read(f))), P = [], look = [], looks = [], at = new Map();
  for (const node of docs.flatMap(d => d.getRoot().listNodes())) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    const w = node.getWorldMatrix(), name = node.getName() || mesh.getName();
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION'), col = prim.getAttribute('COLOR_0'), m = prim.getMaterial();
      if (prim.getMode() !== 4 || !pos || m?.getAlphaMode() === 'BLEND') continue;
      const ix = prim.getIndices()?.getArray() ?? Array.from({ length: pos.getCount() }, (_, i) => i), p = [0, 0, 0], c = [1, 1, 1, 1];
      for (let i = 0; i + 2 < ix.length; i += 3) {
        const tone = [0, 0, 0];
        for (let k = 0; k < 3; k++) {
          pos.getElement(ix[i + k], p); P.push(w[0] * p[0] + w[4] * p[1] + w[8] * p[2] + w[12], -(w[2] * p[0] + w[6] * p[1] + w[10] * p[2] + w[14]), w[1] * p[0] + w[5] * p[1] + w[9] * p[2] + w[13]);
          if (col) { col.getElement(ix[i + k], c); for (let q = 0; q < 3; q++) tone[q] += c[q] / 3; }
        }
        const key = `${m?.getName() ?? ''}${col ? ` #${tone.map(v => Math.round(v * 20).toString(36)).join('')}` : ''}|${name}`;
        if (!at.has(key)) { at.set(key, looks.length); looks.push(key); }
        look.push(at.get(key));
      }
    }
  }
  return { P: Float64Array.from(P), look: Int32Array.from(look), looks };
}

const rows = [];
for (const file of files) {
  const fine = file.replace(/_(-?\d+_-?\d+\.glb)$/, '_near_$1'), { P, look, looks } = await soup(fine !== file && existsSync(fine) ? [file, fine] : [file]), what = i => looks[i].split('|')[0];
  const shows = looks.map(k => k.split('|')[0]), first = shows.map(k => shows.indexOf(k));
  const places = overlaps(P, look.map(l => first[l]), { gap }).filter(o => o.area >= least);
  for (const o of places) rows.push({ file: basename(file, '.glb'), area: +o.area.toFixed(3), at: o.at.map(v => +v.toFixed(2)), up: +o.normal[2].toFixed(2), one: what(o.a), other: what(o.b) });
}
rows.sort((a, b) => b.area - a.area);
for (const r of all ? rows : rows.slice(0, 40)) console.log(`${r.area.toFixed(2).padStart(8)} m2  ${r.file}  (${r.at.join(', ')})  ${r.up > 0.95 ? 'level' : Math.abs(r.up) < 0.3 ? 'upright' : r.up < -0.95 ? 'underside' : 'slope'}  ${r.one} / ${r.other}`);
console.log(`oneplane: ${files.length} files, ${rows.length} places over ${least} m2, ${rows.reduce((s, r) => s + r.area, 0).toFixed(1)} m2 (gap ${gap} m)`);
if (json) writeFileSync(json, JSON.stringify(rows));
process.exit(rows.length > limit ? 1 : 0);
