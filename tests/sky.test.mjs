import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { gmstDeg, equatorialToHorizon, altAz, moonPosition, starBrightness, starColor, starsShown, domeShape, twilight, broadDay, daySky, dayShare, withDay, seenHorizon, DAY_SKY_GLSL, nightShare, nightSky, NIGHT_SKY_GLSL, goldTint, GOLD_SKY_GLSL } from '../viewer/sky-math.js';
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

// read behind the towers in the photograph of 2019-11-13 (18:33, 400 mm), above and between them, taken back through the tone curve
const NIGHT_SEEN = [[1.06, [0.0126, 0.0278, 0.0733]], [0.69, [0.0208, 0.0372, 0.0871]], [0.19, [0.0414, 0.0504, 0.1017]]];
const LEFT = [0.0104, 0.0131, 0.0251]; // what stays of three's own sky at night (look.js)
const nightSeen = (up, bearing, moon = 0) => nightSky(Math.sin(up * Math.PI / 180), bearing, moon).map((v, i) => v + LEFT[i]);

test('in the golden hour the sky opposite the sun is cream over the horizon, as in the photograph of 2023-02-11, and only then', () => {
  const up = d => Math.sin(d * Math.PI / 180), three = [0.67, 0.65, 0.64]; // three's own sky there: one flat grey
  const seen = d => three.map((v, i) => v * goldTint(up(d), 0, up(6))[i]), warm = c => c[0] / c[2];
  assert.ok(warm(seen(0.7)) > 1.6, 'cream at the towers'); // 222, 200, 164 in the photograph
  assert.ok(warm(seen(2.1)) > 1.2 && warm(seen(2.1)) < warm(seen(0.7)), 'less so at 2 degrees');
  assert.ok(warm(seen(6)) < 1.1, 'pale from 6 degrees up');
  for (const el of [-3, 15, 40]) goldTint(up(0.7), 0, up(el)).forEach(v => assert.ok(Math.abs(v - 1) < 0.02, `sun at ${el}: ${v}`));
  assert.ok(goldTint(up(0.7), 1, up(6))[2] > goldTint(up(0.7), 0, up(6))[2], 'toward the sun the sky is orange of itself');
  const v3 = GOLD_SKY_GLSL.match(/vec3\(([-\d., ]+)\)/)[1].split(',').map(Number), at = goldTint(0, 0, up(3)); // the same numbers in the shader
  at.forEach((v, i) => near(v / at[1], (1 + v3[i]) / (1 + v3[1]), 1e-3));
});

test('from golden hour to dusk the sky opposite the sun only gets darker, and is bright at sunset', () => {
  // three's sky (vendor/addons/objects/Sky.js) with look.js's four numbers, `e` degrees up and 130 degrees from the sun
  const D = Math.PI / 180, T = 2.2, R = 2.2, MIE = 0.004, G = 0.82;
  const bR = [5.804542996261093e-6, 1.3562911419845635e-5, 3.0265902468824876e-5].map(v => v * R);
  const bM = [1.8399918514433978e14, 2.7798023919660528e14, 4.0790479543861094e14].map(v => 0.434 * 0.2 * T * 1e-17 * v * MIE);
  const three = (e, sun) => {
    const sy = Math.sin(sun * D), za = (90 - e) * D, inv = 1 / (Math.cos(za) + 0.15 * (93.885 - 90 + e) ** -1.253);
    const c = Math.sin(e * D) * sy + Math.cos(e * D) * Math.cos(sun * D) * Math.cos(130 * D), E = 1000 * Math.max(0, 1 - Math.exp(-(1.6110731556870734 - Math.acos(sy)) / 1.5));
    const r = 0.05968310365946075 * (1 + (c * 0.5 + 0.5) ** 2), m = 0.07957747154594767 * (1 - G * G) / (1 - 2 * G * c + G * G) ** 1.5, k = Math.min(1, (1 - sy) ** 5);
    return [0, 1, 2].map(i => {
      const F = Math.exp(-(bR[i] * 8400 + bM[i] * 1250) * inv), q = E * (bR[i] * r + bM[i] * m) / (bR[i] + bM[i]);
      return (((q * (1 - F)) ** 1.5 * (1 - k + k * Math.sqrt(q * F)) + 0.1 * F) * 0.04 + [0, 0.0003, 0.00075][i]) ** (1 / 2.4);
    });
  };
  const t = 0.5 + 0.5 * Math.cos(130 * D), light = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  const seen = (e, sun) => { // with the blue of the twilight, the part of it that counts there
    const w = twilight(sun), y = Math.sin(e * D), g = goldTint(y, t, Math.sin(sun * D)), blue = 1 + 0.9 * Math.exp(-y / 0.3) * (0.35 + 0.65 * t);
    return three(e, sun).map((v, i) => v * g[i] * (1 - w.grey) + w.blue * [0.024, 0.062, 0.172][i] * blue);
  };
  for (const e of [0.7, 2, 4.4]) {
    let last = light(seen(e, 8));
    for (let sun = 7.75; sun >= -4; sun -= 0.25) { const now = light(seen(e, sun)); assert.ok(now < 1.03 * last, `${e} degrees up, sun at ${sun}: ${last} to ${now}`); last = now; }
  }
  const dull = three(2, 0.25), bright = seen(2, 0.25);
  assert.ok(light(bright) > 1.7 * light(dull), 'at sunset nearly twice what three gives');
  assert.ok(bright[0] > bright[1] && bright[1] > bright[2], 'and orange, as in the photograph of 2020-02-17');
});

