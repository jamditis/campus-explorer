// Which small things in a room touch nothing? Pure (check_room_loose.mjs reads the files). No unit test yet.
// A mesh is split into pieces (triangles that share a corner). A piece of BIG metres or more across is held by
// itself: a wall, a floor, a desk. A smaller piece is held when it comes within TOL of a held one, from any side:
// what lies on a desk, hangs from a ceiling or is screwed to a wall. What is left over floats, and pieces that
// touch each other make one thing.

export const TOL = 0.02, BIG = 3;
const STEP = 0.015, CELL = 0.25, WIDE = 2, MAX_CELLS = 400, MAX_SPLIT = 220;

const find = (u, i) => { while (u[i] !== i) { u[i] = u[u[i]]; i = u[i]; } return i; };
const union = (u, a, b) => { a = find(u, a); b = find(u, b); if (a !== b) u[Math.max(a, b)] = Math.min(a, b); };

/** The pieces of one mesh: corners within 1 mm are one corner. pos: flat x, y, z; tris: flat corner indices. */
export function pieces(pos, tris) {
  const at = new Map(), weld = new Int32Array(pos.length / 3);
  for (let i = 0; i < weld.length; i++) {
    const k = `${Math.round(pos[i * 3] * 1000)},${Math.round(pos[i * 3 + 1] * 1000)},${Math.round(pos[i * 3 + 2] * 1000)}`;
    let w = at.get(k); if (w === undefined) at.set(k, (w = i)); weld[i] = w;
  }
  const u = Int32Array.from(weld, (_, i) => i);
  for (let t = 0; t < tris.length; t += 3) { union(u, weld[tris[t]], weld[tris[t + 1]]); union(u, weld[tris[t]], weld[tris[t + 2]]); }
  const out = new Map();
  for (let t = 0; t < tris.length; t += 3) {
    const r = find(u, weld[tris[t]]);
    let p = out.get(r); if (!p) out.set(r, (p = []));
    for (let k = 0; k < 3; k++) { const v = tris[t + k] * 3; p.push(pos[v], pos[v + 1], pos[v + 2]); }
  }
  return [...out.values()].map(p => Float64Array.from(p));
}

export function box(t) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < t.length; i++) { const k = i % 3; if (t[i] < lo[k]) lo[k] = t[i]; if (t[i] > hi[k]) hi[k] = t[i]; }
  return { lo, hi };
}
const span = ({ lo, hi }) => Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);

/** Squared distance from point p to the triangle at t[o .. o + 8] (Ericson, Real-Time Collision Detection 5.1.5). */
function dist2(px, py, pz, t, o) {
  const ax = t[o], ay = t[o + 1], az = t[o + 2];
  const abx = t[o + 3] - ax, aby = t[o + 4] - ay, abz = t[o + 5] - az, acx = t[o + 6] - ax, acy = t[o + 7] - ay, acz = t[o + 8] - az;
  const apx = px - ax, apy = py - ay, apz = pz - az;
  const sq = (v, w) => { const x = apx - v * abx - w * acx, y = apy - v * aby - w * acy, z = apz - v * abz - w * acz; return x * x + y * y + z * z; };
  const d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz;
  if (d1 <= 0 && d2 <= 0) return sq(0, 0);
  const bpx = apx - abx, bpy = apy - aby, bpz = apz - abz;
  const d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
  if (d3 >= 0 && d4 <= d3) return sq(1, 0);
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return sq(d1 / (d1 - d3), 0);
  const cpx = apx - acx, cpy = apy - acy, cpz = apz - acz;
  const d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
  if (d6 >= 0 && d5 <= d6) return sq(0, 1);
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return sq(0, d2 / (d2 - d6));
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / (d4 - d3 + d5 - d6); return sq(1 - w, w); }
  const den = 1 / (va + vb + vc);
  return sq(vb * den, vc * den);
}

