import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  metresPerPixel, niceScale, formatScale, formatElevation, mapExtent, worldToMap, mapToWorld,
  northOffset, northYaw, horizontalFov, headingLabel, heldBy, addsToMap, mapGap, toPicture, mapSpan, centredExtent,
} from '../viewer/hud-math.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b} (tol ${tol})`);

test('metres per pixel follows the view frustum', () => {
  // 90° fov: the visible height at distance d is 2d
  near(metresPerPixel(100, 90, 800), 0.25, 1e-12, '90° fov');
  near(metresPerPixel(500, 50, 800), (2 * 500 * Math.tan(25 * Math.PI / 180)) / 800, 1e-12, '50° fov');
});

test('nice scale picks 1, 2 or 5 × 10^n and keeps the bar in range when it can', () => {
  for (let mpp = 0.002; mpp < 200; mpp *= 1.07) {
    const { metres, px } = niceScale(mpp);
    const lead = metres / 10 ** Math.floor(Math.log10(metres) + 1e-9);
    assert.ok([1, 2, 5].some(m => Math.abs(lead - m) < 1e-6), `round length ${metres}`);
    near(px, metres / mpp, 1e-6, 'px matches metres');
    // 1-2-5 steps can be 2.5× apart, so the 60-140 band is not always reachable; never far off it
    assert.ok(px >= 55 && px <= 150, `px ${px} for mpp ${mpp}`);
  }
  assert.deepEqual(niceScale(0.5), { metres: 50, px: 100 });
  assert.deepEqual(niceScale(0), { metres: 0, px: 0 });
});

test('labels', () => {
  assert.equal(formatScale(50), '50 m · 164 ft');
  assert.equal(formatScale(2), '2 m · 6.6 ft');
  assert.equal(formatScale(2000), '2 km · 1.24 mi');
  assert.equal(formatElevation(132.43), '132.4 m · 434 ft NAVD88'); assert.equal(formatElevation(132.43, true), 'about 132 m · 434 ft NAVD88');
  assert.equal(headingLabel(225, 'SW'), 'SW 225°');
  assert.equal(headingLabel(359.7, 'N'), 'N 0°');
});

test('map extent is a padded square and pixels round-trip', () => {
  const ext = mapExtent(-400, -300, 400, 100);
  near(ext.size, 840, 1e-9, 'size');
  near(ext.x0 + ext.size / 2, 0, 1e-9, 'centre x');
  near(ext.z0 + ext.size / 2, -100, 1e-9, 'centre z');
  const { u, v } = worldToMap(-400, -520, ext, 512);
  near(u, (20 / 840) * 512, 1e-9, 'west edge');
  near(v, 0, 1e-9, 'north edge is the top');
  const w = mapToWorld(123, 456, ext, 512), back = worldToMap(w.x, w.z, ext, 512);
  near(back.u, 123, 1e-9, 'u'); near(back.v, 456, 1e-9, 'v');
});

test('north-facing offsets look at true north', () => {
  const conv = 0.198;
  const { dx, dz } = northOffset(100, conv);
  near(Math.hypot(dx, dz), 100, 1e-9, 'distance kept');
  // view direction is -offset; grid bearing atan2(x, -z) must be -conv
  near(Math.atan2(-dx, dz) * 180 / Math.PI, -conv, 1e-9, 'orbit bearing');
  const yaw = northYaw(conv), fx = -Math.sin(yaw), fz = -Math.cos(yaw);
  near(Math.atan2(fx, -fz) * 180 / Math.PI + conv, 0, 1e-9, 'player true bearing');
});

test('horizontal fov', () => {
  near(horizontalFov(90, 1), 90, 1e-9, 'square');
  near(horizontalFov(50, 1.6), 2 * Math.atan(Math.tan(25 * Math.PI / 180) * 1.6) * 180 / Math.PI, 1e-9, 'wide');
});

test('a map picture is old when a tile comes in that it does not show, not when one comes back', () => {
  const square = () => ({ errors: [0, 0.12, 0.25, 1], cells: [{ now: -1 }, { now: -1 }] }), draws = (t, ...now) => t.square.cells.forEach((c, i) => { c.now = now[i]; });
  const tile = (file, x, z, o = {}) => ({ file, center: [x, z], state: 'queued', square: square(), ...o });
  const a = tile('a', 80, 80), b = tile('b', 80, 400), leaves = tile('l', 80, 80, { late: true }), town = { file: 'town', state: 'queued' };
  const tiles = [a, b, leaves, town];
  let whole = heldBy(tiles), near = heldBy(tiles); const near400 = centredExtent(80, 80, 400);
  const told = t => [addsToMap(t, whole, 1), addsToMap(t, near, 2, near400)];
  assert.deepEqual(told(a), [false, false], 'a level that failed'); // the event comes for those too
  draws(a, 3, 2); assert.deepEqual(told(a), [true, true], 'the last level is the first of it');
  whole = heldBy(tiles); near = heldBy(tiles); assert.deepEqual(told(a), [false, false]);
  draws(a, 1, 2); assert.deepEqual(told(a), [false, true], '2 m a pixel shows no more of a finer level, the close picture does');
  near = heldBy(tiles); a.state = 'ready'; draws(a, 0, 0); assert.deepEqual(told(a), [false, false], 'nor of the tile itself'); draws(a, 3, 3); whole = heldBy(tiles); draws(a, 0, 0); assert.deepEqual(told(a), [false, false], 'dropped and loaded again');
  b.state = 'ready'; assert.deepEqual(told(b), [true, false], 'outside the close picture');
  leaves.state = 'ready'; assert.deepEqual(told(leaves), [false, true], 'the leaves of shrubs, under a pixel from far above');
  town.state = 'ready'; assert.deepEqual(told(town), [true, true], 'a tile of no square: the town, the skirt');
  // one with no level that was out of memory when the picture was drawn is missing from it
  b.state = 'queued'; whole = heldBy(tiles); b.state = 'ready'; assert.equal(addsToMap(b, whole, 1), true);
});

test('the time between two map pictures: by what the last one cost, not by how long the page slept', () => {
  assert.equal(mapGap(false, 60), 4000, 'while tiles come in'); assert.equal(mapGap(false, 500), 10000, 'a twentieth of the time at most');
  assert.equal(mapGap(true, 20), 300, 'a walker who stopped where there is no close picture'); assert.equal(mapGap(true, 200), 800);
  assert.equal(mapGap(true, 3600e3), 60000, 'the lid was closed while the pixels were on their way');
});

test('the pixels of the graphics card as a picture: rows from the top, every pixel solid', () => {
  const src = new Uint8Array([1, 2, 3, 0, 4, 5, 6, 9, 7, 8, 9, 255, 10, 11, 12, 128]);
  assert.deepEqual([...toPicture(src, 2)], [7, 8, 9, 255, 10, 11, 12, 255, 1, 2, 3, 255, 4, 5, 6, 255]);
});

test('the minimap is centred on the focus and zooms by mode', () => {
  assert.equal(mapSpan('walk', 5000), 220);
  assert.equal(mapSpan('fly'), 600);
  assert.equal(mapSpan('orbit', 10), 260);
  assert.equal(mapSpan('orbit', 500), 550);
  assert.equal(mapSpan('orbit', 9000), 1600);
  const e = centredExtent(100, -40, 200);
  assert.deepEqual(worldToMap(100, -40, e, 400), { u: 200, v: 200 });
  assert.deepEqual(mapToWorld(0, 400, e, 400), { x: 0, z: 60 });
});
