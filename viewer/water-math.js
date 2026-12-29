// The water's waves (viewer/water.js), pure: one square of wind waves made from a spectrum, the layers that run over each other
// from it, and how often a still view of water is drawn again. Tested in tests/water-math.test.mjs.
const TAU = 2 * Math.PI;

/** The colour of deep water (linear): it gives little light of its own, a dark teal on the 2020 aerial. The detail levels carry it too (level_look.mjs). */
export const TONE = [0.012, 0.03, 0.03];
/** Corners of the square of waves along a side, and how many standard deviations of slope its 8 bits reach to each side. */
export const N = 256, REACH = 4;

/** A repeatable stream of numbers from 0 to 1 (mulberry32). */
function dice(seed) {
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** The inverse Fourier transform of the rows of a square of n x n complex numbers, in place; n is a power of two. */
function rows(re, im, n) {
  const c = new Float64Array(n / 2), s = new Float64Array(n / 2); for (let k = 0; k < n / 2; k++) { c[k] = Math.cos(TAU * k / n); s[k] = Math.sin(TAU * k / n); }
  for (let at = 0; at < n * n; at += n) {
    for (let i = 1, j = 0; i < n; i++) {
      let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit;
      if (i < j) { const p = at + i, q = at + j, a = re[p], b = im[p]; re[p] = re[q]; im[p] = im[q]; re[q] = a; im[q] = b; }
    }
    for (let len = 2, half = 1; len <= n; half = len, len *= 2) for (let i = at; i < at + n; i += len) for (let k = 0, w = 0; k < half; k++, w += n / len) {
      const p = i + k, q = p + half, x = re[q] * c[w] - im[q] * s[w], y = re[q] * s[w] + im[q] * c[w];
      re[q] = re[p] - x; im[q] = im[p] - y; re[p] += x; im[p] += y;
    }
  }
}
/** Rows and columns of a square change places. */
function turn(a, n) { for (let j = 1; j < n; j++) for (let i = 0; i < j; i++) { const p = j * n + i, q = i * n + j, t = a[p]; a[p] = a[q]; a[q] = t; } }
function inverse2(re, im, n) { for (let k = 0; k < 2; k++) { rows(re, im, n); turn(re, n); turn(im, n); } }

/**
 * Two real fields a, b of n x n from one transform of a + ib: `wave(kx, ky, random)` gives the two parts of the height's amplitude for a wave
 * number, `slopes` whether the fields are the height's slopes along x and y (else a is the height). They come back with mean 0 and deviation 1.
 */
function fields(n, seed, wave, slopes) {
  const roll = dice(seed), re = new Float64Array(n * n), im = new Float64Array(n * n), num = i => (i < n / 2 ? i : i - n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const kx = num(i), ky = num(j); if (Math.abs(kx) === n / 2 || Math.abs(ky) === n / 2 || !(ky > 0 || (ky === 0 && kx > 0))) continue; // the other half follows: the height is real
    const [p, q] = wave(kx, ky, roll), o = j * n + i, m = ((n - j) % n) * n + (n - i) % n;
    if (!slopes) { re[o] = p; im[o] = q; re[m] = p; im[m] = -q; continue; }
    // a = i kx h, b = i ky h, packed as a + ib = (i kx - ky) h; at the opposite wave number h is the conjugate and both k change sign
    re[o] = -ky * p - kx * q; im[o] = kx * p - ky * q; re[m] = ky * p - kx * q; im[m] = -kx * p - ky * q;
  }
  inverse2(re, im, n);
  return [re, im].map(a => { let d = 0; for (const v of a) d += v * v; d = Math.sqrt(d / a.length) || 1; for (let i = 0; i < a.length; i++) a[i] /= d; return a; });
}

/**
 * One square of wind waves that repeats without a seam, as RGBA bytes: red and green its slopes along the wind and across it (0.5 is level,
 * REACH deviations to each side), blue the soft patches in which gusts touch the water. The waves have the same share of slope in every octave,
 * as wind waves have (heights fall with the fourth power of the wave number), from a fifth of the square down to a few texels, most of them with the wind.
 */
export function wavePicture(n = N) {
  const peak = 5, top = n / 2 / 1.4;
  const [sx, sy] = fields(n, 7, (kx, ky, roll) => {
    const kk = kx * kx + ky * ky, a = Math.sqrt(Math.exp(-peak * peak / kk - (kk / (top * top)) ** 2) * (0.12 + 0.88 * kx * kx / kk)) / kk, t = TAU * roll(), r = Math.sqrt(-2 * Math.log(1 - roll()));
    return [a * r * Math.cos(t), a * r * Math.sin(t)];
  }, true);
  const [gust] = fields(n, 11, (kx, ky, roll) => { const k = Math.sqrt(kx * kx + ky * ky / 2.56), a = k > 9 ? 0 : 1 / (1 + k), t = TAU * roll(); return [a * Math.cos(t), a * Math.sin(t)]; }, false);
  const out = new Uint8Array(4 * n * n), byte = v => Math.round(255 * Math.min(1, Math.max(0, v)));
  for (let i = 0; i < n * n; i++) { out[4 * i] = byte(0.5 + sx[i] / (2 * REACH)); out[4 * i + 1] = byte(0.5 + sy[i] / (2 * REACH)); out[4 * i + 2] = byte(0.5 + gust[i] / 6); out[4 * i + 3] = 255; }
  return out;
}

/**
 * The layers of waves: the square laid so many metres wide, turned so far from the wind (radians), running at so many metres a second (that of
 * its main waves in deep water), with this share of the slope. No two sides have a common measure, so nobody sees the square repeat.
 */
export const LAYERS = [
  { side: 23.7, turn: 0.31, speed: 1.75, share: 0.52 },
  { side: 9.1, turn: -0.43, speed: 1.1, share: 0.56 },
  { side: 3.3, turn: 0.74, speed: 0.62, share: 0.48 },
  { side: 61.3, turn: -0.12, speed: 2.7, share: 0.42 },
];
export const GUST = { side: 340, speed: 1.6 };

/** The deviation of a small lake's slope in a wind of `speed` metres a second (Cox and Munk 1954 for the open sea, a quarter of its growth here: the shore is near). */
export const slopeIn = speed => Math.sqrt(0.0007 + 0.0013 * Math.min(18, Math.max(0, speed)));

/** Where a layer's square lies after `t` seconds, the wind blowing along (x, z) = `way`: [cos, sin] of its turn over its side, and its shift (0 to 1). */
export function layAt({ side, turn = 0, speed }, way, t) {
  const a = Math.atan2(way[1], way[0]) + turn; return [Math.cos(a) / side, Math.sin(a) / side, -((speed * t / side) % 1), (0.37 * side) % 1];
}

/** Pictures a second for a still view in which a metre of the nearest water is `px` pixels wide: none where a wave is less than two pixels. */
export const waterRate = (px, lite) => (px < 2 ? 0 : lite ? 15 : 24);
