import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createUnstick, createWays, HOLD, STILL, SPACING, GAP, KEEP, LEVEL, ROUND, ROAM, FAR } from '../viewer/unstick-math.js';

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

test('unstick: who pushes for ROUND seconds and stays within ROAM metres is in doubt, who walks on or stands is not', () => {
  const u = createUnstick(); let t = 0;
  for (; t < ROUND - 0.2; t += 0.1) { u.update(t, Math.sin(t * 3), 0, Math.cos(t * 2), push); assert.equal(u.doubt, false); }
  for (; t < ROUND + 0.4; t += 0.1) u.update(t, Math.sin(t * 3), 0, Math.cos(t * 2), push);
  assert.equal(u.doubt, true); u.settled(); assert.equal(u.doubt, false);
  for (let k = 0; k < 100; k++) { u.update(t += 0.1, k * ROAM / 30, 0, 0, push); assert.equal(u.doubt, false); }
  for (let k = 0; k < 100; k++) { u.update(t += 0.1, 9.9, 0, 0, idle); assert.equal(u.doubt, false); }
});

test('unstick: the way out of a pocket is the newest spot outside it, on this level before another', () => {
  const u = createUnstick(); let t = 0;
  for (let x = 0; x < 4; x++) u.update(t += 1, x, 3, 0, push); // a deck
  for (let x = 4; x < 8; x++) u.update(t += 1, x, 0, 0, push); // the ground under it
  for (let k = 0; k < 40; k++) u.update(t += 1, 8 + k % 2, 0, 0, push); // to and fro in the pocket
  assert.deepEqual(u.out(0, x => x > 7.5), { x: 7, y: 0, z: 0 });
  assert.deepEqual(u.out(0, x => x > 3.5), { x: 3, y: 3, z: 0 }); assert.equal(u.out(0, () => true), null); assert.equal(u.spots, 0);
});

test('unstick: the ways of a walker lead out through a gap, and end in a closed room', () => {
  // a room of 3 by 3 m; `gap`: an opening in its east side
  const room = gap => ({ x, y, z }, dx, dz) => { const nx = x + dx, nz = z + dz, shut = Math.abs(nz) > 1.5 && Math.abs(nx) < 1.7 || Math.abs(nx) > 1.5 && Math.abs(nx) < 1.7 && !(gap && nx > 0 && Math.abs(nz) < 0.3); return shut ? null : { x: nx, y, z: nz }; };
  const out = createWays({ x: 0, y: 5, z: 0 }, room(true)), shut = createWays({ x: 0, y: 5, z: 0 }, room(false));
  assert.equal(out.look(), true); assert.ok(out.places < 600); assert.equal(shut.look(), false); assert.ok(shut.holds(1.3, 5, -1.3)); assert.ok(!shut.holds(2.5, 5, 0)); assert.ok(!shut.holds(0, 8, 0));
  const bits = createWays({ x: 0, y: 5, z: 0 }, room(false)); let n = 0, found = null; while (found === null) { found = bits.look(() => true); n++; } assert.equal(found, false); assert.ok(n > 800, 'one step at a time');
  assert.ok(FAR > 1.7);
});
