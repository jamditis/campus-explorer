import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createUnstick, HOLD, STILL, SPACING, GAP, KEEP, LEVEL } from '../viewer/unstick-math.js';

const push = { pushing: true, grounded: true }, idle = { pushing: false, grounded: true };

/** Walk along x from 0 to `to` in 0.5 m steps, one frame each 0.1 s; returns the time after. */
function walkTo(u, to, t = 0) {
  for (let x = 0; x <= to; x += 0.5, t += 0.1) assert.equal(u.update(t, x, 10, 0, push), null);
  return t;
}

test('unstick: pushing HOLD seconds without moving puts the walker back on the newest open spot GAP or more away', () => {
  const u = createUnstick();
  let t = walkTo(u, 10);
  // wedged at x = 10: pushing, not moving
  let back = null;
  for (; !back && t < 20; t += 0.1) back = u.update(t, 10, 10, 0, push);
  assert.ok(back, 'put back');
  assert.ok(t - 10 * 0.2 - 0.1 >= HOLD - 0.2, `after about ${HOLD} s`);
  assert.ok(10 - back.x >= GAP && 10 - back.x < GAP + SPACING + 0.01, `${back.x}`);
  assert.equal(back.y, 10);
});

test('unstick: no answer while moving, while not pushing, or in the air', () => {
  const u = createUnstick();
  let t = walkTo(u, 6);
  // standing still without pushing, for a long time
  for (let k = 0; k < 50; k++, t += 0.1) assert.equal(u.update(t, 6, 10, 0, idle), null);
  // pushing but creeping forward a little faster than STILL per HOLD
  for (let k = 0; k < 60; k++, t += 0.1) assert.equal(u.update(t, 6 + k * (STILL / 4), 10, 0, push), null);
  // in the air (a jump against a wall)
  for (let k = 0; k < 50; k++, t += 0.1) assert.equal(u.update(t, 7, 12, 0, { pushing: true, grounded: false }), null);
});

test('unstick: a fresh walker against a wall stays; spots are capped at KEEP and the used ones dropped', () => {
  const u = createUnstick();
  let back = null;
  for (let t = 0; t < 5 && !back; t += 0.1) back = u.update(t, 0, 0, 0, push);
  assert.equal(back, null);
  walkTo(u, 40, 10);
  assert.equal(u.spots, KEEP);
  u.reset();
  assert.equal(u.spots, 0);
});

test('unstick: a spot on another storey (a deck walked off) is never the way back', () => {
  const u = createUnstick(), on = { pushing: true, grounded: true };
  let t = 0;
  for (let x = 5; x >= 0; x -= 0.5) u.update(t += 0.1, x, 6, 0, on); // along a deck 6 m up, to its end at x 0
  u.update(t += 0.1, 0.5, 0, 0, on); // down off it, onto the ground under it
  let back = null;
  for (let k = 0; k < 40 && !back; k++) back = u.update(t += 0.1, 0, 0, 0, on); // wedged right there
  assert.equal(back, null, 'the deck is no way back; the ground spot is too close: stay');
  for (let x = 0.5; x <= 4; x += 0.5) u.update(t += 0.1, x, 0, 0, on); // on along the ground
  for (let k = 0; k < 40 && !back; k++) back = u.update(t += 0.1, 4, 0, 0, on);
  assert.ok(back && Math.abs(back.y) <= LEVEL, `${JSON.stringify(back)}`);
});
