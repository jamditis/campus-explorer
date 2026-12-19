// FNORTH13 Irvin D. Reid Hall on the published sw_ tiles (stands in for the plan patch n6/n2, which
// needs a webster rebuild that no host can run tonight; keep that patch for the next one).
//
//  1. Walls: the guessed beige (#d6cbb5), which the grey brick texture turned into grey-green stone,
//     become a light red-brown tint (#e0906f) that the texture darkens to the photo's red-brown brick.
//  2. Windows: the flat pale panes get a dark frame: a dark panel 8 cm larger all round, 1 cm behind
//     each pane (frame colour #2b3236, the building's own dark roof material).
//  3. Entrance: under the east canopy, where windows stood, a 3.2 m glass entrance in a dark frame
//     with a centre mullion (the ground-floor panes behind it are taken out).
//
// In sw_t_0_1 and sw_t_0_2 these materials (SW_brick_wall_d6cbb5, SW_glass_window,
// SW_concrete_roof_2b3236) are used by Reid alone (checked: every triangle lies on Reid's outline).
// New faces go into the existing primitives: no new material, texture or draw call.
// Frame and entrance sizes UNVERIFIED.
//
// usage: NM=tools/web-export/node_modules node n13_reid_tile.mjs models/main
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const require = createRequire(resolve(process.env.NM || 'tools/web-export/node_modules', 'x.js'));
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { MeshoptDecoder, MeshoptEncoder } = require('meshoptimizer');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const fail = (m) => { console.error('FNORTH13 FAIL ' + m); process.exit(1); };
const lin = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });

// world (viewer) <-> node local for a translation + scale node
function frame(n) {
  const m = n.getWorldMatrix();
  if ([1, 2, 4, 6, 8, 9].some((i) => Math.abs(m[i]) > 1e-9)) fail('rotated node ' + n.getName());
  return { toW: (p) => [p[0] * m[0] + m[12], p[1] * m[5] + m[13], p[2] * m[10] + m[14]], toL: (p) => [(p[0] - m[12]) / m[0], (p[1] - m[13]) / m[5], (p[2] - m[14]) / m[10]] };
}

// rewrite a primitive: keep the triangles keep(worldTri) accepts, append `add` (world triangles);
// the tile's quantised storage is kept where the new values fit, the replaced accessors are disposed
function rewrite(doc, n, prim, keep, add) {
  const f = frame(n);
  const pos = prim.getAttribute('POSITION');
  const count = pos.getCount();
  const buf = pos.getBuffer();
  const oldIdx = prim.getIndices();
  const idx = Array.from(oldIdx.getArray());
  const world = (i) => f.toW(pos.getElement(i, []));
  const kept = [];
  let dropped = 0;
  for (let t = 0; t < idx.length; t += 3) {
    const tri = [idx[t], idx[t + 1], idx[t + 2]];
    if (keep(tri.map(world))) kept.push(...tri); else dropped++;
  }
  const newV = add.flat();
  for (const sem of prim.listSemantics()) {
    const a = prim.getAttribute(sem);
    const size = a.getElementSize();
    const out = new Float32Array((count + newV.length) * size);
    for (let i = 0; i < count; i++) out.set(a.getElement(i, []), i * size);
    for (let k = 0; k < newV.length; k++) {
      const [p0, p1, p2] = add[Math.floor(k / 3)];
      let v;
      if (sem === 'POSITION') v = f.toL(newV[k]);
      else if (sem === 'NORMAL') {
        const u = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]], w = [p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]];
        const c = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
        const l = Math.hypot(...c) || 1;
        v = c.map((x) => x / l);
      } else if (sem.startsWith('TEXCOORD')) v = [newV[k][0] + newV[k][2], newV[k][1]];
      else v = a.getElement(0, []);
      out.set(v, (count + k) * size);
    }
    const Arr = a.getArray().constructor, norm = a.getNormalized();
    const lim = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 }[Arr.name];
    const lo = Arr.name.startsWith('Uint') ? 0 : -lim;
    let arr = out;
    if (lim) {
      const q = out.map((v) => Math.round(norm ? v * lim : v));
      if (q.every((v) => v >= lo && v <= lim) && (!norm || out.every((v) => Math.abs(v) <= 1.0001))) arr = Arr.from(q);
    }
    prim.setAttribute(sem, doc.createAccessor().setType(a.getType()).setArray(arr).setNormalized(arr !== out && norm).setBuffer(a.getBuffer()));
    if (a.listParents().every((p) => p === doc.getRoot())) a.dispose();
  }
  const all = kept.concat(newV.map((_, k) => count + k));
  const I = count + newV.length < 65536 ? Uint16Array : Uint32Array;
  prim.setIndices(doc.createAccessor().setType('SCALAR').setArray(new I(all)).setBuffer(oldIdx.getBuffer() || buf));
  if (oldIdx.listParents().every((p) => p === doc.getRoot())) oldIdx.dispose();
  return dropped;
}

