import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { gmstDeg, equatorialToHorizon, altAz, moonPosition, starBrightness, starColor, starsShown, domeShape, twilight, broadDay, daySky, dayShare, withDay, seenHorizon, DAY_SKY_GLSL } from '../viewer/sky-math.js';
import { acesFilmic, exposureAt } from '../viewer/haze-math.js';
import { sunPosition } from '../viewer/sun.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} vs ${b} (tol ${tol})`);
const angle = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
const MONTCLAIR = [40.8635, -74.1986];

test('sidereal time at J2000.0 and a day later', () => {
  near(gmstDeg(new Date(Date.UTC(2000, 0, 1, 12))), 280.46061837, 1e-6);
  // Meeus example 12.a: 1987 April 10, 0h UT -> 13h10m46.3668s = 197.693195 degrees
  near(gmstDeg(new Date(Date.UTC(1987, 3, 10))), 197.693195, 1e-4);
});

test('the turn to the horizon is a rotation', () => {
  const m = equatorialToHorizon(new Date(Date.UTC(2026, 10, 28, 3)), ...MONTCLAIR);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
    const dot = m[i * 3] * m[j * 3] + m[i * 3 + 1] * m[j * 3 + 1] + m[i * 3 + 2] * m[j * 3 + 2];
    near(dot, i === j ? 1 : 0, 1e-12, `rows ${i},${j}`);
  }
});

test('Polaris stands at the latitude, a little off due north', () => {
  for (const h of [0, 6, 13, 19]) {
    const p = altAz(37.954, 89.264, new Date(Date.UTC(2026, 10, 28, h)), ...MONTCLAIR);
    near(p.elevation, MONTCLAIR[0], 0.8, `hour ${h}`);
    assert.ok(angle(p.azimuth, 0) < 1.1, `azimuth ${p.azimuth}`);
  }
});

test('Sirius culminates due south at 90 - lat + dec', () => {
  // find the highest point over one day, minute by minute
  let best = { elevation: -90 };
  const t0 = Date.UTC(2026, 0, 15);
  for (let k = 0; k < 1440; k++) {
    const p = altAz(101.287, -16.716, new Date(t0 + k * 60000), ...MONTCLAIR);
    if (p.elevation > best.elevation) best = p;
  }
  near(best.elevation, 90 - MONTCLAIR[0] - 16.716, 0.05);
  assert.ok(angle(best.azimuth, 180) < 0.5, `azimuth ${best.azimuth}`);
});

test('the moon covers the sun at the 8 April 2024 total eclipse (Dallas, 18:42 UT)', () => {
  const at = new Date(Date.UTC(2024, 3, 8, 18, 42)), place = [32.78, -96.8];
  const m = moonPosition(at, ...place), s = sunPosition(at, ...place);
  near(m.elevation, s.elevation, 0.6, 'elevation');
  assert.ok(angle(m.azimuth, s.azimuth) < 0.8, `azimuth ${m.azimuth} vs ${s.azimuth}`);
  assert.ok(m.fraction < 0.01, `fraction ${m.fraction}`);
});

test('the lit fraction runs from new to full', () => {
  near(moonPosition(new Date(Date.UTC(2024, 3, 23, 23, 49)), ...MONTCLAIR).fraction, 1, 0.01, 'full 23 April 2024');
  near(moonPosition(new Date(Date.UTC(2024, 3, 15, 19, 13)), ...MONTCLAIR).fraction, 0.5, 0.04, 'first quarter 15 April 2024');
});

test('star brightness and colour', () => {
  assert.equal(starBrightness(-1.5), 1);
  near(starBrightness(1), Math.pow(10, -0.4 * 2.5) ** 0.5, 1e-12);
  assert.ok(starBrightness(4.5) > 0.05 && starBrightness(4.5) < starBrightness(3));
  const blue = starColor(-0.3), red = starColor(1.6), sun = starColor(0.65);
  assert.ok(blue[2] >= blue[0] && red[0] > red[2], 'hot stars blue, cool stars red');
  for (const c of [blue, red, sun]) for (const x of c) assert.ok(x >= 0.55 && x <= 1);
});

test('stars.json: brightest first, every field in range', () => {
  const doc = JSON.parse(readFileSync(new URL('../viewer/stars.json', import.meta.url)));
  assert.deepEqual(doc.fields, ['ra_deg', 'dec_deg', 'vmag', 'b_v']);
  assert.ok(doc.stars.length > 800);
  let last = -Infinity;
  for (const [ra, dec, v] of doc.stars) {
    assert.ok(ra >= 0 && ra < 360 && dec >= -90 && dec <= 90 && v < doc.limit && v >= last);
    last = v;
  }
  assert.deepEqual(doc.stars[0].slice(0, 3), [101.287, -16.716, -1.46]); // Sirius
});

test('stars fade in from civil dusk to nautical dusk', () => {
  assert.equal(starsShown(10), 0);
  assert.equal(starsShown(-4), 0);
  assert.equal(starsShown(-12), 1);
  assert.equal(starsShown(-40), 1);
  near(starsShown(-8), 0.5, 1e-12);
});

test('the light dome has two peaks, Manhattan and Newark, with a dip between', () => {
  const at = b => domeShape(b);
  near(at(124), 1, 0.01);
  for (const b of [118, 130]) assert.ok(at(b) < at(124), `Manhattan peak at ${b}`);
  for (const b of [160, 176]) assert.ok(at(b) < at(168), `Newark peak at ${b}`);
  assert.ok(at(146) < at(168) && at(168) < at(124), 'a dip between, Newark weaker');
  assert.ok(at(300) === 0 && at(20) < 0.05, 'little or none away from the cities');
});

