// The line that a person walks along a route: the graph's edges meet in jogs and hard corners, a walker goes straight over
// a crossing and round a corner in a curve. Made once for a route (asWalked in route-math.js); the ribbon, the small map and
// the words of the turns all read it. Pure: points are [x, z] in viewer metres.

export const STAIRS_M = 0.1; // the room to either side on stairs, which keep their corners
const STEP_M = 0.5;
const NEAR_M = 3; // a point may lie beside any leg this near along the route
const PASSES = 250, SETTLE = 30, PULL = 1.9; // the string is pulled this often, each point past the middle of its neighbours so that long runs come straight soon
const TAUT = 0.75; // the share of the room that the string takes: its curves go a little farther out
const ROUND_M = 2, ROUNDS = 2; // a corner is the mean of the line this far to either side, this often: no new bend comes from a mean
const OVER_M = 0.02; // a curve this far past the room is still in it
const KEEP_M = 0.03; // points nearer than this to a straight run go

/**
 * `points` of a route as a taut string, its corners round. `room`: [right, left] for each leg (one fewer than the points),
 * metres that the line may lie to either side of it. The ends stay.
 */
export function walkedLine(points, room) {
  const legs = room.map(([right, left], k) => {
    const [x, z] = points[k], dx = points[k + 1][0] - x, dz = points[k + 1][1] - z, m = Math.hypot(dx, dz) || 1;
    return { x, z, dx: dx / m, dz: dz / m, m, right, left, stairs: right === STAIRS_M && left === STAIRS_M };
  });
  const xs = [], zs = [], by = []; // the route in steps, and the legs near each of them, its own first
  legs.forEach((leg, k) => {
    const n = Math.max(1, Math.ceil(leg.m / STEP_M));
    for (let i = 0; i < n; i++) {
      const s = leg.m * i / n, near = [leg];
      for (let j = k - 1, gone = s; j >= 0 && gone < NEAR_M; gone += legs[j--].m) near.push(legs[j]);
      for (let j = k + 1, gone = leg.m - s; j < legs.length && gone < NEAR_M; gone += legs[j++].m) near.push(legs[j]);
      xs.push(leg.x + leg.dx * s); zs.push(leg.z + leg.dz * s); by.push(near);
    }
  });
  xs.push(points.at(-1)[0]); zs.push(points.at(-1)[1]); by.push([]);
  const x = Float64Array.from(xs), z = Float64Array.from(zs), last = x.length - 1, to = [0, 0];
  // puts into `to` (px, pz), or the place nearest to it that lies in `share` of the room of a leg near step i; gives how far that is, squared
  const inRoom = (i, px, pz, share) => {
    let best = Infinity;
    for (const g of by[i]) {
      const dx = px - g.x, dz = pz - g.z, along = dx * g.dx + dz * g.dz, side = dz * g.dx - dx * g.dz;
      const a = Math.max(0, Math.min(g.m, along)), s = Math.max(-g.left * share, Math.min(g.right * share, side)), d = (a - along) ** 2 + (s - side) ** 2;
      if (d < best) { best = d; to[0] = d ? g.x + a * g.dx - s * g.dz : px; to[1] = d ? g.z + a * g.dz + s * g.dx : pz; if (!d) break; }
    }
    return best;
  };
  for (let n = 0; n < PASSES; n++) {
    const pull = n < PASSES - SETTLE ? PULL : 1;
    for (let i = 1; i < last; i++) {
      inRoom(i, x[i] + pull * ((x[i - 1] + x[i + 1]) / 2 - x[i]), z[i] + pull * ((z[i - 1] + z[i + 1]) / 2 - z[i]), TAUT);
      x[i] = to[0]; z[i] = to[1];
    }
  }
  // the corners as curves: each step the mean of its neighbours, fewer of them near an end and on stairs, and where the curve would leave the walk
  const wide = by.map((near, i) => (i === 0 || i === last || near[0].stairs ? 0 : Math.round(ROUND_M / STEP_M)));
  for (;;) {
    for (let i = 1; i <= last; i++) { wide[i] = Math.min(wide[i], wide[i - 1] + 1); wide[last - i] = Math.min(wide[last - i], wide[last - i + 1] + 1); }
    let line = Array.from(x, (v, i) => [v, z[i]]), out = false;
    for (let n = 0; n < ROUNDS; n++) line = line.map((_, i) => mean(line, i, wide[i]));
    for (let i = 1; i < last; i++) if (wide[i] && inRoom(i, ...line[i], 1) > OVER_M ** 2) { wide[i]--; out = true; }
    if (!out) return straight(line);
  }
}

/** The mean of the points from i - w to i + w. */
function mean(line, i, w) {
  let x = 0, z = 0;
  for (let j = i - w; j <= i + w; j++) { x += line[j][0]; z += line[j][1]; }
  return [x / (2 * w + 1), z / (2 * w + 1)];
}

/** The line without the points that lie on a straight run (Douglas and Peucker). */
function straight(line) {
  const keep = new Set([0, line.length - 1]), todo = [[0, line.length - 1]];
  while (todo.length) {
    const [a, b] = todo.pop(), [ax, az] = line[a], dx = line[b][0] - ax, dz = line[b][1] - az, l2 = dx * dx + dz * dz || 1;
    let worst = KEEP_M, cut = 0;
    for (let i = a + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((line[i][0] - ax) * dx + (line[i][1] - az) * dz) / l2)), d = Math.hypot(line[i][0] - ax - t * dx, line[i][1] - az - t * dz);
      if (d > worst) { worst = d; cut = i; }
    }
    if (cut) { keep.add(cut); todo.push([a, cut], [cut, b]); }
  }
  return line.filter((_, i) => keep.has(i));
}
