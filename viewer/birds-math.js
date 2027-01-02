// Pure. How the starlings of the Green fly (viewer/green-birds.js): a short hop over the lawn when somebody runs at them, and the ball that a whole flock makes when a hawk comes.
// Starlings do close up before a hawk (Goodenough and others 2017, https://pmc.ncbi.nlm.nih.gov/articles/PMC5476259). Speeds and shapes are for the eye, UNVERIFIED.

/** The flock that was counted in Bloomfield in 1903, and the next March (viewer/facts.json `starlings-fifteen`). */
export const FEW = 15, MANY = 200;
/** Seconds: a flight over the lawn; the ball in the sky, of which the last GO the birds leave; and how long they take to close up. */
export const HOP_S = 4.2, BALL_S = 40, GO = 14, CLOSE_S = 2.8;

const smooth = k => k * k * (3 - 2 * k), mix = (a, b, k) => a + (b - a) * k;
/** A number from 0 to 1 that belongs to bird `i`, another for each `n`: the same each time. */
export const own = (i, n) => { const v = Math.sin(i * 127.1 + n * 311.7) * 43758.5453; return v - Math.floor(v); };

/** Where bird `i` is `t` seconds after it was put up, on its way from `a` to `b` ([x, y, z] each), into `out`. */
export function hopAt(out, i, t, a, b) {
  const wait = own(i, 1) * 0.45, k = Math.min(1, Math.max(0, (t - wait) / (HOP_S - 0.6 - own(i, 2) * 0.5))), e = smooth(k), up = Math.sin(Math.PI * Math.min(1, k * 1.02)) ** 0.8;
  const dx = b[0] - a[0], dz = b[2] - a[2], aside = Math.sin(Math.PI * k) * 0.22 + (own(i, 3) - 0.5) * 0.08 * Math.sin(Math.PI * k); // the flock swings out, each bird a little its own way
  out[0] = a[0] + dx * e - dz * aside; out[1] = mix(a[1], b[1], e) + up * (3.6 + own(i, 4) * 1.6); out[2] = a[2] + dz * e + dx * aside;
  return k > 0 && k < 1;
}

/** The middle of the ball after `t` seconds: a round of `r` metres about `at` ([x, y, z]), never the same height twice. */
export function ballAt(out, t, at, r) {
  const a = t * 0.62 + at[0];
  out[0] = at[0] + r * Math.sin(a); out[1] = at[1] + 2 * Math.sin(t * 0.47) + 1.1 * Math.sin(t * 1.13); out[2] = at[2] + r * 0.8 * Math.sin(a * 1.31 + 1);
  return out;
}

const _c = [0, 0, 0];
/**
 * Where bird `i` is `t` seconds after the hawk came: from `a` into the ball about `at`, round with it, and at the end to `b`. The ball is tight at first, then
 * it draws out and closes again, and each bird follows a little later than the one before it, so the turns run through the flock as waves.
 */
export function flockAt(out, i, t, a, b, { at, r }) {
  const wait = own(i, 1) * 1.1, close = smooth(Math.min(1, Math.max(0, (t - wait) / CLOSE_S))), go = smooth(Math.min(1, Math.max(0, (t - (BALL_S - GO) - own(i, 6) * 1.6) / (GO - 1.6))));
  const u = own(i, 3) * 2 - 1, turn = own(i, 4) * 2 * Math.PI + t * 0.5, far = Math.cbrt(own(i, 5)), flat = Math.sqrt(1 - u * u);
  const late = Math.max(0, t - 0.55 * (1 + u * far) - own(i, 7) * 0.15); ballAt(_c, late, at, r);
  const open = 2.6 + 1.5 * Math.sin(Math.max(0, t - 5) * 0.55) ** 2 * Math.min(1, t / 9), fx = Math.cos(late * 0.45), fz = Math.sin(late * 0.45); // the long way of the flock turns slowly
  const long = far * u * open * 1.7, wide = far * flat * Math.cos(turn) * open, tall = far * flat * Math.sin(turn) * open * 0.72 + 0.25 * Math.sin(t * 3 + i);
  const x = _c[0] + fx * long - fz * wide, y = _c[1] + tall, z = _c[2] + fz * long + fx * wide;
  const rise = Math.sin(Math.PI * close) * 1.5;
  out[0] = mix(mix(a[0], x, close), b[0], go); out[1] = mix(mix(a[1], y, close) + rise, b[1], go); out[2] = mix(mix(a[2], z, close), b[2], go);
  return t > wait && go < 1;
}

/**
 * The place in the air for the ball: of `places` ([x, y, z]) the one that `eye` sees best: 21 m off or so, before the visitor (`ahead`, a unit vector), not
 * steeper than they look up nor down among the houses, and with the fewest `crowns` ({ c, s }: middle and half-size) in it or before it.
 */
export function openSky(places, eye, ahead, crowns, r) {
  let best = null, least = Infinity;
  for (const p of places) {
    const dx = p[0] - eye.x, dz = p[2] - eye.z, far = Math.hypot(dx, dz) || 1, rise = (p[1] - eye.y) / far; let cost = 0.5 * Math.abs(far - 21) + 90 * Math.max(0, rise - 0.34) + 20 * Math.max(0, 0.28 - rise) + 60 * (1 - (dx * ahead.x + dz * ahead.z) / far);
    for (const { c, s } of crowns) {
      const wide = Math.max(s.x, s.z), low = c.y - s.y, high = c.y + s.y;
      if (Math.hypot(c.x - p[0], c.z - p[2]) < r + wide && p[1] + 3 > low && p[1] - 3 < high) cost += 6;
      const k = ((c.x - eye.x) * dx + (c.z - eye.z) * dz) / (far * far); if (k <= 0 || k >= 1) continue;
      const y = eye.y + k * (p[1] - eye.y); if (Math.hypot(eye.x + k * dx - c.x, eye.z + k * dz - c.z) < wide && y > low && y < high) cost += 9;
    }
    if (cost < least) { least = cost; best = p; }
  }
  return best;
}
