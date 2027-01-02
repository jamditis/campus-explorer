import test from 'node:test';
import assert from 'node:assert/strict';
import { roomLightsOf, useAt, USES, litShare } from '../viewer/window-math.js';
import { shopLamps, shines, SHINE } from '../viewer/shine-math.js';
import { paintLamps } from '../viewer/lamp-math.js';

/** An upright pane that looks to +z (or to -z). */
const pane = (x, y, wide, high, z, back = false) => { const a = [x, y, z], b = [x + wide, y, z], c = [x + wide, y + high, z], d = [x, y + high, z]; return (back ? [a, c, b, a, d, c] : [a, b, c, a, c, d]).flat(); };
const lampsOf = (xyz, town = true) => { const m = [{ xyz: new Float32Array(xyz), index: null, town }]; return shopLamps(m, roomLightsOf(m)); };

test('a shop window has a lamp behind its glass, whichever way it looks, and a home over it has none', () => {
  for (const back of [false, true]) {
    const [l, ...more] = lampsOf([...pane(-80, 0.5, 4, 2.6, 7309, back), ...pane(-79, 5, 1, 1.5, 7309, back)]); assert.equal(more.length, 0);
    assert.ok(Math.abs(l.at[0] + 78) < 0.01); assert.ok(Math.abs(l.at[2] - (back ? 7310 : 7308)) < 0.01, `${l.at[2]}`); assert.ok(l.at[1] > 1 && l.at[1] < 3); assert.ok(l.k > 0 && l.k <= SHINE.k);
  }
});
test('a long shop front has several lamps, and a residence hall none', () => {
  const long = lampsOf(Array.from({ length: 6 }, (_, i) => pane(-80 + 3 * i, 0.4, 2.9, 2.8, 7309)).flat()); assert.ok(long.length >= 3, `${long.length}`);
  const [x, z] = USES.home.at(-1); assert.equal(useAt(x, z), 'home'); assert.deepEqual(lampsOf(pane(x - 2, 0, 4, 2.6, z)), []);
});
test('a shop that is closed throws no light: the lamps go out with the glass', () => {
  const on = [0, 100, 200, 250].map(on => ({ on, town: true })), open = h => on.filter(l => shines(l, litShare(h))).length; assert.ok(open(20) > open(3)); assert.ok(open(3) >= 1);
  assert.equal(shines({ on: 180, town: true }, 0.6), true); assert.equal(shines({ on: 180, town: false }, 0.6), false, 'the glass of the campus goes dark sooner');
});
test('its light lies on the pavement and ends before the other side of the street', () => {
  const px = 64, out = paintLamps(lampsOf(pane(-2, 0.5, 4, 2.6, 0), true), { x: 0, z: 0, size: 64, px }, new Float32Array(4 * px * px)), at = z => out[4 * ((z + 32) * px + 32) + 3];
  assert.ok(at(1) > 0.25, `${at(1)}`); assert.ok(at(1) > 2 * at(4)); assert.equal(at(14), 0);
});
