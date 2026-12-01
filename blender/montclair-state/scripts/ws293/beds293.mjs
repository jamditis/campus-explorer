// #245: Cole Hall's north beds as meshes on the lawn. Each bed is a band along the north facade line
// y = A x + C (fitted to 'Susan A. Cole Hall walls', the west wing and the east block share it), from `near` to `far`
// metres out from the wall, between x0 and x1, on a grid STEP apart; the top stands TOP over the lawn (the top
// soft ground of the tiles, the old bed mesh left out), with an edge face EDGE deep round it.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { writeFileSync } from 'node:fs';
import { kind, TopIndex } from '/root/lgn-workers/lgn-ce247/wt241/tools/web-export/pave.mjs';
import { toModel } from '/root/lgn-workers/lgn-ce247/wt241/tools/web-export/glbcut.mjs';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const A = -0.2335, C = -100.72, TOP = 0.06, EDGE = 0.1, STEP = 1.0;
const BEDS = [
  { name: 'east', x0: -99.5, x1: -60.5, near: 0.6, far: 6.6 },
  { name: 'west', x0: -159.5, x1: -134.5, near: 0.6, far: 3.1 },
];
const [out, ...files] = process.argv.slice(2);
const soft = new TopIndex(0), pave = new TopIndex(0.7);
for (const f of files) { const doc = await io.read(f);
  for (const node of doc.getRoot().listNodes()) { const m = node.getMesh(); if (!m || node.getExtension('EXT_mesh_gpu_instancing')) continue; const w = node.getWorldMatrix();
    if (/COLE_planting_beds/.test(m.getName())) continue;
    for (const p of m.listPrimitives()) { const mat = p.getMaterial(); const k = kind(m.getName(), mat?.getName(), mat?.getExtras()?.cat ?? '');
      if (!k) continue; const pos = p.getAttribute('POSITION'), ix = p.getIndices()?.getArray(); if (!ix) continue; const q = [0,0,0];
      for (let t = 0; t < ix.length; t += 3) { const c = [0,1,2].map(j => toModel(w, pos.getElement(ix[t+j], q).slice()));
        if (c.every(v => v[0] < -165 || v[0] > -55 || v[1] < -95 || v[1] > -50)) continue;
        (k === 'soft' ? soft : pave).add(...c); } } } }
// the unit vector along the wall (east) and out of it (north)
const L = Math.hypot(1, A), ux = [1 / L, A / L], nx = [-A / L, 1 / L];
const res = []; let worst = 0, onPave = 0;
for (const b of BEDS) {
  const s0 = b.x0 * ux[0] + (A * b.x0 + C) * ux[1], s1 = b.x1 * ux[0] + (A * b.x1 + C) * ux[1];
  const base = [b.x0 - (A * b.x0 + C) * 0 , 0];
  const p0 = [b.x0, A * b.x0 + C];  // a point on the wall line at x0
  const ns = Math.max(1, Math.round((s1 - s0) / STEP)), nd = Math.max(1, Math.round((b.far - b.near) / STEP));
  const V = [], F = [];
  const at = (i, j) => { const s = (s1 - s0) * i / ns, d = b.near + (b.far - b.near) * j / nd;
    const x = p0[0] + ux[0] * s + nx[0] * d, y = p0[1] + ux[1] * s + nx[1] * d; return [x, y]; };
  for (let j = 0; j <= nd; j++) for (let i = 0; i <= ns; i++) {
    const [x, y] = at(i, j); const g = soft.top(x, y);
    if (g === null) throw new Error(`no lawn at ${x}, ${y}`);
    if (pave.top(x, y) !== null) onPave++;
    V.push([x, y, g + TOP]);
  }
  const id = (i, j) => j * (ns + 1) + i;
  for (let j = 0; j < nd; j++) for (let i = 0; i < ns; i++) F.push([id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1)]);
  // the edge face: the rim's vertices again, EDGE lower, joined to the rim
  const rim = [];
  for (let i = 0; i <= ns; i++) rim.push(id(i, 0));
  for (let j = 1; j <= nd; j++) rim.push(id(ns, j));
  for (let i = ns - 1; i >= 0; i--) rim.push(id(i, nd));
  for (let j = nd - 1; j >= 1; j--) rim.push(id(0, j));
  const low = rim.map(k => { V.push([V[k][0], V[k][1], V[k][2] - TOP - EDGE]); return V.length - 1; });
  for (let k = 0; k < rim.length; k++) { const a = rim[k], b2 = rim[(k + 1) % rim.length]; F.push([b2, a, low[k], low[(k + 1) % rim.length]]); }
  res.push({ name: b.name, V, F, area: ((s1 - s0) * (b.far - b.near)).toFixed(1) });
  // the bed surface against a plane fitted to it: how smooth the lawn under it is
  const zs = V.slice(0, (ns + 1) * (nd + 1)).map(v => v[2]); worst = Math.max(worst, Math.max(...zs) - Math.min(...zs));
}
writeFileSync(out, JSON.stringify(res));
console.log(res.map(r => `${r.name}: ${r.V.length} verts, ${r.F.length} faces, ${r.area} m2`).join('; '), '| z span', worst.toFixed(2), '| grid points over paving', onPave);
