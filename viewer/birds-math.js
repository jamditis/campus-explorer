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

/** The middle of the ball after `t` seconds: a round of `r` metres about `at` ([x, y, z]), smaller by `k`, never the same height twice. */
export function ballAt(out, t, at, r, k = 1) {
  const a = t * 0.62 + at[0];
  out[0] = at[0] + r * Math.sin(a); out[1] = at[1] + k * (1.6 * Math.sin(t * 0.47) + 0.9 * Math.sin(t * 1.13)); out[2] = at[2] + r * 0.8 * Math.sin(a * 1.31 + 1);
  return out;
}

const _c = [0, 0, 0];
/**
 * Where bird `i` is `t` seconds after the hawk came: from `a` into the ball about `at`, round with it, and at the end to `b`. The ball is tight at first, then
 * it draws out and closes again, and each bird follows a little later than the one before it, so the turns run through the flock as waves.
 */
export function flockAt(out, i, t, a, b, { at, r, k = 1 }) {
  const wait = own(i, 1) * 1.1, close = smooth(Math.min(1, Math.max(0, (t - wait) / CLOSE_S))), go = smooth(Math.min(1, Math.max(0, (t - (BALL_S - GO) - own(i, 6) * 1.6) / (GO - 1.6))));
  const u = own(i, 3) * 2 - 1, turn = own(i, 4) * 2 * Math.PI + t * 0.5, far = Math.cbrt(own(i, 5)), flat = Math.sqrt(1 - u * u);
  const late = Math.max(0, t - 0.55 * (1 + u * far) - own(i, 7) * 0.15); ballAt(_c, late, at, r, k);
  const open = k * (2.6 + 1.5 * Math.sin(Math.max(0, t - 5) * 0.55) ** 2 * Math.min(1, t / 9)), fx = Math.cos(late * 0.45), fz = Math.sin(late * 0.45); // the long way of the flock turns slowly
  const long = far * u * open * 1.45, wide = far * flat * Math.cos(turn) * open, tall = far * flat * Math.sin(turn) * open * 0.72 + 0.25 * k * Math.sin(t * 3 + i);
  const x = _c[0] + fx * long - fz * wide, y = _c[1] + tall, z = _c[2] + fz * long + fx * wide;
  const rise = Math.sin(Math.PI * close) * 1.5;
  out[0] = mix(mix(a[0], x, close), b[0], go); out[1] = mix(mix(a[1], y, close) + rise, b[1], go); out[2] = mix(mix(a[2], z, close), b[2], go);
  return t > wait && go < 1;
}

/** How far before the visitor the ball can hang (m), and how steep they look up at it. */
const FARS = [8, 11, 15, 21], STEEP = [0.17, 0.22, 0.27], ON = 4; // ON: metres that the glide still goes
/**
 * The place in the air for the ball before `eye`, who looks along `ahead` (a unit vector): { at, r, k }, its middle, the round it flies and its size. A ball 21 m off
 * has its full size, a nearer one is as much smaller. It goes where the fewest `crowns` ({ c, s }: middle and half-size) are before it or round it: before a tree, not behind it.
 */
export function openSky(from, ahead, crowns) {
  const eye = { x: from.x + ON * ahead.x, y: from.y, z: from.z + ON * ahead.z };
  let best = null, least = Infinity;
  for (const far of FARS) for (const aside of [-0.4, -0.2, 0, 0.2, 0.4]) for (const steep of STEEP) {
    const k = Math.max(0.5, far / 21), r = 3 * k, cos = Math.cos(aside), sin = Math.sin(aside), dx = far * (ahead.x * cos - ahead.z * sin), dz = far * (ahead.z * cos + ahead.x * sin), y = far * steep;
    let cost = 0.4 * (21 - far) + 12 * Math.abs(aside) + 20 * Math.abs(steep - 0.22);
    for (const u of [-0.7, 0, 0.7]) for (const v of [-0.5, 0, 0.5]) { // nine looks at it: how much of each goes through leaves
      const tx = dx - dz / far * u * (r + 2 * k), tz = dz + dx / far * u * (r + 2 * k), ty = y + v * 3 * k;
      for (const { c, s } of crowns) {
        const a = (tx / s.x) ** 2 + (ty / s.y) ** 2 + (tz / s.z) ** 2, ex = (eye.x - c.x) / s.x, ey = (eye.y - c.y) / s.y, ez = (eye.z - c.z) / s.z, b = ex * tx / s.x + ey * ty / s.y + ez * tz / s.z, q = b * b - a * (ex * ex + ey * ey + ez * ez - 1);
        if (q > 0 && (-b + Math.sqrt(q)) / a > 0 && (-b - Math.sqrt(q)) / a < 1) cost += 4;
      }
    }
    if (cost < least) { least = cost; best = { at: [eye.x + dx, eye.y + y, eye.z + dz], r, k }; }
  }
  return best;
}
