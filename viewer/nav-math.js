// Pure maths for viewer/nav.js: progress along a route, its turns, and the direction arrow.
// Points are [x, z] in viewer metres (+x east, -z grid north), or [x, z, y] indoors (y: the floor's height).
// A segment between two indoor points on different floors is a hop: a stair or lift ride, not walked. No imports.

const DEG = 180 / Math.PI;
const MERGE_M = 6;     // bends closer together than this count as one turn
const TURN_DEG = 30;   // a smaller change of direction is not a turn
const FAINT_DEG = 5;   // a bend this small ends no turn, whichever way it goes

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
 * Bends the same way within MERGE_M of each other add up into one turn at their middle, and a faint bend between them counts
 * with them; under TURN_DEG is no turn.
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
    const joins = next => Math.sign(next) === Math.sign(sum) || Math.min(Math.abs(next), Math.abs(sum)) < FAINT_DEG;
    while (j + 1 < bends.length && bends[j + 1].s - bends[j].s < MERGE_M && joins(bends[j + 1].angle)) sum += bends[++j].angle;
    if (Math.abs(sum) >= TURN_DEG) { // (at the middle of the bends that are seen)
      const seen = bends.slice(i, j + 1).filter(b => Math.abs(b.angle) >= FAINT_DEG), at = seen.length ? seen : [bends[i], bends[j]];
      out.push({ s: (at[0].s + at.at(-1).s) / 2, angle: sum });
    }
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

/**
 * The next thing and the one after it: [{ text, inM, s, angle, event }], one or two (the arrival last). `at` names what
 * stands by a turn (its [x, z] on the line; see landmark), so the first turn reads "Turn right by Cole Hall".
 */
export function stepsAhead(line, list, s, goal, events = [], at = () => null) {
  const one = nextStep(line, list, s, goal, events), out = [{ ...one, s: s + one.inM }], first = out[0];
  if (first.angle) { const by = at(pointAt(line, first.s)); if (by) first.text += ` by ${by}`; }
  if (first.angle || first.event) {
    const on = first.s + 1.5; // past it, and past a turn told with it
    const two = nextStep(line, list.filter(t => t.s > on), on, goal, events.filter(e => e !== first.event && !e.done && e.s > on));
    if (two.angle || two.event) out.push({ ...two, s: on + two.inM });
  }
  return out;
}

/** Is `next` ({ text, s }: the words, metres along the route) the step told last? Two turns can have the same words. */
export const sameStep = (told, next) => !!told && told.text === next.text && Math.abs(told.s - next.s) < 2;

/**
 * What a turn at (x, z) is told by: the name of the building, landmark or field whose edge is nearest (`r` is a place's
 * radius), within `reach` metres; a parking lot only when nothing else is. Null when nothing stands there. `goal`, the
 * place walked to, and the building of a room are left out: "by Cole Hall" on the way to Cole Hall says nothing.
 */
export function landmark(places, x, z, goal = null, reach = 15) {
  let best = null, least = Infinity;
  for (const p of places) {
    if (p === goal || p.name === goal?.name || p.name === goal?.building || p.kind === 'room') continue;
    const gap = Math.max(0, Math.hypot(x - p.x, z - p.z) - (p.r || 10));
    if (gap > reach) continue;
    // inside two circles at once: the one whose middle is nearer for its size
    const k = gap + Math.hypot(x - p.x, z - p.z) / (p.r || 10) + (p.kind === 'parking' ? 100 : 0);
    if (k < least) { least = k; best = p; }
  }
  return best?.name ?? null;
}

/**
 * A walker off the route who meets a later part of it (a short cut over a lawn): where, as `progress` gives it, or null
 * when no later part lies within `within` metres. Never used with GPS, whose noise would skip a loop.
 */
export function rejoin(line, x, z, s, y = null, within = 4) {
  const p = progress(line, x, z, 0, 0, Infinity, y);
  return p.off <= within && p.s > s ? p : null;
}

/** `from` turned toward `to` (degrees) as a needle would in `dt` seconds: the short way round, quick, no overshoot. */
export function easeAngle(from, to, dt, rate = 12) {
  return from + turnOf(from, to) * (1 - Math.exp(-rate * Math.max(0, dt)));
}

/** The name and the distance stand this high over the marker's foot, and are 180 px wide at most (style.css `.nav-marker`). */
const MARKER_PX = 54;

/**
 * Where on the screen (w by h pixels) the marker of a point stands. (nx, ny): the point projected (-1 to 1, y up);
 * `behind`: it lies behind the camera. In view the marker stands on the point; else at the nearest side, `left` or `right`
 * pixels in, kept between `top` and `bottom` so that it stands under no card or button. { x, y, side: 0, -1 (left) or 1 (right) }.
 */
export function markerAt(nx, ny, behind, w, h, { left = 28, right = 28, top = 120, bottom = 180, boxes = [] } = {}) {
  const low = Math.max(h - bottom, h / 2);
  /** Its height at `x`, its words from `from` to `to`: under each box that they would lie on. */
  const clear = (y, from, to) => {
    y = Math.min(Math.max(y, Math.min(top, h / 2)), low);
    for (const b of boxes) if (from < b.right && to > b.left && y > b.top && y - MARKER_PX < b.bottom) y = b.bottom + MARKER_PX;
    return Math.min(y, low);
  };
  const x = (nx + 1) / 2 * w, y = (1 - ny) / 2 * h;
  if (!behind && x >= left && x <= w - right) return { x, y: clear(y, x - 90, x + 90), side: 0 };
  const side = (behind ? -nx : nx) < 0 ? -1 : 1, at = side < 0 ? left : w - right;
  return { x: at, y: clear(behind ? h * 0.45 : y, side < 0 ? at - 16 : at - 164, side < 0 ? at + 164 : at + 16), side };
}

/** Metres as a visitor reads a way: feet in steps of 10, of 50 from 500 on, and miles from 1000 feet on. */
export function roundDistance(m) {
  const ft = m / 0.3048, step = ft < 500 ? 10 : 50, round = Math.max(10, Math.round(ft / step) * step);
  return round < 1000 ? `${round} ft` : `${(m / 1609.344).toFixed(1)} mi`;
}

/**
 * Arriving at a building outdoors (within the arrival reach of the route's end at (ex, ez)): the point to turn and face
 * once (null for no turn) and the line under "You have arrived", which names the entrance but no direction or distance,
 * so it stays true as the visitor turns and walks on. `building`: the place's centre [x, z].
 * - a mapped entrance (OSM's, or a door the model has): face it (not within 3 m: already at it), "Entrance nearby";
 * - a guessed one (a path point near the building, build_paths.py; it may lie well off the door): face the building,
 *   no words: a guess is not told as a fact;
 * - no entrance (the nearest path point): face the building, no words.
 * `turn` false (Follow me's compass holds the view): no turn.
 */
export function arrival(x, z, ex, ez, { building = null, entrance = true, mapped = true, turn = true } = {}) {
  const face = !turn ? null : !entrance || !mapped ? building : Math.hypot(ex - x, ez - z) < 3 ? null : [ex, ez];
  return { face, note: entrance && mapped ? 'Entrance nearby' : '' };
}

/** Angle in degrees to turn the HUD arrow: the target's bearing from the walker against the view's bearing (+ clockwise). */
export function arrowAngle(x, z, tx, tz, viewBearing) {
  return turnOf(viewBearing, bearing(x, z, tx, tz));
}
