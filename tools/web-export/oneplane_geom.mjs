// Pure. Places where two faces lie in one plane over each other (oneplane.mjs).
const CELL = 4, HIDES = 0.6, MOST = 20000; // metres: a cell of the search, how near a face over a place hides it; cells of a triangle that is the far country's

/** What of the convex polygon `poly` lies in the triangle `t` (anticlockwise), both lists of [u, v]. */
export function clip(poly, t) {
  let out = poly;
  for (let i = 0; i < 3 && out.length; i++) {
    const [ax, ay] = t[i], [bx, by] = t[(i + 1) % 3], side = p => (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax), next = [];
    for (let k = 0; k < out.length; k++) {
      const p = out[k], q = out[(k + 1) % out.length], a = side(p), b = side(q);
      if (a >= 0) next.push(p);
      if ((a > 0 && b < 0) || (a < 0 && b > 0)) next.push([p[0] + (q[0] - p[0]) * a / (a - b), p[1] + (q[1] - p[1]) * a / (a - b)]);
    }
    out = next;
  }
  return out;
}
export const areaOf = p => { let s = 0; for (let i = 0; i < p.length; i++) { const [a, b] = p[i], [c, d] = p[(i + 1) % p.length]; s += a * d - c * b; } return s / 2; };

/**
 * Calls `each(i, j, area, off, at, normal)` for every two triangles of `P` (nine numbers each) that show another look, look the same way and lie
 * over each other no more than `gap` apart, in every cell of 4 m where they do: `off` metres that `j` stands over `i`. What a third face hides is left out.
 */
export function pairs(P, look, gap, each, { flat = 0.9998, whole = false } = {}) {
  const n = look.length, N = new Float64Array(n * 3), cells = new Map();
  for (let i = 0; i < n; i++) {
    const o = i * 9, ux = P[o + 3] - P[o], uy = P[o + 4] - P[o + 1], uz = P[o + 5] - P[o + 2], vx = P[o + 6] - P[o], vy = P[o + 7] - P[o + 1], vz = P[o + 8] - P[o + 2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z); if (l < 1e-4) continue; // under half a square centimetre
    N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l;
    // `gap` more on each side: the other face of a pair can lie just past the border of a cell
    const lo = [0, 1, 2].map(k => Math.floor((Math.min(P[o + k], P[o + 3 + k], P[o + 6 + k]) - gap) / CELL)), hi = [0, 1, 2].map(k => Math.floor((Math.max(P[o + k], P[o + 3 + k], P[o + 6 + k]) + gap) / CELL));
    if ((hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2] + 1) > MOST) continue;
    for (let a = lo[0]; a <= hi[0]; a++) for (let b = lo[1]; b <= hi[1]; b++) for (let c = lo[2]; c <= hi[2]; c++) {
      const m = [(a + 0.5) * CELL, (b + 0.5) * CELL, (c + 0.5) * CELL], d = (P[o] - m[0]) * N[i * 3] + (P[o + 1] - m[1]) * N[i * 3 + 1] + (P[o + 2] - m[2]) * N[i * 3 + 2];
      if (Math.abs(d) > CELL * 0.87) continue; // its plane misses the cell
      const key = `${a},${b},${c}`; let list = cells.get(key); if (!list) cells.set(key, list = []); list.push([i, d]);
    }
  }
  for (const [key, list] of cells) {
    if (list.length < 2) continue;
    const box = key.split(',').map(Number), m = box.map(v => (v + 0.5) * CELL); list.sort((p, q) => p[1] - q[1]);
    for (let s = 0; s < list.length; s++) for (let t = s + 1; t < list.length && list[t][1] - list[s][1] <= gap + 0.05; t++) {
      const [i, di] = list[s], j = list[t][0]; if (look[i] === look[j]) continue;
      const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2]; if (nx * N[j * 3] + ny * N[j * 3 + 1] + nz * N[j * 3 + 2] < flat) continue;
      // axes in the plane of the first
      const f = Math.abs(nz) > 0.7 ? [1, 0, 0] : [0, 0, 1], U = [f[1] * nz - f[2] * ny, f[2] * nx - f[0] * nz, f[0] * ny - f[1] * nx], l = Math.hypot(...U); U.forEach((v, k) => { U[k] = v / l; });
      const V = [ny * U[2] - nz * U[1], nz * U[0] - nx * U[2], nx * U[1] - ny * U[0]];
      const flatten = q => [0, 3, 6].map(e => { const x = P[q * 9 + e] - m[0], y = P[q * 9 + e + 1] - m[1], z = P[q * 9 + e + 2] - m[2]; return [x * U[0] + y * U[1] + z * U[2], x * V[0] + y * V[1] + z * V[2]]; });
      const both = clip(flatten(i), flatten(j)), area = both.length > 2 ? areaOf(both) : 0; if (area < 1e-4) continue;
      const c = [0, 1].map(k => both.reduce((r, p) => r + p[k], 0) / both.length), at = [0, 1, 2].map(k => m[k] + U[k] * c[0] + V[k] * c[1] + [nx, ny, nz][k] * di);
      if (at.some((v, k) => Math.floor(v / CELL) !== box[k])) continue; // told by the cell that holds its middle
      const over = q => (at[0] - P[q * 9]) * N[q * 3] + (at[1] - P[q * 9 + 1]) * N[q * 3 + 1] + (at[2] - P[q * 9 + 2]) * N[q * 3 + 2], off = over(i) - over(j);
      if (Math.abs(off) > gap || (!whole && hidden(P, N, list, at, [nx, ny, nz], gap))) continue;
      each(i, j, area, off, at, [nx, ny, nz], key);
    }
  }
}

