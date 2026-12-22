// Mesh steps of the light town (town_lite.mjs), without files or glTF: the campus ground as a height grid, and a
// simplified mesh's own vertices and normals.

/**
 * Ground vertices [x, y, z, ...] as one height grid of `cell` m cells: { P, I }. A cell takes the mean height in it, gaps up
 * to `fill` cells take their neighbours' mean, and the whole grid lies `sink` m lower.
 */
export function heightGrid(V, { cell, fill, sink }) {
  const sum = new Map(), key = (i, j) => i * 65536 + j, at = k => [Math.floor(k / 65536), k % 65536];
  let x0 = Infinity, z0 = Infinity;
  for (let i = 0; i < V.length; i += 3) { x0 = Math.min(x0, V[i]); z0 = Math.min(z0, V[i + 2]); }
  x0 -= (fill + 1) * cell; z0 -= (fill + 1) * cell;
  for (let i = 0; i < V.length; i += 3) {
    const k = key(Math.round((V[i] - x0) / cell), Math.round((V[i + 2] - z0) / cell)), c = sum.get(k) ?? [0, 0];
    c[0] += V[i + 1]; c[1]++; sum.set(k, c);
  }
  const h = new Map([...sum].map(([k, [y, n]]) => [k, y / n])), round = [-1, 0, 1].flatMap(i => [-1, 0, 1].map(j => [i, j]));
  for (let n = 0; n < fill; n++) {
    const add = new Map();
    for (const [k, y] of h) for (const [di, dj] of round) {
      const [i, j] = at(k), m = key(i + di, j + dj); if (h.has(m)) continue;
      const c = add.get(m) ?? [0, 0]; c[0] += y; c[1]++; add.set(m, c);
    }
    for (const [k, [y, c]] of add) h.set(k, y / c);
  }
  const id = new Map([...h.keys()].map((k, n) => [k, n])), P = [], I = [];
  for (const [k, y] of h) {
    const [i, j] = at(k), [b, c, d] = [key(i + 1, j), key(i, j + 1), key(i + 1, j + 1)].map(q => id.get(q)), a = id.get(k);
    P.push(x0 + i * cell, y - sink, z0 + j * cell);
    if (b !== undefined && c !== undefined && d !== undefined) I.push(a, c, b, b, c, d);
  }
  return { P: new Float32Array(P), I: new Uint32Array(I) };
}

/** Only the vertices in use, with normals weighted by triangle area. */
export function finish(P, I) {
  const remap = new Map(), p = [];
  const index = Uint32Array.from(I, i => {
    let j = remap.get(i);
    if (j === undefined) { remap.set(i, j = p.length / 3); p.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); }
    return j;
  });
  const n = new Float32Array(p.length);
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
    const [ux, uy, uz, vx, vy, vz] = [0, 1, 2].map(k => p[b + k] - p[a + k]).concat([0, 1, 2].map(k => p[c + k] - p[a + k]));
    for (const k of [a, b, c]) { n[k] += uy * vz - uz * vy; n[k + 1] += uz * vx - ux * vz; n[k + 2] += ux * vy - uy * vx; }
  }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; for (let k = 0; k < 3; k++) n[i + k] /= l; }
  return { p: new Float32Array(p), n, index };
}
