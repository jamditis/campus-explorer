// Pure maths for viewer/nav.js: progress along a route, its turns, and the direction arrow.
// Points are [x, z] in viewer metres (+x east, -z grid north), or [x, z, y] indoors (y: the floor's height).
// A segment between two indoor points on different floors is a hop: a stair or lift ride, not walked. No imports.

const DEG = 180 / Math.PI;
const MERGE_M = 6;     // bends closer together than this count as one turn
const TURN_DEG = 30;   // a smaller change of direction is not a turn

/** Grid bearing of the step from a to b, degrees clockwise from -z. */
export function bearing(ax, az, bx, bz) {
  const d = Math.atan2(bx - ax, -(bz - az)) * DEG;
  return d < 0 ? d + 360 : d;
}
const turnOf = (b0, b1) => { const d = ((b1 - b0) % 360 + 540) % 360 - 180; return d; }; // + is a right turn

/** Is segment i (pts[i] to pts[i + 1]) a hop between floors? */
export function isHop(pts, i) {
  const a = pts[i], b = pts[i + 1];
  return !!a && !!b && Number.isFinite(a[2]) && Number.isFinite(b[2]) && Math.abs(a[2] - b[2]) > 1;
}

/** { pts, at: cumulative metres at each point, length } */
export function polyline(points) {
  const at = [0];
  for (let i = 1; i < points.length; i++) at.push(at[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
  return { pts: points, at, length: at[at.length - 1] ?? 0 };
}

/**
 * Where (x, z) is along the line: { s (metres from the start), off (metres from the line), seg }.
 * Only segments from `from` - 1 that start within `ahead` metres of `s` (the last progress) are searched,
 * so GPS noise near a later, parallel stretch of the route does not skip the walker ahead, and a route
 * that doubles back does not jump back. With the walker's height `y`, indoor segments on another floor and
 * hops are left out, so floors that lie over each other do not mix.
 */
export function progress(line, x, z, from = 0, s = 0, ahead = 40, y = null) {
  let best = { s, off: Infinity, seg: from };
  for (let i = Math.max(0, from - 1); i < line.pts.length - 1 && line.at[i] <= s + ahead; i++) {
    if (isHop(line.pts, i)) continue;
    if (Number.isFinite(y) && Number.isFinite(line.pts[i][2]) && Number.isFinite(line.pts[i + 1][2]) && Math.abs(line.pts[i][2] - y) > 2.5) continue;
    const [ax, az] = line.pts[i], [bx, bz] = line.pts[i + 1];
    const dx = bx - ax, dz = bz - az, len2 = dx * dx + dz * dz;
    const t = len2 > 0 ? Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / len2)) : 0;
    const off = Math.hypot(x - ax - t * dx, z - az - t * dz);
    if (off < best.off - 1e-9) best = { s: line.at[i] + t * Math.sqrt(len2), off, seg: i };
  }
  return best;
}

/** The point `s` metres along the line, clamped to its ends. */
export function pointAt(line, s) {
  const { pts, at } = line;
  if (s <= 0 || pts.length < 2) return pts[0];
  for (let i = 1; i < pts.length; i++) {
    if (at[i] >= s) {
      const t = (s - at[i - 1]) / ((at[i] - at[i - 1]) || 1);
      return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
    }
  }
  return pts[pts.length - 1];
}

/**
 * The turns along the line: [{ s, angle }] where angle is the change of direction in degrees (+ right).
 * Bends the same way within MERGE_M of each other add up into one turn at their middle; under TURN_DEG is no turn.
 * No turn is told at either end of a hop (the stair or lift sets the way the walker faces).
 */
