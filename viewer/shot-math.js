// The maths of a planned camera move: a spline walked by its length, an eased speed, a lens. Pure, no imports: the film
// (cinema-math.js) and the teaser (tools/teaser/path.mjs) share it, and look.js, world.js, precip.js and trains.js take
// zoomOf from here. A shot is plain data (film-shots.js).
const DEG = Math.PI / 180;
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp01 = t => Math.min(1, Math.max(0, t));
export const sub = (a, b) => a.map((v, i) => v - b[i]);
export const len = a => Math.hypot(...a);

/** Centripetal Catmull-Rom point between p1 and p2 (0 <= t <= 1), with neighbours p0 and p3. */
export function catmull(p0, p1, p2, p3, t) {
  const k = (a, b) => Math.max(1e-6, Math.sqrt(len(sub(b, a))));
  const t0 = 0, t1 = t0 + k(p0, p1), t2 = t1 + k(p1, p2), t3 = t2 + k(p2, p3);
  const u = lerp(t1, t2, t);
  return p1.map((_, i) => {
    const a1 = ((t1 - u) * p0[i] + (u - t0) * p1[i]) / (t1 - t0);
    const a2 = ((t2 - u) * p1[i] + (u - t1) * p2[i]) / (t2 - t1);
    const a3 = ((t3 - u) * p2[i] + (u - t2) * p3[i]) / (t3 - t2);
    const b1 = ((t2 - u) * a1 + (u - t0) * a2) / (t2 - t0);
    const b2 = ((t3 - u) * a2 + (u - t1) * a3) / (t3 - t1);
    return ((t2 - u) * b1 + (u - t1) * b2) / (t2 - t1);
  });
}

/**
 * A spline through `points` (arrays of equal length). The end points get mirrored neighbours, so the
 * curve leaves the first point heading for the second. `at(s)` takes s in [0, 1] as a fraction of the
 * curve's LENGTH, so an eased s gives an eased speed whatever the spacing of the points.
 */
export function spline(points, samples = 64) {
  if (points.length === 1) return { length: 0, at: () => [...points[0]] };
  const n = points.length;
  const P = i => (i < 0 ? points[0].map((v, k) => 2 * v - points[1][k])
    : i >= n ? points[n - 1].map((v, k) => 2 * v - points[n - 2][k]) : points[i]);
  const raw = u => { // u in [0, n - 1]
    const i = Math.min(n - 2, Math.floor(u));
    return catmull(P(i - 1), P(i), P(i + 1), P(i + 2), u - i);
  };
  const m = samples * (n - 1), table = [0];
  let prev = raw(0);
  for (let j = 1; j <= m; j++) { const q = raw((j / m) * (n - 1)); table.push(table[j - 1] + len(sub(q, prev))); prev = q; }
  const total = table[m];
  return {
    length: total,
    at(s) {
      const want = clamp01(s) * total;
      let lo = 0, hi = m;
      while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (table[mid] < want) lo = mid; else hi = mid; }
      const f = table[hi] > table[lo] ? (want - table[lo]) / (table[hi] - table[lo]) : 0;
      return raw(((lo + f) / m) * (n - 1));
    },
  };
}

/** The lens of orbit mode, degrees (app.js FOV): what "as large as usual" means in the viewer. */
export const BASE_FOV = 50;
/** Speed at a move's start and end, as shares of its mean speed: a move never stands still under a cross-fade. */
export const ENDS = [0.6, 0.3];

const built = new WeakMap(); // a shot's keys -> its spline: building one takes 64 samples a key, and the film asks every frame
export function splineOf(points) {
  let s = built.get(points);
  if (!s) built.set(points, s = spline(points));
  return s;
}

/** Share of the way at time t (0 to 1), leaving at `v0` and arriving at `v1` times the mean speed. Never runs back for v0, v1 in 0..3. */
export function travel(t, v0 = ENDS[0], v1 = ENDS[1]) {
  const x = clamp01(t);
  return (x ** 3 - 2 * x * x + x) * v0 + (3 * x * x - 2 * x ** 3) + (x ** 3 - x * x) * v1;
}

/** How much larger a lens of `fov` degrees shows things than the 50 degree one; 1 for a wider lens. */
export const zoomOf = fov => Math.max(1, Math.tan(BASE_FOV / 2 * DEG) / Math.tan(fov / 2 * DEG));

/**
 * How large to draw the lit windows of the skyline through a lens of `fov` degrees on a picture `height` pixels high, 1 for
 * their size through the usual lens (0.0007 rad wide, look.js). Smaller through a longer lens, as a tower has more of them
 * than a wide view can show, but 2.2 pixels wide at least: a window smaller than that greys its tower and shows no light.
 */
export const grainOf = (fov, height) => Math.min(1, 2.2 * 2 * Math.tan(fov / 2 * DEG) / height / 0.0007);

/**
 * How far ahead of the eye (m) a box of falling rain or snow `width` metres wide has its middle: 0 up to 50 degrees. A long
 * lens sees a narrow cone, and few drops of a box round the eye fall in it; moved ahead, about as many show as usual.
 */
export const fallAhead = (fov, width) => width / 2 * (1 - 1 / zoomOf(fov));

/** The vertical lens for a screen of `aspect`, from one made for 16:9: a narrower screen gets part of the lost width back, at most 72 degrees. */
export function lensFor(fov, aspect) {
  const k = Math.min(1.9, Math.max(1, Math.sqrt(16 / 9 / aspect)));
  return k === 1 ? fov : Math.min(72, 2 * Math.atan(Math.tan(fov / 2 * DEG) * k) / DEG);
}

/**
 * The camera of a library shot `t` seconds into it: { position, target, fov, near }. `still` (reduced motion): the one pose
 * that stands for the shot, `shot.still` of the way through. A shot with `hold` instead of `fov` keeps that many
 * metres at the look point as tall as half the frame, whatever the distance (a dolly zoom).
 */
export function shotPose(shot, t, still = false) {
  const k = travel(still ? shot.still ?? 0.5 : t / shot.seconds, ...(shot.ends ?? ENDS));
  const position = splineOf(shot.pos).at(k), target = splineOf(shot.look).at(k);
  return { position, target, fov: shot.hold ? 2 * Math.atan(shot.hold / len(sub(target, position))) / DEG : shot.fov, near: shot.near ?? 0.3 };
}

/** Draw one display frame in this many, for a display whose frames come every `ms` milliseconds: about 60 a second at most. */
export const frameSkip = ms => Math.min(4, Math.max(1, Math.floor(16.7 / ms + 0.1)));
/** The display's frame time from gaps between frames: the middle one, so that one late callback does not count. */
export const frameTime = gaps => [...gaps].sort((a, b) => a - b)[gaps.length >> 1];
