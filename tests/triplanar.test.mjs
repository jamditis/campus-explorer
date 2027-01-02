// The ground and wall shader reads its pictures from the sides that count (viewer/triplanar-math.js). The formula in
// JavaScript against the one that reads all three sides at every pixel, through the light, the tone curve and sRGB.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CUT, FADE, RELIEF_END, shares, reads, relief, TRIPLANAR_GLSL, RELIEF_GLSL } from '../viewer/triplanar-math.js';
import { acesFilmic, toSrgb } from '../viewer/haze-math.js';

const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** The shares of a slope of `deg` degrees whose fall line looks `az` degrees round from z. */
const slope = (deg, az = 0) => { const s = Math.sin(deg * Math.PI / 180), a = az * Math.PI / 180; return [s * Math.sin(a), Math.cos(deg * Math.PI / 180), s * Math.cos(a)]; };
const fourth = n => { const w = n.map(x => x ** 4), s = w[0] + w[1] + w[2]; return w.map(x => x / s); };
/** Every direction, three degrees apart. */
const sphere = []; for (let e = -90; e <= 90; e += 3) for (let a = 0; a < 360; a += 3) { const c = Math.cos(e * Math.PI / 180); sphere.push([c * Math.sin(a * Math.PI / 180), Math.sin(e * Math.PI / 180), c * Math.cos(a * Math.PI / 180)]); }

test('one side alone where it has 98 % of the weight, and never a jump on the way there', () => {
  assert.equal(CUT, 0.02);
  for (const n of [[0, 1, 0], slope(2), slope(5, 40), slope(20, 90), [1, 0, 0], unit([1, 0, 0.3])]) assert.equal(reads(shares(n)), 1, String(n));
  for (const n of [slope(25), slope(45), unit([1, 0, 1]), unit([1, 0, 0.5])]) assert.equal(reads(shares(n)), 2, String(n));
  for (const n of sphere) {
    const w = shares(n), all = fourth(n);
    assert.ok(Math.abs(w[0] + w[1] + w[2] - 1) < 1e-12);
    w.forEach((x, i) => { assert.equal(x > 0, all[i] > CUT + 1e-12); assert.ok(Math.abs(x - all[i]) <= 2 * CUT, `${n}: ${x} for ${all[i]}`); });
  }
  // over a slope of 0 to 90 degrees in steps of a tenth, no side's share moves by more than it does without the cut
  let most = 0, was = shares([0, 1, 0]);
  for (let d = 0.1; d <= 90; d += 0.1) { const w = shares(slope(d, 25)); most = Math.max(most, ...w.map((x, i) => Math.abs(x - was[i]))); was = w; }
  assert.ok(most < 0.004, String(most));
});

// A picture's readings, each side by itself: the normals lean up to 34 degrees and the colours differ by 30 % (the 95th
// percentile of grass_n.webp is 26 degrees). Single texels: on the screen their mean over a pixel counts, which is far less.
let seed = 1; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const lean = () => { const a = rnd() * 6.283, t = 0.6 * rnd(); return [Math.sin(t) * Math.cos(a), Math.sin(t) * Math.sin(a), Math.cos(t)]; };
const SUN = unit([0.45, 0.66, 0.6]);
/** 8-bit colour of a surface of albedo `c` and normal `n`: the sun, the sky above, the ground below, the viewer's tone. */
const shade = (c, n) => { const e = 2.9 * Math.max(0, dot(n, SUN)) + 0.55 + 0.35 * n[1]; return toSrgb(acesFilmic(c.map(x => x * e), 0.95)).map(x => 255 * x); };
/** The shader before: three reads of the relief at any distance, three of the colour, all weighed by the fourth power. */
const whole = (n, w, t, tex, fade) => { const b = relief(n, w, t); return { n: unit(n.map((x, i) => x + (b[i] - x) * fade)), c: 2.7 * dot(w, tex) }; };

test('the picture is the same to the eye as with every side read', () => {
  const albedo = [0.17, 0.2, 0.09]; const all = [];
  for (const n of sphere) for (const far of [0, 30, 60, 90, 119, 120, 121, 500]) {
    const t = [lean(), lean(), lean()], tex = [0, 1, 2].map(() => 0.37 * (0.7 + 0.6 * rnd())), fade = Math.max(0, Math.min(1, 1 - far / RELIEF_END));
    const a = whole(n, fourth(n), t, tex, fade), w = shares(n);
    // what is not read is given as NaN: a value that counts anywhere shows
    const r = fade > 0 ? relief(n, w, t.map((x, i) => (w[i] > 0 ? x : [NaN, NaN, NaN]))) : n, bn = fade > 0 ? unit(n.map((x, i) => x + (r[i] - x) * fade)) : n;
    const bc = 2.7 * w.reduce((s, x, i) => s + (x > 0 ? x * tex[i] : 0), 0);
    const p = shade(albedo.map(x => x * a.c), a.n), q = shade(albedo.map(x => x * bc), bn);
    for (let i = 0; i < 3; i++) { all.push(Math.abs(p[i] - q[i])); }
  }
  all.sort((a, b) => a - b); const at = share => all[Math.floor(share * (all.length - 1))], mean = all.reduce((a, b) => a + b) / all.length;
  assert.ok(at(1) < 8, `largest difference of single texels ${at(1)} of 255`); assert.ok(at(0.99) < 2, String(at(0.99))); assert.ok(mean < 0.25, String(mean));
});

test('level ground and straight walls are the same to the bit, and read once', () => {
  for (const n of [[0, 1, 0], [0, -1, 0], [1, 0, 0], [0, 0, -1]]) {
    const t = [lean(), lean(), lean()]; assert.deepEqual(shares(n), fourth(n)); assert.deepEqual(relief(n, shares(n), t), relief(n, fourth(n), t));
  }
});

test('the shader takes the pixel steps of the picture outside its branches', () => {
  // inside a branch that some of a pixel's neighbours skip, a texture() read has no known detail level
  for (const glsl of [TRIPLANAR_GLSL, RELIEF_GLSL]) {
    for (const [, body] of glsl.matchAll(/if \([^)]*(?:w\.|fade)[^)]*\)([^;]*;)/g)) assert.doesNotMatch(body, /texture2D|dFd/);
  }
  assert.equal(RELIEF_GLSL.match(/textureGrad/g).length, 3); assert.doesNotMatch(RELIEF_GLSL, /texture2D/);
  assert.equal(TRIPLANAR_GLSL.match(/texture2D/g).length, 1, 'one read on level ground');
  const look = readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8');
  assert.equal(look.match(/fade > 0\.0\)/g).length, 2, 'the relief of walls and of roofs'); assert.doesNotMatch(look, /texture2D\(tpNMap/);
  assert.match(FADE, new RegExp(`${RELIEF_END}`));
});