/** parts: [{ name, pos, tris }] in metres. Returns the things that float: [{ lo, hi, names }]. */
export function floating(parts) {
  const all = [];
  for (const part of parts) for (const t of pieces(part.pos, part.tris)) { const b = box(t); all.push({ t, name: part.name, ...b, big: span(b) >= BIG }); }
  // triangles by cell; a wide one goes into a coarse grid, so that a floor does not fill thousands of cells
  const fine = new Map(), coarse = new Map();
  const cellsOf = (lo, hi, size) => [0, 1, 2].map(k => [Math.floor((lo[k] - TOL) / size), Math.floor((hi[k] + TOL) / size)]);
  all.forEach((p, i) => {
    for (let o = 0; o < p.t.length; o += 9) {
      const { lo, hi } = box(p.t.subarray(o, o + 9));
      let size = CELL, grid = fine, r = cellsOf(lo, hi, size);
      if (r.reduce((n, [a, b]) => n * (b - a + 1), 1) > MAX_CELLS) { size = WIDE; grid = coarse; r = cellsOf(lo, hi, size); }
      for (let x = r[0][0]; x <= r[0][1]; x++) for (let y = r[1][0]; y <= r[1][1]; y++) for (let z = r[2][0]; z <= r[2][1]; z++) {
        const k = `${x},${y},${z}`; let c = grid.get(k); if (!c) grid.set(k, (c = [])); c.push(i, o);
      }
    }
  });
  const HELD = all.length, u = Int32Array.from({ length: all.length + 1 }, (_, i) => i);
  // HELD is the highest index, and union keeps the lower root, so ask find(HELD) for the root of what is held
  all.forEach((p, i) => { if (p.big) union(u, i, HELD); });
  const held = i => find(u, i) === find(u, HELD);
  const near = (i, x, y, z) => {
    for (const [grid, size] of [[fine, CELL], [coarse, WIDE]]) {
      const c = grid.get(`${Math.floor(x / size)},${Math.floor(y / size)},${Math.floor(z / size)}`);
      if (!c) continue;
      for (let j = 0; j < c.length; j += 2) {
        const q = c[j]; if (q === i || find(u, q) === find(u, i)) continue;
        if (dist2(x, y, z, all[q].t, c[j + 1]) <= TOL * TOL) union(u, i, q);
      }
    }
  };
  all.forEach((p, i) => {
    if (p.big) return;
    const t = p.t;
    for (let o = 0; o < t.length && !held(i); o += 9) {
      const edge = Math.max(Math.hypot(t[o + 3] - t[o], t[o + 4] - t[o + 1], t[o + 5] - t[o + 2]), Math.hypot(t[o + 6] - t[o], t[o + 7] - t[o + 1], t[o + 8] - t[o + 2]), Math.hypot(t[o + 6] - t[o + 3], t[o + 7] - t[o + 4], t[o + 8] - t[o + 5]));
      const n = Math.max(1, Math.min(MAX_SPLIT, Math.ceil(edge / STEP)));
      for (let a = 0; a <= n; a++) for (let b = 0; b <= n - a; b++) {
        const v = a / n, w = b / n, s = 1 - v - w;
        near(i, s * t[o] + v * t[o + 3] + w * t[o + 6], s * t[o + 1] + v * t[o + 4] + w * t[o + 7], s * t[o + 2] + v * t[o + 5] + w * t[o + 8]);
      }
    }
  });
  const things = new Map();
  all.forEach((p, i) => {
    if (held(i)) return;
    const r = find(u, i);
    let g = things.get(r); if (!g) things.set(r, (g = { lo: [...p.lo], hi: [...p.hi], names: new Set(), parts: [] }));
    for (let k = 0; k < 3; k++) { g.lo[k] = Math.min(g.lo[k], p.lo[k]); g.hi[k] = Math.max(g.hi[k], p.hi[k]); }
    g.names.add(p.name);
    g.parts.push(i);
  });
  return [...things.values()].map(g => ({ lo: g.lo, hi: g.hi, names: [...g.names].sort(), gap: () => gapOf(all, g) }));
}

/** How far a floating thing is from the nearest other piece, looked for up to REACH: { gap, name } or null. */
function gapOf(all, g, REACH = 0.5) {
  const mine = new Set(g.parts);
  const near = all.filter((p, i) => !mine.has(i) && [0, 1, 2].every(k => p.lo[k] <= g.hi[k] + REACH && p.hi[k] >= g.lo[k] - REACH));
  let best = REACH * REACH, name = null;
  for (const i of g.parts) {
    const t = all[i].t, step = Math.max(9, Math.floor(t.length / 9 / 60) * 9); // 60 triangles of a piece tell enough
    for (let o = 0; o < t.length; o += step) {
      for (const [a, b] of [[0, 0], [1, 0], [0, 1], [0.5, 0], [0, 0.5], [0.5, 0.5], [0.33, 0.33]]) {
        const x = [0, 1, 2].map(k => (1 - a - b) * t[o + k] + a * t[o + 3 + k] + b * t[o + 6 + k]);
        for (const p of near) {
          if ([0, 1, 2].reduce((d, k) => d + Math.max(0, p.lo[k] - x[k], x[k] - p.hi[k]) ** 2, 0) >= best) continue;
          for (let q = 0; q < p.t.length; q += 9) { const d = dist2(...x, p.t, q); if (d < best) { best = d; name = p.name; } }
        }
      }
    }
  }
  return name === null ? null : { gap: Math.sqrt(best), name };
}