export function turns(line) {
  const { pts, at } = line, out = [];
  const bends = [];
  for (let i = 1; i < pts.length - 1; i++) {
    if (isHop(pts, i - 1) || isHop(pts, i)) continue;
    const b0 = bearing(pts[i - 1][0], pts[i - 1][1], pts[i][0], pts[i][1]);
    const b1 = bearing(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]);
    bends.push({ s: at[i], angle: turnOf(b0, b1) });
  }
  for (let i = 0; i < bends.length;) {
    let j = i, sum = bends[i].angle;
    // a bend in the same direction close by is part of the same turn; one the other way is a turn of its own
    while (j + 1 < bends.length && bends[j + 1].s - bends[j].s < MERGE_M && Math.sign(bends[j + 1].angle) === Math.sign(sum)) sum += bends[++j].angle;
    if (Math.abs(sum) >= TURN_DEG) out.push({ s: (bends[i].s + bends[j].s) / 2, angle: sum });
    i = j + 1;
  }
  return out;
}

/** Words for a turn angle: 'Slight right', 'Turn left', 'Sharp right' and so on. */
export function turnWords(angle) {
  const side = angle > 0 ? 'right' : 'left', a = Math.abs(angle);
  return a < 50 ? `Slight ${side}` : a < 130 ? `Turn ${side}` : `Sharp ${side}`;
}

/**
 * The next thing to tell the walker at `s` metres along: { text, inM, angle } for the next turn or event
 * (`events`: [{ s, text, done }], such as going in or taking the stairs; one not done yet and no more than a
 * metre behind counts, and wins over a turn at the same place), or the arrival when nothing is left.
 * `goal` is the place name.
 */
export function nextStep(line, list, s, goal, events = []) {
  const t = list.find(x => x.s > s + 1);
  const e = events.find(x => !x.done && x.s > s - 1);
  if (e && (!t || e.s <= t.s + 3)) return { text: e.text, inM: Math.max(0, e.s - s), angle: 0, event: e };
  if (t) return { text: turnWords(t.angle), inM: t.s - s, angle: t.angle };
  return { text: `Arrive at ${goal}`, inM: Math.max(0, line.length - s), angle: 0 };
}

/** Rounded distance for the HUD: 5 m steps under 100 m, 10 m steps under 1 km, then km. */
export function roundDistance(m) {
  if (m < 100) return `${Math.max(5, Math.round(m / 5) * 5)} m`;
  if (m < 1000) return `${Math.round(m / 10) * 10} m`;
  return `${(m / 1000).toFixed(1)} km`;
}

/**
 * Arriving at a building outdoors (within the arrival reach of the route's end at (ex, ez)): the point to turn and face
 * (null for no turn) and the line under "You have arrived". `building`: the place's centre [x, z].
 * - a mapped entrance (OSM's, or a door the model has): face it, "The entrance is ahead, about N m" (within 3 m, at it:
 *   no turn, "Entrance nearby");
 * - a guessed one (a path point near the building, build_paths.py; it may lie well off the door): face the building,
 *   "Entrance nearby (approximate)", no direction or distance;
 * - no entrance (the nearest path point): face the building, "No entrance is mapped here".
 * `turn` false (Follow me's compass holds the view): no turn, and nothing said to be "ahead".
 */
export function arrival(x, z, ex, ez, { building = null, entrance = true, mapped = true, turn = true } = {}) {
  const d = Math.hypot(ex - x, ez - z), look = p => (turn && p ? p : null);
  if (!entrance) return { face: look(building), note: 'No entrance is mapped here' };
  if (!mapped) return { face: look(building), note: 'Entrance nearby (approximate)' };
  if (d < 3) return { face: null, note: 'Entrance nearby' };
  const far = roundDistance(d);
  return turn ? { face: [ex, ez], note: `The entrance is ahead, about ${far}` } : { face: null, note: `The entrance is about ${far} away` };
}

/** Angle in degrees to turn the HUD arrow: the target's bearing from the walker against the view's bearing (+ clockwise). */
export function arrowAngle(x, z, tx, tz, viewBearing) {
  return turnOf(viewBearing, bearing(x, z, tx, tz));
}
