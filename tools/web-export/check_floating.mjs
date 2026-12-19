// Export check: no small mesh may float. A node or GPU instance whose box is under 15 m across must have
// other geometry (its building, the ground or the skirt) within 3 m around it that reaches to within 5 m of its
// bottom. Catches pieces placed at the wrong height or offset, such as a pane linked into a collection that
// empties instance (n14's CELS pane drawn 34 more times ~130 m up, Dec. 2026).
//   node check_floating.mjs DIR [--list]      (DIR: models/main; reads DIR/*.glb and DIR/skirt.glb)
// Exit 1 and a line per floating piece when any is found; prints one summary line.
// Support comes from every tile, so a pane is held up by its building in the next tile. Support is the surface,
// not only its vertices: each triangle is sampled at the corners and centre of every 2 m cell it covers.
// Two passes read one file at a time: the first keeps only the small pieces' boxes, the second fills the support
// grid only in the cells around them. Memory is the grid and the boxes, not the geometry.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { readdirSync } from 'node:fs';

const SMALL = 15, REACH = 3, GAP = 5, CELL = 2, NONE = -1e9;
const dir = process.argv[2];
if (!dir) { console.error('usage: node check_floating.mjs DIR'); process.exit(64); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const mul = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
function compose(t, r, s) { // column-major TRS matrix
  const [x, y, z, w] = r, x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
  return [(1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0, (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0,
    (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0, t[0], t[1], t[2], 1];
}
const mat4 = (a, b) => { const o = new Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return o; };
const cell = (v) => Math.floor(v / CELL);
const key = (x, z) => x * 100003 + z;

/** Calls fn(id, name, M, local, tris) for each drawn piece of file number fi, one file in memory at a time. A
 *  GPU-instanced node gives one piece per instance; all instances of a node share its id, unique across files. */
async function eachPiece(fi, fn) {
  const doc = await io.read(`${dir}/${files[fi]}`);
  for (const [ni, n] of doc.getRoot().listNodes().entries()) {
    const id = fi * 1e7 + ni, mesh = n.getMesh(); if (!mesh) continue;
    const local = [], tris = [];
    for (const p of mesh.listPrimitives()) {
      const pos = p.getAttribute('POSITION'); if (!pos) continue;
      const base = local.length, idx = p.getIndices();
      for (let i = 0; i < pos.getCount(); i++) local.push(pos.getElement(i, []));
      if (p.getMode() !== 4) continue; // points and lines: vertices only
      const cnt = idx ? idx.getCount() : pos.getCount();
      for (let i = 0; i + 2 < cnt; i += 3) tris.push(base + (idx ? idx.getScalar(i) : i), base + (idx ? idx.getScalar(i + 1) : i + 1), base + (idx ? idx.getScalar(i + 2) : i + 2));
    }
    if (!local.length) continue;
    const W = n.getWorldMatrix(), inst = n.getExtension('EXT_mesh_gpu_instancing');
    const name = n.getName() || mesh.getName();
    if (!inst) { fn(id, name, W, local, tris); continue; }
    const T = inst.getAttribute('TRANSLATION'), R = inst.getAttribute('ROTATION'), S = inst.getAttribute('SCALE');
    const cnt = (T || R || S).getCount();
    for (let i = 0; i < cnt; i++) fn(id, `${name} #${i}`, mat4(W, compose(T ? T.getElement(i, []) : [0, 0, 0], R ? R.getElement(i, []) : [0, 0, 0, 1], S ? S.getElement(i, []) : [1, 1, 1])), local, tris);
  }
}

const files = readdirSync(dir).filter((f) => f.endsWith('.glb') && !f.startsWith('far_'));
const tiles = files.filter((f) => f !== 'skirt.glb').length;

// pass 1: the small pieces' boxes, and the cells their support can come from
const small = [], needed = new Map(); // needed: cell x -> Set of cell z
for (let fi = 0; fi < files.length; fi++) if (files[fi] !== 'skirt.glb') await eachPiece(fi, (id, name, M, local) => {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (const p of local) { const v = mul(M, p); for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], v[k]); hi[k] = Math.max(hi[k], v[k]); } }
  if (Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) > SMALL) return;
  small.push({ f: files[fi], id, name, lo, hi });
  for (let x = cell(lo[0] - REACH); x <= cell(hi[0] + REACH); x++) {
    let s = needed.get(x); if (!s) needed.set(x, (s = new Set()));
    for (let z = cell(lo[2] - REACH); z <= cell(hi[2] + REACH); z++) s.add(z);
  }
});
const zs = new Map([...needed].map(([x, s]) => [x, Int32Array.from(s).sort()]));
const zFrom = (a, z) => { let l = 0, h = a.length; while (l < h) { const m = (l + h) >> 1; if (a[m] < z) l = m + 1; else h = m; } return l; };

