// Puts faces that lie in one plane over each other apart, before a town's file is packed (town_pack.mjs): the smaller face, or the later of two alike,
// comes forward by APART, and what lies on a roof by ROOF, because a roof is seen from a kilometre (at 300 m the depth of two faces 1 cm apart is the same number:
// the light coping showed through the black roof of the library, issue #782). oneplane.mjs finds what is left.
import { pairs } from './oneplane_geom.mjs';

export const APART = 0.008, ROOF = 0.03, WIDE = 0.5; // metres; APART: the 4 mm that oneplane.mjs asks for and a step of the packed grid, 3.3 mm; WIDE: square metres of a face over a roof that a far eye sees
// The ground is one net whose pieces share their edges: a piece that came forward alone would leave a slit beside it, and one would see the sky in it. So the ground
// stays where it is, and what lies under it goes back.
const NET = /^(walk_|sidewalk|city_lawn|drive_|herringbone|lot_|kerb|SW_asphalt_painted)/;
const SAME = 0.001, MOST = 0.12; // metres under which two faces have no order of their own; the farthest that a face comes forward
// how alike two faces look to count here, about 1.8 degrees: wider than oneplane.mjs asks, because the packed grid turns a narrow face by up to a degree
const TILT = 0.9995;

const find = (up, i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };

/** Moves the corners of the faces of `docs`, one document or several that are drawn together. Returns { faces, moved, most }: how many faces it has, how many it moved,
 * and the farthest move in metres. */
