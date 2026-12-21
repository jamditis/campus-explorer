// Pure geometry for raise_ground.mjs: one lawn sheet stretched over a ring, for a place where the ground was modelled
// lower than it is. The ring's edge takes the heights of what it meets, and the inside is a smooth surface between
// them, so the sheet joins the ground round it with no step. No dependencies but pave.mjs; unit-tested from node --test.
import { refine } from './pave.mjs';

export const SIDE = 1; // metres: the longest triangle side in a sheet
export const EDGE = 0.5; // metres: the longest side along its ring, so its edge follows the ground it meets

/** The triangles (corner indices, anticlockwise) of a closed ring [[x, y], ...] that does not cross itself, by cutting
 * off its ears. Throws where the ring crosses itself: no ear is left to cut, or the last triangle faces down. */
export function triangulate(ring) {
  const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  let area = 0;
  for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length]; area += a[0] * b[1] - b[0] * a[1]; }
  const left = ring.map((_, i) => i), out = [];
  if (area < 0) left.reverse();
  while (left.length > 3) {
    const n = left.length;
    let best = -1, wide = 0; // of the ears, the least thin one: fewer slivers
    for (let k = 0; k < n; k++) {
      const [i, j, l] = [left[(k + n - 1) % n], left[k], left[(k + 1) % n]], [a, b, c] = [ring[i], ring[j], ring[l]], d = cross(a, b, c);
      if (d <= 1e-9) continue;
      if (left.some(q => q !== i && q !== j && q !== l && cross(a, b, ring[q]) >= 0 && cross(b, c, ring[q]) >= 0 && cross(c, a, ring[q]) >= 0)) continue;
      const long = Math.max(Math.hypot(b[0] - a[0], b[1] - a[1]), Math.hypot(c[0] - b[0], c[1] - b[1]), Math.hypot(a[0] - c[0], a[1] - c[1]));
      if (d / long ** 2 > wide) { wide = d / long ** 2; best = k; }
    }
    if (best < 0) throw new Error('the ring crosses itself');
    out.push(left[(best + n - 1) % n], left[best], left[(best + 1) % n]);
    left.splice(best, 1);
  }
  out.push(...left);
  // every ear cut above faces up, so a ring that crosses itself shows in the last triangle
  if (cross(...left.map(i => ring[i])) <= 0) throw new Error('the ring crosses itself');
  return out;
}

/**
 * The sheet over the ring `corners`: { P: [[x, y, z], ...], tris: flat corner indices, facing up }. `rim(x, y)` gives the height
 * at a point of the ring, or null where it meets nothing: that corner then takes its height from its neighbours, as
 * the inside does (each inner corner is the mean of the corners it shares an edge with, nearer ones counting more).
 * Throws when the rim meets nothing at all.
 */
export function sheet(corners, rim, side = SIDE) {
  const ring = corners.flatMap(([x, y], i) => {
    const [u, v] = corners[(i + 1) % corners.length], n = Math.max(1, Math.ceil(Math.hypot(u - x, v - y) / EDGE));
    return Array.from({ length: n }, (_, k) => [x + (u - x) * k / n, y + (v - y) * k / n]);
  });
  const pts = { X: ring.map(p => p[0]), Y: ring.map(p => p[1]), Z: ring.map(() => 0) };
  const { tris } = refine(pts, triangulate(ring), () => true, side, 24), n = pts.X.length;
  const uses = new Map(), near = Array.from({ length: n }, () => new Map());
  for (let t = 0; t < tris.length; t += 3) for (const [i, j] of [[tris[t], tris[t + 1]], [tris[t + 1], tris[t + 2]], [tris[t + 2], tris[t]]]) {
    const k = i < j ? `${i},${j}` : `${j},${i}`, w = 1 / Math.max(0.01, Math.hypot(pts.X[i] - pts.X[j], pts.Y[i] - pts.Y[j]));
    uses.set(k, (uses.get(k) ?? 0) + 1);
    near[i].set(j, w); near[j].set(i, w);
  }
  const fixed = new Uint8Array(n);
  for (const [k, c] of uses) if (c === 1) for (const i of k.split(',').map(Number)) {
    if (fixed[i]) continue;
    const z = rim(pts.X[i], pts.Y[i]);
    if (z !== null) { pts.Z[i] = z; fixed[i] = 1; }
  }
  const known = pts.Z.filter((_, i) => fixed[i]);
  if (!known.length) throw new Error('the ring meets no ground');
  const mean = known.reduce((a, b) => a + b) / known.length;
  for (let i = 0; i < n; i++) if (!fixed[i]) pts.Z[i] = mean;
  for (let round = 0, most = 1; round < 5000 && most > 1e-5; round++) {
    most = 0;
    for (let i = 0; i < n; i++) if (!fixed[i]) {
      let s = 0, w = 0;
      for (const [j, u] of near[i]) { s += u * pts.Z[j]; w += u; }
      const z = s / w;
      most = Math.max(most, Math.abs(z - pts.Z[i]));
      pts.Z[i] = z;
    }
  }
  return { P: pts.X.map((x, i) => [x, pts.Y[i], pts.Z[i]]), tris };
}
