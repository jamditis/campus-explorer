import test from 'node:test';
import assert from 'node:assert/strict';
import { withFullRange, thinPick, scaleLinear, pixels, swapBand, swapTo, swapStep, SWAP, SWAP_S, BARE_SWAP, TREE_NEAR, BARE_NEAR, BARE_TALL, nearFor, SHRUB_REACH, SHRUB_THIN } from '../viewer/treelod-math.js';
import { TREE_FRAME } from '../viewer/treecards-math.js';
const LEVELS = ['low', 'medium', 'high'];

test('thinPick keeps about one in k, the same ones every time, in order', () => {
  const a = thinPick(80000, 8), b = thinPick(80000, 8);
  assert.deepEqual(a, b);
  assert.ok(Math.abs(a.length - 10000) < 300, `kept ${a.length}`);
  for (let i = 1; i < a.length; i++) assert.ok(a[i] > a[i - 1]);
  assert.equal(thinPick(0, 8).length, 0);
  assert.equal(thinPick(3, 8).length >= 1, true); // never nothing from a non-empty batch
  assert.equal(thinPick(5, 1).length, 5);
});

test('scaleLinear grows the 3x3 part of a column-major matrix about its own origin', () => {
  const m = Float32Array.from([1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 3, 0, 7, 8, 9, 1, /* second */ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  scaleLinear(m, 0, 2);
  assert.deepEqual([...m.slice(0, 16)], [2, 0, 0, 0, 0, 4, 0, 0, 0, 0, 6, 0, 7, 8, 9, 1]);
  assert.deepEqual([...m.slice(16)], [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
});

test('meshes near, card far, and an eye that sways on the spot changes nothing', () => {
  for (const [name, band] of Object.entries(SWAP)) {
    const { at, half } = band; let on = 0, turns = 0;
    assert.equal(swapTo(0, at - half - 0.1, band), 1, name); assert.equal(swapTo(1, at + half + 0.1, band), 0, name);
    for (const d of [at - half + 0.1, at, at + half - 0.1]) { assert.equal(swapTo(0, d, band), 0); assert.equal(swapTo(1, d, band), 1); } // in between it stays what it is
    for (let i = 0; i < 1000; i++) { const to = swapTo(on, at + 0.95 * half * Math.sin(i / 7), band); if (to !== on) turns++; on = to; }
    assert.equal(turns, 0, name); assert.ok(half >= 1, `${name}: a step of the walker does not cross it`);
  }
});

test('a tree goes over in SWAP_S, by the time that has passed and not by the frames', () => {
  for (const fps of [5, 24, 60, 144]) for (const to of [0, 1]) {
    let share = 1 - to, t = 0; while (share !== to) { const was = share; share = swapStep(share, to, 1 / fps); assert.ok(to ? share > was : share < was); assert.ok(share >= 0 && share <= 1); t += 1 / fps; }
    assert.ok(t >= SWAP_S - 1e-6 && t < SWAP_S + 1 / fps + 1e-6, `${fps} frames a second: ${t} s`); assert.equal(swapStep(share, to, 1 / fps), to);
  }
});

test('a bare tree on a phone goes over to its card farther out, and the distance moves there without a jump as the leaves come down', () => {
  assert.equal(swapBand('lite', 0), SWAP.lite); assert.deepEqual(swapBand('lite', 1), BARE_SWAP); assert.ok(BARE_SWAP.at > 2 * SWAP.lite.at);
  let was = swapBand('lite', 0);
  for (let i = 1; i <= 100; i++) { const b = swapBand('lite', i / 100); for (const k of ['at', 'half']) assert.ok(b[k] >= was[k] && b[k] - was[k] < 2, `${k} at ${i} %`); assert.ok(b.at - b.half > 0); was = b; }
  for (const q of LEVELS) for (const k of [0, 0.5, 1]) assert.equal(swapBand(q, k), SWAP[q], q); // elsewhere it is far enough for both
  assert.equal(swapBand('what'), SWAP.medium);
});

test('the distances grow with quality, and the change to the middle version comes before the card', () => {
  assert.ok(SWAP.lite.at < SWAP.low.at && SWAP.low.at < SWAP.medium.at && SWAP.medium.at < SWAP.high.at); assert.ok(BARE_NEAR.low < BARE_NEAR.medium && BARE_NEAR.medium < BARE_NEAR.high);
  for (const q of LEVELS) { assert.ok(TREE_NEAR < SWAP[q].at - SWAP[q].half, q); assert.ok(BARE_NEAR[q] < SWAP[q].at - SWAP[q].half, q); }
  assert.ok(BARE_NEAR.medium < BARE_SWAP.at - BARE_SWAP.half);
});

test('a tall bare tree keeps all its twigs farther out, for they are as much thicker, and still changes before its card', () => {
  assert.equal(nearFor(70, 6), 70); assert.equal(nearFor(70, BARE_TALL), 70); assert.equal(nearFor(70, 1.4 * BARE_TALL), 70 * 1.4); assert.equal(nearFor(70, 60), 70 * 1.6);
  for (const q of LEVELS) assert.ok(nearFor(BARE_NEAR[q], 60) < swapBand(q, 1).at - swapBand(q, 1).half, q); assert.ok(nearFor(BARE_NEAR.low, 60) < swapBand('lite', 1).at);
});

// In CSS pixels of a 1280 x 800 window. A picture is about 1.1 tree heights wide and high. The orbit view's 50 degrees is the narrowest field of
// view, so the most pixels to a metre.
test('a tree has no more pixels than its picture where it becomes a card, and thinned shrub cards stay under a pixel', () => {
  for (const q of LEVELS) assert.ok(1.1 * pixels(15, SWAP[q].at, 50, 800) < TREE_FRAME * 1.05, q);
  for (const q of LEVELS) { assert.ok(pixels(0.046, SHRUB_REACH[q], 68, 800) < 0.85, q); assert.ok(pixels(0.021, SHRUB_REACH[q], 68, 800) < 0.5, q); }
  assert.ok(SHRUB_REACH.low < SHRUB_REACH.medium && SHRUB_REACH.medium < SHRUB_REACH.high);
  assert.equal(SHRUB_THIN, 8);
  assert.ok(Math.abs(pixels(1, 593, 68, 800) - 1) < 0.01); // 1 m at 593 m is one pixel at 68 degrees, 800 px
});

test('a collision build sees every triangle, whatever range is drawn now', () => {
  const geo = { drawRange: { start: 0, count: 30 } };
  const seen = withFullRange(geo, g => ({ ...g.drawRange }));
  assert.deepEqual(seen, { start: 0, count: Infinity });
  assert.deepEqual(geo.drawRange, { start: 0, count: 30 }); // the drawn range is put back
  assert.throws(() => withFullRange(geo, () => { throw new Error('x'); }));
  assert.deepEqual(geo.drawRange, { start: 0, count: 30 }); // also when the build fails
});