// a vertical rectangle facing `nrm` (horizontal, viewer x/z), from s0 to s1 along u, y0 to y1, at plane point o
const rect = (o, u, nrm, off, s0, s1, y0, y1) => {
  const P = (s, y) => [o[0] + u[0] * s + nrm[0] * off, y, o[2] + u[2] * s + nrm[2] * off];
  const q = [P(s0, y0), P(s1, y0), P(s1, y1), P(s0, y1)];
  const face = (a, b, c) => { // wind to face along nrm
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const nx = e1[1] * e2[2] - e1[2] * e2[1], nz = e1[0] * e2[1] - e1[1] * e2[0];
    return nx * nrm[0] + nz * nrm[2] > 0 ? [a, b, c] : [a, c, b];
  };
  return [face(q[0], q[1], q[2]), face(q[0], q[2], q[3])];
};

// panes: glass triangles joined by shared edges into rectangles (world), each with its outward normal
function panes(n, prim) {
  const f = frame(n), pos = prim.getAttribute('POSITION'), idx = prim.getIndices().getArray();
  const key = (p) => p.map((v) => v.toFixed(2)).join(',');
  const nor = prim.getAttribute('NORMAL'), m = n.getWorldMatrix();
  const tris = [], tnorm = [];
  for (let t = 0; t < idx.length; t += 3) {
    tris.push([0, 1, 2].map((j) => f.toW(pos.getElement(idx[t + j], []))));
    const q = nor ? nor.getElement(idx[t], []) : null;
    tnorm.push(q ? [q[0] / m[0], q[2] / m[10]] : null); // the stored normal, in world x and z
  }
  const parent = tris.map((_, i) => i);
  const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
  const edges = new Map();
  tris.forEach((tr, i) => {
    for (let j = 0; j < 3; j++) {
      const e = [key(tr[j]), key(tr[(j + 1) % 3])].sort().join('|');
      if (edges.has(e)) parent[find(i)] = find(edges.get(e)); else edges.set(e, i);
    }
  });
  const groups = new Map();
  const gnorm = new Map();
  tris.forEach((tr, i) => { const r = find(i); if (!groups.has(r)) { groups.set(r, []); gnorm.set(r, tnorm[i]); } groups.get(r).push(tr); });
  const out = [];
  for (const [r, g] of groups.entries()) {
    const [a, b, c] = g[0];
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let nx = e1[1] * e2[2] - e1[2] * e2[1], nz = e1[0] * e2[1] - e1[1] * e2[0];
    const l = Math.hypot(nx, nz);
    if (l < 1e-6) continue; // not vertical
    nx /= l; nz /= l;
    const sn = gnorm.get(r); // face the stored normal (outward), whatever the winding
    if (sn && sn[0] * nx + sn[1] * nz < 0) { nx = -nx; nz = -nz; }
    const u = [-nz, 0, nx];
    const pts = g.flat();
    const ss = pts.map((p) => p[0] * u[0] + p[2] * u[2]), ys = pts.map((p) => p[1]);
    out.push({ o: [a[0] - u[0] * (a[0] * u[0] + a[2] * u[2]), 0, a[2] - u[2] * (a[0] * u[0] + a[2] * u[2])], u, nrm: [nx, 0, nz], s0: Math.min(...ss), s1: Math.max(...ss), y0: Math.min(...ys), y1: Math.max(...ys) });
  }
  return out;
}

// the entrance under the east canopy, on the east wing's wall line from (124.15, 286.97) to (128.84, 297.96)
// (plan x, y; viewer x, -z): 3.2 m wide from s 7.58 to 10.78, sill 136.6, head 139.4
const A = [124.15, 0, -286.97];
const DU = [0.39246, 0, -0.91976]; // along the wall, viewer
const DN = [0.91976, 0, 0.39246]; // outward, viewer
const DOOR = { s0: 7.58, s1: 10.78, y0: 136.6, y1: 139.4 };
const onDoorWall = (p) => Math.abs((p[0] - A[0]) * DN[0] + (p[2] - A[2]) * DN[2]) < 0.3;
const doorS = (p) => (p[0] - A[0]) * DU[0] + (p[2] - A[2]) * DU[2];

