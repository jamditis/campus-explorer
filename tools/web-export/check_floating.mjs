// Export check: no small mesh may float. A node or GPU instance whose box is under 15 m across must have
// other geometry (its building, the ground or the skirt) within 3 m around it that reaches to within 5 m of its
// bottom. Catches pieces placed at the wrong height or offset, such as a pane linked into a collection that
// empties instance (n14's CELS pane drawn 34 more times ~130 m up, Dec. 2026).
//   node check_floating.mjs DIR [--list]      (DIR: models/main; reads DIR/*.glb and DIR/skirt.glb)
// Exit 1 and a line per floating piece when any is found; prints one summary line.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { readdirSync } from 'node:fs';

const SMALL = 15, REACH = 3, GAP = 5, CELL = 2;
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

/** Each drawn piece of a file: { name, vertices (world), box }. A GPU-instanced node gives one piece per instance. */
async function pieces(file) {
  const doc = await io.read(file), out = []; let gid = 0;
  for (const n of doc.getRoot().listNodes()) {
    gid++;
    const mesh = n.getMesh(); if (!mesh) continue;
    const local = [];
    for (const p of mesh.listPrimitives()) { const pos = p.getAttribute('POSITION'); if (!pos) continue; for (let i = 0; i < pos.getCount(); i++) local.push(pos.getElement(i, [])); }
    const W = n.getWorldMatrix(), inst = n.getExtension('EXT_mesh_gpu_instancing');
    const mats = [];
    if (inst) {
      const T = inst.getAttribute('TRANSLATION'), R = inst.getAttribute('ROTATION'), S = inst.getAttribute('SCALE');
      const cnt = (T || R || S).getCount();
      for (let i = 0; i < cnt; i++) mats.push(mat4(W, compose(T ? T.getElement(i, []) : [0, 0, 0], R ? R.getElement(i, []) : [0, 0, 0, 1], S ? S.getElement(i, []) : [1, 1, 1])));
    } else mats.push(W);
    mats.forEach((M, i) => {
      const V = local.map((p) => mul(M, p)); if (!V.length) return;
      const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
      for (const v of V) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], v[k]); hi[k] = Math.max(hi[k], v[k]); }
      out.push({ name: `${n.getName() || mesh.getName()}${inst ? ' #' + i : ''}`, gid, V, lo, hi });
    });
  }
  return out;
}

const tiles = readdirSync(dir).filter((f) => f.endsWith('.glb') && f !== 'skirt.glb' && !f.startsWith('far_'));
const ground = new Map(); // CELL grid of the skirt's highest vertex
for (const p of await pieces(`${dir}/skirt.glb`)) for (const v of p.V) { const k = Math.floor(v[0] / CELL) * 100003 + Math.floor(v[2] / CELL); ground.set(k, Math.max(ground.get(k) ?? -1e9, v[1])); }
const bad = []; let checked = 0;
for (const f of tiles) {
  const P = await pieces(`${dir}/${f}`);
  // per cell: the two highest vertices of different nodes, so a piece is never held up by itself or by another
  // instance of its own node
  const top = new Map();
  P.forEach((p) => { const id = p.gid; for (const v of p.V) { const k = Math.floor(v[0] / CELL) * 100003 + Math.floor(v[2] / CELL); const t = top.get(k);
    if (!t) top.set(k, [[v[1], id], [-1e9, -1]]); else if (t[0][1] === id) t[0][0] = Math.max(t[0][0], v[1]); else if (v[1] > t[0][0]) { t[1] = t[0]; t[0] = [v[1], id]; } else if (v[1] > t[1][0] && t[1][1] !== id) t[1] = [v[1], id]; else if (t[1][1] === id) t[1][0] = Math.max(t[1][0], v[1]); } });
  P.forEach((p) => {
    const id = p.gid;
    if (Math.hypot(p.hi[0] - p.lo[0], p.hi[1] - p.lo[1], p.hi[2] - p.lo[2]) > SMALL) return;
    checked++;
    let support = -1e9;
    for (let x = Math.floor((p.lo[0] - REACH) / CELL); x <= Math.floor((p.hi[0] + REACH) / CELL); x++) for (let z = Math.floor((p.lo[2] - REACH) / CELL); z <= Math.floor((p.hi[2] + REACH) / CELL); z++) {
      const k = x * 100003 + z, t = top.get(k);
      if (t) support = Math.max(support, t[0][1] !== id ? t[0][0] : t[1][0]);
      if (ground.has(k)) support = Math.max(support, ground.get(k));
    }
    if (support === -1e9) return; // nothing at all around it: outside the model
    if (p.lo[1] > support + GAP) bad.push(`${f}: ${p.name} bottom ${p.lo[1].toFixed(1)} m, highest geometry within ${REACH} m ${support.toFixed(1)} m (at x ${p.lo[0].toFixed(0)}, z ${p.lo[2].toFixed(0)})`);
  });
}
if (bad.length) { for (const b of bad.slice(0, process.argv.includes('--list') ? bad.length : 40)) console.log('floating: ' + b); }
console.log(`check_floating: ${checked} small pieces in ${tiles.length} files, ${bad.length} more than ${GAP} m above anything within ${REACH} m`);
process.exit(bad.length ? 1 : 0);