test('twilight takes over where the sun leaves the sky, and only fades from there', () => {
  for (const el of [1.5, 5, 40, -13, -30]) assert.ok(Object.values(twilight(el)).every(v => v === 0), `none by day and none in the night, ${el} degrees`);
  assert.ok(twilight(-3).blue > 1 && twilight(-3).band > 1, 'full 3 degrees down, where three\'s own sky is black');
  for (let el = -3.5; el > -13; el -= 0.5) for (const k of ['blue', 'band', 'rose']) assert.ok(twilight(el - 0.5)[k] <= twilight(el)[k], `${k} at ${el - 0.5}`);
});

test('the clear sky of broad day has the brightness and the blue that photographs of the campus have', () => {
  // screen colours at the day's exposure, away from the sun: linear luminance, red over green, blue over green
  const at = (el, c = 0) => {
    const d = acesFilmic(daySky(Math.sin(el * Math.PI / 180), c), exposureAt(50));
    return [0.2126 * d[0] + 0.7152 * d[1] + 0.0722 * d[2], d[0] / d[1], d[2] / d[1]];
  };
  for (const [el, lum, rg, bg] of [[0.5, [0.37, 0.51], [0.6, 0.76], [1.2, 1.45]], [5, [0.35, 0.45], [0.5, 0.65], [1.4, 1.65]], [15, [0.26, 0.33], [0.3, 0.45], [1.75, 2.05]], [40, [0.15, 0.25], [0.15, 0.35], [2.1, 2.7]], [75, [0.13, 0.25], [0.1, 0.32], [2.1, 2.7]]]) {
    [lum, rg, bg].forEach(([a, b], i) => { const v = at(el)[i]; assert.ok(v >= a && v <= b, `${['luminance', 'red', 'blue'][i]} at ${el} degrees: ${v.toFixed(3)}, not ${a} to ${b}`); });
  }
  let last = 1; for (let el = 0; el <= 90; el += 5) { const v = at(el)[0]; assert.ok(v < last, `darker upward at ${el}`); last = v; }
  assert.ok(at(10, 0.8)[0] > 1.3 * at(10, 0)[0] && at(10, 0.8)[1] > at(10, 0)[1], 'brighter and paler toward the sun');
});

test('the sky of broad day stays out of golden hour, dusk and the glow round the sun', () => {
  const sun = el => Math.sin(el * Math.PI / 180);
  for (const el of [-20, -3, 0, 6.8]) assert.equal(dayShare(sun(el), -0.5), 0, `none with the sun at ${el} degrees`);
  for (const el of [24, 50, 72]) assert.equal(dayShare(sun(el), 0), 1, `all of it with the sun at ${el} degrees`);
  assert.equal(dayShare(sun(50), 1), 0, 'the sun keeps its own glow');
  assert.ok(dayShare(sun(50), Math.cos(25 * Math.PI / 180)) > 0.95, 'and only a few degrees round it');
  let last = 0; for (let el = 6; el < 26; el += 1) { const k = broadDay(sun(el)); assert.ok(k >= last, `grows with the sun at ${el}`); last = k; }
  const raw = [2, 2, 2];
  assert.deepEqual(withDay(raw, 0.02, 0, sun(5)), raw);
  withDay(raw, 0.02, 0, sun(50)).forEach((v, i) => near(v, daySky(0.02, 0)[i], 1e-12));
});

test('a horizon that the GPU could not read back is a failure at every height of the sun', () => {
  const sun = el => Math.sin(el * Math.PI / 180), zeros = () => [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (const el of [-20, 5, 10, 24, 50, 90]) assert.equal(seenHorizon(zeros(), sun(el)), null, `the sun at ${el} degrees`);
  const night = [[0, 0, 0], [0, 0, 1e-5], [0, 0, 0]];
  assert.deepEqual(seenHorizon(night, sun(-20)), night, 'a dark night is no failure');
  const raw = [[3, 3, 3], [2, 2, 2], [1, 1, 1]], [toward, square, away] = seenHorizon(raw, sun(40)), y = sun(1), c = a => y * sun(40) + Math.cos(Math.PI / 180) * Math.cos(40 * Math.PI / 180) * a;
  [[toward, 1], [square, 0], [away, -1]].forEach(([v, a], i) => withDay(raw[i], y, c(a), sun(40)).forEach((x, k) => near(v[k], x, 1e-9, 'broad day over the raw sky, one degree up')));
});

test('the sky\'s shader draws daySky with the same numbers', () => {
  // the text as JavaScript: vectors as arrays, one line of vector sums by hand
  const v3 = [...DAY_SKY_GLSL.matchAll(/vec3\(([-\d., ]+)\)/g)].map(m => m[1].split(',').map(Number));
  const [base, low, mid, glow, W] = v3, num = re => Number(DAY_SKY_GLSL.match(re)[1]);
  const blue = num(/v\.b \+= ([\d.]+)/), s0 = num(/return v \* \(([\d.]+)/), s1 = num(/\+ ([\d.]+) \* c \* c\)/), sunPow = num(/max\(c, 0\.0\), ([\d.]+)\)/);
  for (const [y, c] of [[0, 0], [0.1, -0.8], [0.5, 0.6], [1, 0.9]]) {
    const v = base.map((b, i) => b + low[i] * Math.exp(-y / 0.1) + mid[i] * Math.exp(-y / 0.5)); v[2] += blue * Math.exp(-2 * y * y);
    const l = v.reduce((s, x, i) => s + x * W[i], 0), out = v.map((x, i) => x * (s0 + s1 * c * c) + glow[i] * l * Math.exp(-3 * Math.acos(c)));
    out.forEach((x, i) => near(x, daySky(y, c)[i], 1e-3, `${y} ${c}`));
  }
  near(1 - 0.95 ** sunPow, dayShare(1, 0.95), 1e-12);
});