test('the night sky behind the towers is navy, with a pale band at their feet, as in the photograph', () => {
  for (const [up, seen] of NIGHT_SEEN) nightSeen(up, 124).forEach((v, i) => assert.ok(Math.abs(v - seen[i]) < 0.02, `${up} degrees up, ${'rgb'[i]}: ${v.toFixed(4)}, in the photograph ${seen[i]}`));
  const [, , foot] = NIGHT_SEEN.map(([up]) => nightSeen(up, 124)), high = nightSeen(3, 124);
  assert.ok(foot[0] > 2 * high[0] && foot[0] / foot[2] > 1.4 * high[0] / high[2], 'the band is brighter and warmer than the sky over it');
});

test('no part of the night sky over the first degrees is brown, and it darkens upward', () => {
  for (let b = 0; b < 360; b += 4) for (const moon of [0, 1]) {
    let last = Infinity;
    for (const up of [1, 2, 4, 8, 16, 32, 64, 90]) {
      const c = nightSeen(up, b, moon), l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
      assert.ok(c[2] > 1.25 * c[1] && c[1] > c[0], `bearing ${b}, ${up} up: ${c}`);
      assert.ok(l <= last, `bearing ${b}, ${up} up: brighter than below`); last = l;
    }
  }
});

test('blue dusk goes over into the navy night without a jump or a turn of colour', () => {
  let last = null;
  for (let el = -3; el >= -18; el -= 0.25) {
    const n = nightShare(el), blue = twilight(el).blue * 1.4, c = nightSky(0.05, 124, 0).map((v, i) => v * n + [0.024, 0.062, 0.172][i] * blue);
    assert.ok(c[2] > 1.7 * c[0], `sun at ${el}: ${c}`);
    if (last) c.forEach((v, i) => assert.ok(v < last[i] * 1.12 && v > last[i] * 0.88, `sun at ${el}, ${'rgb'[i]}: ${last[i]} to ${v}`));
    last = c;
  }
  assert.equal(nightShare(0), 0); assert.equal(nightShare(-12), 1);
});

test('the sky\'s shader draws nightSky with the same numbers', () => {
  const at = nightSky(0, 124, 0), v3 = [...NIGHT_SKY_GLSL.matchAll(/vec3\(([-\d., ]+)\)/g)].map(m => m[1].split(',').map(Number));
  assert.equal(v3.length, 3); // overhead, the dome, the band
  const t = domeShape(124); // at the horizon every fall-off is 1
  v3[0].forEach((v, i) => assert.ok(Math.abs(v + v3[1][i] * (0.55 + 1.9 * t) + v3[2][i] * t - at[i]) < 1e-3));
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
