// Pure part of ground_normals.mjs: the light direction (normal) of the ground's corners. The ground is shaded smooth,
// and where a steep face starts at a flat piece's edge (the face that the scripted ground hangs from its outline, the
// front of a step, a bank) the corners there lean toward that face; a cut along a seam then takes such a normal on to
// new corners inside the paving. Flat asphalt beside the seam was lit as a wall is: a dark line across a parking lot.
// The hidden face under a seam shows too: the two sides differ by a millimetre or have other points along the edge, and
// between them a pixel of the face comes through. Lit as the ground is, it does not stand out.
// Unit-tested from node --test.
import { STEP, UP } from './edges.mjs';

/** A corner whose normal is within this (a cosine: about 14 degrees) of the one it should have keeps it. */
export const NEAR = 0.97;
/** The same for the rough terrain round the campus, which keeps its own light but where a fold's underside takes part in it and a corner looks away from its face. */
export const ASTRAY = 0;
/** Two lying triangles that meet at more than this (a cosine: about 37 degrees) make an edge, not a smooth fold. */
export const CREASE = 0.8;

/** Metres beside a standing face at which the ground is read. */
export const BESIDE = 0.03;

const cross = (a, b, c) => {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
};
const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];

/** The two plan points, one on each side, at which the ground beside the top of the standing triangle a, b, c (model
 * frame) is read: [[x, y], [x, y]], or null when it does not stand. */
export function probes(a, b, c) {
  const n = cross(a, b, c), l = Math.hypot(n[0], n[1]), z = Math.max(a[2], b[2], c[2]), top = [a, b, c].filter(p => p[2] > z - 0.01);
  if (!l) return null;
  // beside the middle of its top edge, a little toward its own middle: at an end of the edge another seam may start
  const at = k => 0.9 * top.reduce((s, p) => s + p[k], 0) / top.length + 0.1 * (a[k] + b[k] + c[k]) / 3;
  return [BESIDE, -BESIDE].map(d => [at(0) + n[0] / l * d, at(1) + n[1] / l * d]);
}

/**
 * Whether the standing triangle a, b, c (model frame) is hidden under a seam: just beside its top, on both sides, ground
 * lies as high as that top (STEP lower at most, half a metre higher at most). The front of a step or a kerb has lower
 * ground on one side. `heights(x, y)`: every height of lying ground there.
 */
export function underSeam(a, b, c, heights) {
  const z = Math.max(a[2], b[2], c[2]);
  return probes(a, b, c)?.every(([x, y]) => heights(x, y).some(h => h > z - STEP && h < z + 0.5)) ?? false;
}

/**
 * Points P ([x, y, z], model frame, z up), their unit normals N and the triangles over them (`tris`, corner indices).
 * Each corner of a lying triangle (not steeper than about 70 degrees, edges.mjs UP) should have the mean normal of the
 * lying triangles that meet at its place without an edge between (CREASE), weighted by their size (a sliver's normal is
 * chance). A corner farther than NEAR from that gets it: in place when all its triangles agree, as a copy when they do
 * not, so a steep triangle keeps its light. `near`: another limit than NEAR. One that `hidden(a, b, c, k)` names (k: the number of the triangle) is lit from above, as lying ground is. Returns { N, from, tris, changed }: the normals with the copies after the old ones, the old
 * index each corner comes from, the triangles over them, and how many corners changed.
 */
export function straighten(P, N, tris, hidden = () => false, near = NEAR) {
  const at = P.map(p => p.map(v => Math.round(v * 1000)).join()), meet = new Map(), face = [], under = [];
  for (let t = 0; t < tris.length; t += 3) {
    const c = [tris[t], tris[t + 1], tris[t + 2]], n = cross(...c.map(i => P[i])), l = Math.hypot(...n), u = n.map(v => v / l);
    face.push(l > 0 && u[2] >= UP ? u : null);
    under.push(l > 0 && Math.abs(u[2]) < UP && hidden(...c.map(i => P[i]), t / 3));
    if (face.at(-1)) for (const i of c) {
      if (!meet.has(at[i])) meet.set(at[i], []);
      meet.get(at[i]).push([u, l]);
    }
  }
  // what each triangle's corner asks of the vertex it uses: a normal, or (null) the one it has
  const want = tris.map((i, q) => {
    const k0 = Math.floor(q / 3), n = face[k0];
    if (!n) return under[k0] && N[i][2] < NEAR ? [0, 0, 1] : null;
    const m = [0, 0, 0];
    for (const [u, w] of meet.get(at[i])) if (dot(u, n) >= CREASE) for (let k = 0; k < 3; k++) m[k] += u[k] * w;
    const l = Math.hypot(...m), u = l ? m.map(v => v / l) : n;
    return dot(u, N[i]) < near ? u : null;
  });
  const asks = new Map(), name = u => (u ? u.map(v => Math.round(v * 1000)).join() : '');
  tris.forEach((i, q) => { if (!asks.has(i)) asks.set(i, new Set()); asks.get(i).add(name(want[q])); });
  const out = [...N], from = P.map((_, i) => i), copies = new Map();
  let changed = 0;
  const to = tris.map((i, q) => {
    if (!want[q]) return i;
    const key = `${i} ${name(want[q])}`;
    if (!copies.has(key)) {
      const j = asks.get(i).size === 1 ? i : out.length;
      if (j !== i) from.push(i);
      out[j] = want[q]; copies.set(key, j); changed++;
    }
    return copies.get(key);
  });
  return { N: out, from, tris: to, changed };
}

/** The corners 0 to n - 1 in the order in which the triangles `tris` first use them, the unused ones last. */
export const inOrder = (tris, n) => [...new Set([...tris, ...Array(n).keys()])];