/** The places as a list: [{ area, at, normal, a, b }], one for each pair of looks in a cell, `a` and `b` the looks. */
export function overlaps(P, look, { gap = 0.004 } = {}) {
  const found = new Map();
  pairs(P, look, gap, (i, j, area, off, at, normal, cell) => {
    const [a, b] = look[i] < look[j] ? [look[i], look[j]] : [look[j], look[i]], k = `${cell}|${a},${b}|${normal.map(v => Math.round(v * 4))}`, was = found.get(k);
    if (!was) found.set(k, { area, at, normal, a, b, most: area }); else { was.area += area; if (area > was.most) { was.most = area; was.at = at; } }
  });
  return [...found.values()];
}

/** Whether a face of the cell lies over the spot, before the eye of who looks at it straight on. */
function hidden(P, N, list, at, n, gap) {
  for (const [i] of list) {
    const o = i * 9, dot = n[0] * N[i * 3] + n[1] * N[i * 3 + 1] + n[2] * N[i * 3 + 2]; if (Math.abs(dot) < 0.05) continue;
    const t = ((P[o] - at[0]) * N[i * 3] + (P[o + 1] - at[1]) * N[i * 3 + 1] + (P[o + 2] - at[2]) * N[i * 3 + 2]) / dot; if (t <= gap || t > HIDES) continue;
    const q = [at[0] + n[0] * t, at[1] + n[1] * t, at[2] + n[2] * t]; let sign = 0, inside = true;
    for (let e = 0; e < 3 && inside; e++) {
      const a = o + e * 3, b = o + ((e + 1) % 3) * 3, ex = P[b] - P[a], ey = P[b + 1] - P[a + 1], ez = P[b + 2] - P[a + 2], wx = q[0] - P[a], wy = q[1] - P[a + 1], wz = q[2] - P[a + 2];
      const s = (ey * wz - ez * wy) * N[i * 3] + (ez * wx - ex * wz) * N[i * 3 + 1] + (ex * wy - ey * wx) * N[i * 3 + 2];
      if (sign && s * sign < 0) inside = false; if (s) sign ||= s;
    }
    if (inside) return true;
  }
  return false;
}
