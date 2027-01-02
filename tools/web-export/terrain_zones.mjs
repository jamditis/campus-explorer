// Height error zones for the lite profile's terrain (terrain_lite.mjs), pure and tested (tests/terrain_zones.test.mjs).
// ZONES, nearest the walking paths first: within `reach` metres of a path the terrain may move by at most `err`
// metres from the full ground. Each pass simplifies the mesh the last one left, so its own allowance is `passErr`, the
// step from the zone before; the steps add up to `err`. UNVERIFIED, by eye at eye level on a phone: 5 cm where the walker looks down at the ground beside a path,
// 15 cm across the lawns and woods, 40 cm where no path comes within 60 m (the far woods and the land past campus).
export const ZONES = [{ err: 0.05, reach: 8 }, { err: 0.15, reach: 60 }, { err: 0.4, reach: Infinity }];
/** Metres past a zone's reach that a looser pass still locks, so the triangles beside the zone keep its vertices. */
export const MARGIN = 3;
/** The error the pass for ZONES[z] may add to what the earlier passes left. */
export const passErr = (z, zones = ZONES) => zones[z].err - (z ? zones[z - 1].err : 0);
const CELL = 2; // metres per cell of the distance raster
const CHAMFER = Math.sqrt(4 - 2 * Math.SQRT2); // the most the transform's steps (1 and sqrt 2 cells) overstate a distance

/**
 * Per vertex of `P` (x, y, z flat): `of`, its zone (index into ZONES), and `lockedIn(i, pass)`, whether the pass for
 * ZONES[pass] must leave vertex i where it is (it lies in a stricter zone, or within MARGIN of one).
 * `pts`: path points, x and z flat, about a metre apart. Distance is to the nearest point, on a CELL m raster
 * (an eight-neighbour distance transform), taken down to a bound that is never more than the true distance, so a
 * zone never ends before its reach: the transform reads up to CHAMFER times long (a direction between the axis and
 * the diagonal), and snapping the vertex and the path point to their cells moves each by up to CELL / sqrt 2.
 */
export function liteZones(P, pts, zones = ZONES, margin = MARGIN) {
  const n = P.length / 3;
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  for (let i = 0; i < n; i++) { const x = P[i * 3], z = P[i * 3 + 2]; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  // the raster reaches as far past the terrain as any lock does, so every path point that can set a zone or a lock
  // is in it at its own cell (a farther one leaves the vertex in the loosest zone either way)
  const out = Math.max(...zones.map(z => z.reach).filter(Number.isFinite)) + margin + CELL * 2;
  x0 -= out; z0 -= out; x1 += out; z1 += out;
  const W = Math.ceil((x1 - x0) / CELL) + 1, H = Math.ceil((z1 - z0) / CELL) + 1;
  const D = new Float32Array(W * H).fill(Infinity);
  for (let i = 0; i < pts.length; i += 2) {
    const cx = Math.round((pts[i] - x0) / CELL), cz = Math.round((pts[i + 1] - z0) / CELL);
    if (cx >= 0 && cz >= 0 && cx < W && cz < H) D[cz * W + cx] = 0;
  }
  const a = CELL, b = CELL * Math.SQRT2, at = (x, z) => D[z * W + x];
  for (let z = 0; z < H; z++) for (let x = 0; x < W; x++) {
    let d = at(x, z);
    if (x > 0) d = Math.min(d, at(x - 1, z) + a);
    if (z > 0) { d = Math.min(d, at(x, z - 1) + a); if (x > 0) d = Math.min(d, at(x - 1, z - 1) + b); if (x < W - 1) d = Math.min(d, at(x + 1, z - 1) + b); }
    D[z * W + x] = d;
  }
  for (let z = H - 1; z >= 0; z--) for (let x = W - 1; x >= 0; x--) {
    let d = at(x, z);
    if (x < W - 1) d = Math.min(d, at(x + 1, z) + a);
    if (z < H - 1) { d = Math.min(d, at(x, z + 1) + a); if (x < W - 1) d = Math.min(d, at(x + 1, z + 1) + b); if (x > 0) d = Math.min(d, at(x - 1, z + 1) + b); }
    D[z * W + x] = d;
  }
  const dist = new Float32Array(n), of = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    dist[i] = Math.max(0, D[Math.round((P[i * 3 + 2] - z0) / CELL) * W + Math.round((P[i * 3] - x0) / CELL)] / CHAMFER - CELL * Math.SQRT2);
    let k = 0; while (k < zones.length - 1 && !(dist[i] < zones[k].reach)) k++;
    of[i] = k;
  }
  return { of, dist, lockedIn: (i, pass) => pass > 0 && dist[i] < zones[pass - 1].reach + margin };
}

const SHORT = 0.5, SLIM = 0.035; // metres (choices: UNVERIFIED)
/** Of the triangles `I` over points P (x, y, z in one row, y up) those that are at least SHORT long or SLIM wide, and every upright one: what lies and is smaller closes a crack that a phone shows as a speck. */
export function worthIt(P, I) {
  const out = [], at = i => [P[3 * i], P[3 * i + 1], P[3 * i + 2]], far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]].map(at), sides = [far(a, b), far(b, c), far(c, a)], long = Math.max(...sides), s = (sides[0] + sides[1] + sides[2]) / 2;
    const area = Math.sqrt(Math.max(0, s * (s - sides[0]) * (s - sides[1]) * (s - sides[2])));
    const flat = Math.abs((b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])) / 2; // its size seen from above
    if (long >= SHORT || 2 * area / (long || 1) >= SLIM || flat < area / 2) out.push(I[t], I[t + 1], I[t + 2]);
  }
  return out;
}
