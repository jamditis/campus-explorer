// ws330 (#245 follow-up): Cole Hall beds from the published tiles' lawn.
// 1. east: the ws293 east bed redrawn as one mesh that also fills the east block's set-back (recess) out to 0.6 m from its
//    walls, and stops 0.6 m short of the 2020 addition's east face (ws293's band ran ~3 m into the addition).
//    (s, d) = along / out of the facade line y = A x + C; recess walls at s -76.49 (W, continues the addition face s -76.26)
//    and s -63.76 (E), back wall d -9.49 (all read from 'Susan A. Cole Hall walls' / TZ_Cole_north_addition, 0.05 m).
// 2. walkN / walkS: strip beds under the two shrub rows beside the walk east of the round plaza (WS11 bridge walk):
//    from 0.25 m (clear of the 0.18 m brick edging) to 2.05 m out of each walk edge, 0.4 m in from each walk end.
// Each bed: top TOP over the lawn (soft ground, every mulch mesh left out), EDGE-deep edge face round it; cells whose centre
// lies over paving are left out.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { writeFileSync } from 'node:fs';
import { kind, TopIndex } from '../../../../tools/web-export/pave.mjs';
import { toModel } from '../../../../tools/web-export/glbcut.mjs';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const A = -0.2335, C = -100.72, EDGE = 0.1; let TOP = 0.06;
const [out, ...files] = process.argv.slice(2);
const soft = new TopIndex(0), pave = new TopIndex(0.7);
for (const f of files) { const doc = await io.read(f);
  for (const node of doc.getRoot().listNodes()) { const m = node.getMesh(); if (!m || node.getExtension('EXT_mesh_gpu_instancing')) continue; const w = node.getWorldMatrix();
    for (const p of m.listPrimitives()) { const mat = p.getMaterial();
      if (/Mulch|planting_beds/i.test(`${m.getName()} ${mat?.getName() ?? ''}`)) continue;
      const k = kind(m.getName(), mat?.getName(), mat?.getExtras()?.cat ?? '');
      if (!k) continue; const pos = p.getAttribute('POSITION'), ix = p.getIndices()?.getArray(); if (!ix) continue; const q = [0,0,0];
      for (let t = 0; t < ix.length; t += 3) { const c = [0,1,2].map(j => toModel(w, pos.getElement(ix[t+j], q).slice()));
        if (c.every(v => v[0] < -110 || v[0] > -30 || v[1] < -100 || v[1] > -50)) continue;
        (k === 'soft' ? soft : pave).add(...c); } } } }
const lin = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n);
const cat = (...l) => l.reduce((r, a) => r.concat(r.length ? a.slice(1) : a), []);
// a bed on a grid: o = origin, u = along, v = out (unit vectors), S/D breakpoints, keep(s, d) per cell centre
function bed(name, o, u, v, S, D, keep) {
  const V = [], F = [], id = new Map(); let onPave = 0, cells = 0, area = 0;
  const P = (s, d) => [o[0] + u[0] * s + v[0] * d, o[1] + u[1] * s + v[1] * d];
  const vert = (i, j) => { const k = i + ',' + j; if (id.has(k)) return id.get(k); const [x, y] = P(S[i], D[j]);
    const g = soft.top(x, y); if (g === null) throw new Error(`${name}: no lawn at ${x.toFixed(2)}, ${y.toFixed(2)}`);
    V.push([x, y, g + TOP]); id.set(k, V.length - 1); return V.length - 1; };
  for (let j = 0; j < D.length - 1; j++) for (let i = 0; i < S.length - 1; i++) {
    const sc = (S[i] + S[i + 1]) / 2, dc = (D[j] + D[j + 1]) / 2; if (!keep(sc, dc)) continue;
    const [x, y] = P(sc, dc); if (pave.top(x, y) !== null) { onPave++; continue; }
    F.push([vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)]); cells++; area += (S[i + 1] - S[i]) * (D[j + 1] - D[j]); }
  // the edge face: every boundary edge again, EDGE lower
  const cnt = new Map(); for (const f of F) for (let k = 0; k < 4; k++) { const a = f[k], b = f[(k + 1) % 4]; const key = a < b ? a + '_' + b : b + '_' + a; cnt.set(key, (cnt.get(key) || 0) + 1); }
  const low = new Map(); const lo = a => { if (!low.has(a)) { V.push([V[a][0], V[a][1], V[a][2] - TOP - EDGE]); low.set(a, V.length - 1); } return low.get(a); };
  const nTop = F.length;
  for (let n = 0; n < nTop; n++) { const f = F[n]; for (let k = 0; k < 4; k++) { const a = f[k], b = f[(k + 1) % 4]; const key = a < b ? a + '_' + b : b + '_' + a;
    if (cnt.get(key) === 1) F.push([b, a, lo(a), lo(b)]); } }
  const zs = Array.from(id.values()).map(k => V[k][2]);
  console.log(`${name}: ${cells} cells, ${area.toFixed(1)} m2, ${V.length} verts, ${F.length} faces, z ${Math.min(...zs).toFixed(2)}..${Math.max(...zs).toFixed(2)}, cells over paving left out ${onPave}`);
  return { name, V, F, area: area.toFixed(1) };
}
const L = Math.hypot(1, A), u = [1 / L, A / L], n = [-A / L, 1 / L];
// the facade line's origin: the point of the line with s = 0 (s = x ux + y uy along it, d out of it)
const o = [-C * A / (L * L), C / (L * L)];
const sR0 = -76.49 + 0.6, sR1 = -63.76 - 0.6, sW = -76.26 + 0.6, sE = (-60.5 * u[0] + (A * -60.5 + C) * u[1]), dB = -9.49 + 0.6;
const S = cat(lin(sW, sR1, 11), lin(sR1, sE, 25)), D = cat(lin(dB, 0.6, 9), lin(0.6, 6.6, 6));
const res = [bed('east', o, u, n, S, D, (s, d) => d > 0.6 || (s > sR0 && s < sR1))];
// the walk east of the round plaza (WS11_Cole_SW_bed_walk_bridge_UNVERIFIED): its north and south edges
const walk = { S: [[-82.77, -66.63], [-70.95, -69.48]], N: [[-82.37, -63.20], [-70.63, -66.38]] };
for (const [k, side] of [['S', -1], ['N', 1]]) { const [a, b] = walk[k]; const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const uu = [(b[0] - a[0]) / len, (b[1] - a[1]) / len], vv = [-uu[1] * side, uu[0] * side];
  res.push(bed('walk' + k, a, uu, vv, lin(0.4, len - 0.4, 12), lin(0.25, 2.05, 2), () => true)); }
// 3. pebble strips at the wall foot (ws293: the photos show a pebble strip between the east block and its bed), 4 cm over the
//    lawn (2 cm under the mulch): main facade E of the recess, the recess's E, back and W walls, the W one carried on along the
//    addition's E face to the bed's outer edge. Widths/stone UNVERIFIED.
TOP = 0.04;
const n1 = (a, b) => Math.max(1, Math.round((b - a) / 1.0));
for (const [k, s0, s1, d0, d1] of [['pebbleMain', -63.81, sE, -0.12, 0.6], ['pebbleRecessE', -64.36, -63.81, -9.52, 0.6],
  ['pebbleRecessBack', -75.66, -64.36, -9.52, -8.89], ['pebbleRecessW', -76.4, -75.66, -9.52, 6.6]])
  res.push(bed(k, o, u, n, lin(s0, s1, n1(s0, s1)), lin(d0, d1, d1 - d0 > 1 ? n1(d0, d1) : 1), () => true));
writeFileSync(out, JSON.stringify(res));
