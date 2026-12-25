// Whether points lie near a surface of triangles: land_levels.mjs measures each level with it. Pure, no dependencies.

/** Squared distance from a point to the segment that goes from there + (ax, ay, az) by (dx, dy, dz). */
function toSegment(ax, ay, az, dx, dy, dz) {
  const long = dx * dx + dy * dy + dz * dz, k = long ? Math.min(1, Math.max(0, -(ax * dx + ay * dy + az * dz) / long)) : 0;
  return (ax + k * dx) ** 2 + (ay + k * dy) ** 2 + (az + k * dz) ** 2;
}

/**
 * Squared distance from the point x, y, z to the triangle of the corners number a, b, c of `P`: to its plane when the foot
 * lies inside it, else to its nearest side.
 */
export function toTriangle(x, y, z, P, a, b, c) {
  const ax = P[a * 3] - x, ay = P[a * 3 + 1] - y, az = P[a * 3 + 2] - z;
  const ux = P[b * 3] - x - ax, uy = P[b * 3 + 1] - y - ay, uz = P[b * 3 + 2] - z - az;
  const vx = P[c * 3] - x - ax, vy = P[c * 3 + 1] - y - ay, vz = P[c * 3 + 2] - z - az;
  const uu = ux * ux + uy * uy + uz * uz, uv = ux * vx + uy * vy + uz * vz, vv = vx * vx + vy * vy + vz * vz;
  const au = -(ax * ux + ay * uy + az * uz), av = -(ax * vx + ay * vy + az * vz), area = uu * vv - uv * uv;
  const s = (vv * au - uv * av) / area, t = (uu * av - uv * au) / area; // the foot is a + s u + t v; without an area these are no numbers
  if (s >= 0 && t >= 0 && s + t <= 1) return (ax + s * ux + t * vx) ** 2 + (ay + s * uy + t * vy) ** 2 + (az + s * uz + t * vz) ** 2;
  return Math.min(toSegment(ax, ay, az, ux, uy, uz), toSegment(ax, ay, az, vx, vy, vz), toSegment(ax + ux, ay + uy, az + uz, vx - ux, vy - uy, vz - uz));
}

/**
 * A test for points (x, y, z): whether one lies within `reach` of the triangles `index` over the corners `P`, three
 * numbers each. The triangles are sorted into squares of the plan, so a point is measured only against those beside it.
 */
export function nearTo(P, index, reach) {
  const low = [Infinity, Infinity], high = [-Infinity, -Infinity];
  for (const i of index) for (const k of [0, 1]) {
    const v = P[i * 3 + 2 * k]; low[k] = Math.min(low[k], v); high[k] = Math.max(high[k], v);
  }
  const long = Math.max(0, high[0] - low[0], high[1] - low[1]), side = Math.max(2 * reach, long / Math.sqrt(index.length / 3)) || 1;
  const wide = Math.ceil((long + 2 * reach) / side) + 2, squares = new Map();
  const column = x => Math.floor((x - low[0] + reach) / side), row = z => Math.floor((z - low[1] + reach) / side);
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
    const x0 = column(Math.min(P[a], P[b], P[c]) - reach), x1 = column(Math.max(P[a], P[b], P[c]) + reach);
    const z0 = row(Math.min(P[a + 2], P[b + 2], P[c + 2]) - reach), z1 = row(Math.max(P[a + 2], P[b + 2], P[c + 2]) + reach);
    for (let i = x0; i <= x1; i++) for (let j = z0; j <= z1; j++) {
      const here = squares.get(i * wide + j); if (here) here.push(t); else squares.set(i * wide + j, [t]);
    }
  }
  let last = 0; // the triangle that the point before lay near: often the next one does too
  return (x, y, z) => {
    const close = t => toTriangle(x, y, z, P, index[t], index[t + 1], index[t + 2]) <= reach * reach;
    if (last < index.length && close(last)) return true;
    const i = column(x), j = row(z); if (i < 0 || j < 0 || i >= wide || j >= wide) return false;
    for (const t of squares.get(i * wide + j) ?? []) if (close(t)) { last = t; return true; }
    return false;
  };
}