// pass 2: per needed cell, the two highest surface points of different nodes, so a piece is never held up by
// itself or by another instance of its own node
const top = new Map();
function put(k, y, id) {
  const t = top.get(k);
  if (!t) { top.set(k, [y, id, NONE, -1]); return; }
  if (t[1] === id) t[0] = Math.max(t[0], y);
  else if (y > t[0]) { t[2] = t[0]; t[3] = t[1]; t[0] = y; t[1] = id; }
  else if (t[3] === id || y > t[2]) { t[2] = Math.max(t[2], y); t[3] = id; }
}
function point(x, y, z, id) { const cx = cell(x), a = zs.get(cx); if (!a) return; const cz = cell(z), i = zFrom(a, cz); if (a[i] === cz) put(key(cx, cz), y, id); }
function triangle(a, b, c, id) {
  for (const [p, q] of [[a, b], [b, c], [c, a]]) { // edges (and vertices), which also cover walls seen edge-on
    const n = Math.ceil(Math.hypot(q[0] - p[0], q[2] - p[2]) / (CELL / 2));
    for (let i = 0; i <= n; i++) { const t = n ? i / n : 0; point(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t, id); }
  }
  const d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2]);
  if (Math.abs(d) < 1e-9) return;
  const x0 = cell(Math.min(a[0], b[0], c[0])), x1 = cell(Math.max(a[0], b[0], c[0]));
  const z0 = cell(Math.min(a[2], b[2], c[2])), z1 = cell(Math.max(a[2], b[2], c[2]));
  if (x0 === x1 && z0 === z1) return; // within one cell: the vertices said it all
  const at = (x, z) => { // the triangle's height over (x, z), or NONE outside it
    const u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d, w = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d;
    return u < -1e-6 || w < -1e-6 || u + w > 1 + 1e-6 ? NONE : a[1] + u * (b[1] - a[1]) + w * (c[1] - a[1]);
  };
  for (let x = x0; x <= x1; x++) {
    const col = zs.get(x); if (!col) continue;
    for (let i = zFrom(col, z0); i < col.length && col[i] <= z1; i++) {
      const z = col[i]; let y = NONE;
      for (const [sx, sz] of [[0, 0], [1, 0], [0, 1], [1, 1], [0.5, 0.5]]) y = Math.max(y, at((x + sx) * CELL, (z + sz) * CELL));
      if (y > NONE) put(key(x, z), y, id);
    }
  }
}
if (zs.size) for (let fi = 0; fi < files.length; fi++) await eachPiece(fi, (id, name, M, local, tris) => {
  const V = local.map((p) => mul(M, p));
  if (tris.length) for (let i = 0; i < tris.length; i += 3) triangle(V[tris[i]], V[tris[i + 1]], V[tris[i + 2]], id);
  else for (const v of V) point(v[0], v[1], v[2], id);
});


const bad = [];
for (const p of small) {
  let support = NONE;
  for (let x = cell(p.lo[0] - REACH); x <= cell(p.hi[0] + REACH); x++) for (let z = cell(p.lo[2] - REACH); z <= cell(p.hi[2] + REACH); z++) {
    const t = top.get(key(x, z));
    if (t) support = Math.max(support, t[1] !== p.id ? t[0] : t[2]);
  }
  if (support === NONE) continue; // nothing at all around it: outside the model
  if (p.lo[1] > support + GAP) bad.push(`${p.f}: ${p.name} bottom ${p.lo[1].toFixed(1)} m, highest geometry within ${REACH} m ${support.toFixed(1)} m (at x ${p.lo[0].toFixed(0)}, z ${p.lo[2].toFixed(0)})`);
}
if (bad.length) { for (const b of bad.slice(0, process.argv.includes('--list') ? bad.length : 40)) console.log('floating: ' + b); }
console.log(`check_floating: ${small.length} small pieces in ${tiles} files, ${bad.length} more than ${GAP} m above anything within ${REACH} m`);
process.exit(bad.length ? 1 : 0);
