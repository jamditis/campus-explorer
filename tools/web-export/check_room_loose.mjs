// Export check: nothing small may float in a room. Every room volume (viewer/rooms.json) and every small room
// (viewer/smallrooms.json, with its file in models/rooms) is read with the tiles round it; room_loose.mjs says what
// touches nothing. A thing counts when its middle lies inside the room.
//   node check_room_loose.mjs MODELS ROOMS.json [--list]      (MODELS: the models folder; ROOMS.json: build_rooms.py)
// Exit 1 and a line per floating thing when any is found; prints one summary line.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { floating } from './room_loose.mjs';

const MARGIN = 3, HIGH = 0.5;
const [models, roomsFile] = process.argv.slice(2);
if (!models || !roomsFile) { console.error('usage: node check_room_loose.mjs MODELS ROOMS.json [--list]'); process.exit(64); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

const small = JSON.parse(readFileSync(`${models}/../viewer/smallrooms.json`, 'utf8')).rooms;
const rooms = [
  ...JSON.parse(readFileSync(roomsFile, 'utf8')).volumes.map(v => ({ id: v.id, ring: v.ring, y0: v.y0, y1: v.y1 })),
  ...small.map(r => ({ id: r.id, ring: r.ring, y0: r.y0, y1: r.y1, file: `${models}/rooms/${r.file}` })),
];
for (const r of rooms) {
  const xs = r.ring.map(p => p[0]), zs = r.ring.map(p => p[1]);
  r.lo = [Math.min(...xs) - MARGIN, r.y0 - MARGIN, Math.min(...zs) - MARGIN];
  r.hi = [Math.max(...xs) + MARGIN, r.y1 + MARGIN, Math.max(...zs) + MARGIN];
  r.parts = [];
}
const inRing = (ring, x, z) => ring.reduce((hit, [ax, az], i) => {
  const [bx, bz] = ring[(i + ring.length - 1) % ring.length];
  return (az > z) !== (bz > z) && x < ax + (z - az) * (bx - ax) / (bz - az) ? !hit : hit;
}, false);

/** Adds the triangles of one file that reach into a room of `into` to that room. */
async function read(file, into) {
  const doc = await io.read(file);
  for (const n of doc.getRoot().listNodes()) {
    const mesh = n.getMesh(); if (!mesh) continue;
    const name = `${n.getName() || mesh.getName()} (${file.slice(file.lastIndexOf('/') + 1, -4)})`;
    const inst = n.getExtension('EXT_mesh_gpu_instancing');
    const W = n.getWorldMatrix(), places = [];
    if (!inst) places.push(W);
    else {
      const T = inst.getAttribute('TRANSLATION'), R = inst.getAttribute('ROTATION'), S = inst.getAttribute('SCALE');
      for (let i = 0; i < (T || R || S).getCount(); i++) places.push(mul(W, compose(T ? T.getElement(i, []) : [0, 0, 0], R ? R.getElement(i, []) : [0, 0, 0, 1], S ? S.getElement(i, []) : [1, 1, 1])));
    }
    for (const prim of mesh.listPrimitives()) {
      const P = prim.getAttribute('POSITION'); if (!P || prim.getMode() !== 4) continue;
      const idx = prim.getIndices(), count = idx ? idx.getCount() : P.getCount();
      const local = []; for (let i = 0; i < P.getCount(); i++) local.push(P.getElement(i, []));
      for (const M of places) {
        const V = local.map(p => [M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12], M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13], M[2] * p[0] + M[6] * p[1] + M[10] * p[2] + M[14]]);
        const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
        for (const v of V) for (let k = 0; k < 3; k++) { if (v[k] < lo[k]) lo[k] = v[k]; if (v[k] > hi[k]) hi[k] = v[k]; }
        for (const r of into) {
          if ([0, 1, 2].some(k => lo[k] > r.hi[k] || hi[k] < r.lo[k])) continue;
          const pos = [], tris = [], new_ = new Map();
          const corner = i => { let j = new_.get(i); if (j === undefined) { j = pos.length / 3; pos.push(...V[i]); new_.set(i, j); } return j; };
          for (let i = 0; i + 2 < count; i += 3) {
            const t = [0, 1, 2].map(k => (idx ? idx.getScalar(i + k) : i + k));
            if ([0, 1, 2].some(k => Math.min(V[t[0]][k], V[t[1]][k], V[t[2]][k]) > r.hi[k] || Math.max(V[t[0]][k], V[t[1]][k], V[t[2]][k]) < r.lo[k])) continue;
            tris.push(...t.map(corner));
          }
          if (tris.length) r.parts.push({ name, pos, tris });
        }
      }
    }
  }
}
function compose(t, r, s) { // column-major TRS matrix
  const [x, y, z, w] = r, x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
  return [(1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0, (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0,
    (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0, t[0], t[1], t[2], 1];
}
function mul(a, b) { const o = new Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return o; }

for (const dir of ['main', 'bloomfield']) {
  if (!existsSync(`${models}/${dir}`)) continue;
  for (const f of readdirSync(`${models}/${dir}`)) if (f.endsWith('.glb') && !f.startsWith('far_') && f !== 'skirt.glb') await read(`${models}/${dir}/${f}`, rooms);
}
for (const r of rooms) if (r.file) await read(r.file, [r]);

let count = 0;
for (const r of rooms) {
  const things = floating(r.parts).filter(({ lo, hi }) => {
    const y = (lo[1] + hi[1]) / 2;
    return y > r.y0 - HIGH && y < r.y1 + HIGH && inRing(r.ring, (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2);
  });
  count += things.length;
  for (const t of things.slice(0, process.argv.includes('--list') ? things.length : 10)) {
    const size = t.hi.map((v, k) => (v - t.lo[k]).toFixed(2)).join(' x ');
    const by = t.gap();
    console.log(`loose: ${r.id}: ${size} m (${by ? `${(by.gap * 100).toFixed(1)} cm from ${by.name}` : 'nothing within 50 cm'}) at x ${((t.lo[0] + t.hi[0]) / 2).toFixed(2)}, y ${t.lo[1].toFixed(2)}, z ${((t.lo[2] + t.hi[2]) / 2).toFixed(2)}: ${t.names.join(', ')}`);
  }
}
console.log(`check_room_loose: ${rooms.length} rooms, ${count} things that touch nothing`);
process.exit(count ? 1 : 0);