const dir = process.argv[2];
let nFrames = 0, nDropped = 0, door = false;
for (const tile of ['sw_t_0_1.glb', 'sw_t_0_2.glb']) {
  const file = dir + '/' + tile;
  const doc = await io.read(file);
  const prims = (mat) => doc.getRoot().listNodes().flatMap((n) => (n.getMesh()?.listPrimitives() || []).filter((p) => p.getMaterial()?.getName() === mat).map((p) => [n, p]));
  // main may already carry ws427's Reid retint (#498): accept the beige or the retinted brick
  const brick = [...prims('SW_brick_wall_d6cbb5'), ...prims('SW_brick_wall_e0906f')], glass = prims('SW_glass_window'), dark = prims('SW_concrete_roof_2b3236');
  if (brick.length !== 1 || glass.length !== 1 || dark.length !== 1) fail(`${tile}: expected one primitive each of brick, glass, dark roof (found ${brick.length}, ${glass.length}, ${dark.length}; already applied?)`);
  const [gn, gp] = glass[0], [dn, dp] = dark[0];
  if (gn !== dn) fail(tile + ': glass and dark roof in different nodes');
  if (dp.getMaterial().getExtras()?.fnorth13) fail(tile + ': already applied (FNORTH13 marker on SW_concrete_roof_2b3236)');
  dp.getMaterial().setExtras({ ...(dp.getMaterial().getExtras() || {}), fnorth13: true });
  // 1. the brick tint
  brick[0][1].getMaterial().setName('SW_brick_wall_e0906f').setBaseColorFactor([...lin('#e0906f'), 1]);
  // 3a. the panes the entrance replaces (ground floor, on its wall line, across its width)
  const inDoor = (tri) => tri.every(onDoorWall) && tri.every((p) => p[1] < 140.5) && tri.every((p) => doorS(p) > DOOR.s0 - 0.8 && doorS(p) < DOOR.s1 + 0.8);
  const ps = panes(gn, gp).filter((p) => !(onDoorWall([p.o[0] + p.u[0] * p.s0, 0, p.o[2] + p.u[2] * p.s0]) && p.y0 < 140.5 && (() => { const s = doorS([p.o[0] + p.u[0] * (p.s0 + p.s1) / 2, 0, p.o[2] + p.u[2] * (p.s0 + p.s1) / 2]); return s > DOOR.s0 - 0.8 && s < DOOR.s1 + 0.8; })()));
  // 2. a dark panel 8 cm larger all round, 1 cm behind each pane
  const backs = ps.flatMap((p) => rect(p.o, p.u, p.nrm, -0.01, p.s0 - 0.08, p.s1 + 0.08, p.y0 - 0.08, p.y1 + 0.08)).map((tri) => tri.map((v) => [v[0], v[1], v[2]]));
  let glassAdd = [], darkAdd = backs;
  if (tile === 'sw_t_0_1.glb') {
    // 3b. the entrance: frame 6 cm proud of the wall, glass 8 cm proud, a centre mullion
    darkAdd = darkAdd.concat(rect(A, DU, DN, 0.06, DOOR.s0 - 0.12, DOOR.s1 + 0.12, DOOR.y0, DOOR.y1 + 0.12));
    glassAdd = rect(A, DU, DN, 0.08, DOOR.s0, DOOR.s1, DOOR.y0, DOOR.y1);
    const mid = (DOOR.s0 + DOOR.s1) / 2;
    darkAdd = darkAdd.concat(rect(A, DU, DN, 0.09, mid - 0.05, mid + 0.05, DOOR.y0, DOOR.y1));
    door = true;
  }
  nDropped += rewrite(doc, gn, gp, (tri) => !(tile === 'sw_t_0_1.glb' && inDoor(tri)), glassAdd);
  rewrite(doc, dn, dp, () => true, darkAdd);
  nFrames += ps.length;
  await io.write(file, doc);
}
if (!door) fail('no entrance');
console.log(`FNORTH13 Reid: brick tint, ${nFrames} window frames (+${2 * nFrames} tris), entrance (+8 tris), ${nDropped} pane triangles under the canopy removed`);