export function settle(docs) {
  const P = [], look = [], from = [], looks = new Map(), prims = []; // `from`: the primitive and the first of the three indices of each triangle
  for (const node of [].concat(docs).flatMap(d => d.getRoot().listNodes())) {
    const mesh = node.getMesh(); if (!mesh || node.getExtension('EXT_mesh_gpu_instancing')) continue;
    if (node.getWorldMatrix().some((v, k) => v !== +(k % 5 === 0))) continue; // a hand of a clock turns: it stays as it is
    for (const prim of mesh.listPrimitives()) {
      const pos = prim.getAttribute('POSITION').getArray(), col = prim.getAttribute('COLOR_0')?.getArray(), ix = prim.getIndices().getArray(), name = prim.getMaterial().getName(), p = prims.length;
      prims.push({ prim, pos, ix, high: /^(roof|trim|wall)_/.test(name), net: NET.test(name), first: look.length });
      for (let t = 0; t < ix.length; t += 3) {
        for (let k = 0; k < 3; k++) { const o = ix[t + k] * 3; P.push(pos[o], -pos[o + 2], pos[o + 1]); }
        const tone = col ? [0, 1, 2].map(k => Math.round(col[ix[t] * 4 + k] / 65535 * 20)).join() : '', key = `${name} ${tone}`;
        if (!looks.has(key)) looks.set(key, looks.size);
        look.push(looks.get(key)); from.push([p, t]);
      }
    }
  }
  const T = Float64Array.from(P), n = look.length, N = new Float64Array(n * 3), A = new Float64Array(n), up = Int32Array.from({ length: n }, (_, i) => i);
  for (let i = 0; i < n; i++) {
    const o = i * 9, u = [0, 1, 2].map(k => T[o + 3 + k] - T[o + k]), v = [0, 1, 2].map(k => T[o + 6 + k] - T[o + k]);
    const c = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...c) || 1;
    for (let k = 0; k < 3; k++) N[i * 3 + k] = c[k] / l;
    A[i] = l / 2;
  }
  const alike = (i, j) => N[i * 3] * N[j * 3] + N[i * 3 + 1] * N[j * 3 + 1] + N[i * 3 + 2] * N[j * 3 + 2] > 0.9999;
  // triangles that share a corner and a plane are one face and move as one
  for (const { ix, first } of prims) {
    const at = new Map();
    for (let t = 0; t < ix.length; t++) { const i = first + Math.floor(t / 3), was = at.get(ix[t]) ?? at.set(ix[t], []).get(ix[t]); for (const j of was) if (alike(i, j)) up[find(up, i)] = find(up, j); was.push(i); }
  }
  const size = new Float64Array(n); for (let i = 0; i < n; i++) size[find(up, i)] += A[i];
  // which face lies over which, and how far apart they have to be
  const rules = new Map(), high = prims.map(q => q.high);
  pairs(T, look, ROOF, (i, j, area, off, _, normal) => {
    const a = find(up, i), b = find(up, j); if (a === b) return;
    const roof = normal[2] > 0.7 && high[from[i][0]] && high[from[j][0]] && Math.min(size[a], size[b]) >= WIDE;
    if (!roof && Math.abs(off) >= APART) return;
    const key = a < b ? a * n + b : b * n + a, want = roof ? ROOF : APART, was = rules.get(key);
    if (!was || was.want < want) rules.set(key, { a: Math.min(a, b), b: Math.max(a, b), want, off: a < b ? off : -off });
  }, { whole: true, flat: TILT });
  // One order for all faces of a pile, so that no two of them push each other on in turn: by their planes, and in one plane the larger face first
  const links = new Map(), place = new Map(), depth = new Map(), link = (i, j, off) => (links.get(i) ?? links.set(i, []).get(i)).push([j, off]);
  for (const { a, b, off } of rules.values()) { link(a, b, off); link(b, a, -off); }
  for (const first of links.keys()) {
    if (depth.has(first)) continue;
    const list = [first]; depth.set(first, 0); // how far each lies over the first, from one to the next
    for (const i of list) for (const [j, off] of links.get(i)) if (!depth.has(j)) { depth.set(j, depth.get(i) + off); list.push(j); }
    list.sort((i, j) => depth.get(i) - depth.get(j));
    let layer = 0; const layers = new Map(list.map((i, k) => [i, k && depth.get(i) - depth.get(list[k - 1]) > SAME ? ++layer : layer]));
    list.sort((i, j) => layers.get(i) - layers.get(j) || size[j] - size[i] || i - j).forEach((i, k) => place.set(i, k));
  }
  const over = [...rules.values()].map(({ a, b, want, off }) => place.get(a) < place.get(b) ? { a, b, gap: want - off } : { a: b, b: a, gap: want + off }).sort((p, q) => place.get(p.a) - place.get(q.a));
  const go = new Float64Array(n), net = i => prims[from[i][0]].net && N[i * 3 + 2] > 0.5;
  // from the top: what lies under the ground goes back, and what lies under that
  for (const { a, b, gap } of over.toReversed()) if (!net(a) && (net(b) || go[b] < 0) && gap - go[b] > 1e-4) go[a] = Math.min(go[a], -Math.min(MOST, gap - go[b]));
  // from below, the rest: in this order each lower face has its last place before the one over it is set
  for (const { a, b, gap } of over) if (!net(b) && go[b] >= 0 && go[a] + gap > 1e-4) go[b] = Math.max(go[b], Math.min(MOST, go[a] + gap));
  // the corners of the face, and those of the faces that stand on its rim, so that no slit opens
  let moved = 0; const at = (o, pos) => `${Math.round(pos[o] * 1000)},${Math.round(pos[o + 1] * 1000)},${Math.round(pos[o + 2] * 1000)}`;
  for (const { prim, pos, ix, first } of prims) {
    const steps = new Map(), count = ix.length / 3;
    for (let t = 0; t < count; t++) {
      const i = first + t, d = go[find(up, i)]; if (!d) continue; if (find(up, i) === i) moved++;
      for (let k = 0; k < 3; k++) { const key = at(ix[t * 3 + k] * 3, pos), list = steps.get(key) ?? steps.set(key, []).get(key); if (!list.some(s => find(up, s.i) === find(up, i))) list.push({ i, d }); }
    }
    if (!steps.size) continue;
    const next = Float32Array.from(pos), done = new Set();
    for (let t = 0; t < count; t++) for (let k = 0; k < 3; k++) {
      const v = ix[t * 3 + k], i = first + t; if (done.has(v)) continue; done.add(v); if (net(i)) continue;
      const here = steps.get(at(v * 3, pos)) ?? [];
      for (const s of here) {
        if (alike(s.i, i) ? find(up, s.i) !== find(up, i) : here.some(q => q !== s && alike(q.i, s.i) && (Math.abs(q.d) > Math.abs(s.d) || q.d === s.d && q.i < s.i))) continue; // a neighbour in the same plane stays; of two that move one way, the farther counts
        for (let q = 0; q < 3; q++) next[v * 3 + q] += s.d * [N[s.i * 3], N[s.i * 3 + 2], -N[s.i * 3 + 1]][q];
      }
    }
    prim.getAttribute('POSITION').setArray(next);
  }
  return { faces: n ? new Set(Array.from({ length: n }, (_, i) => find(up, i))).size : 0, moved, most: go.reduce((a, b) => Math.max(a, Math.abs(b)), 0) };
}
