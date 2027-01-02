// What ties a walking body to the ground (viewer/footing-math.js): the shadow that the lamps throw, and when the patch under the feet takes direct light.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lampShadow, patchOnDirect, sunShadow } from '../viewer/footing-math.js';

const post = (x, z = 0) => ({ at: [x, 4, z], k: 1, h: 4 });
/** Where the shadow of a head 1.7 m up falls, metres from the feet. */
const tip = ({ to: [x, y, z] }) => [-x / y * 1.7, -z / y * 1.7];

test('the shadow falls away from the lamp, and is longer farther from it', () => {
  let was = 0;
  for (const d of [1, 2, 4, 6]) { const [x, z] = tip(lampShadow([post(-d)], 0, 0, 0)); assert.ok(x > was + 0.3 && Math.abs(z) < 1e-9, `${x} m at ${d}`); was = x; }
  assert.ok(Math.hypot(...tip(lampShadow([post(-15)], 0, 0, 0))) < 4.3); // it has an end
  const one = lampShadow([post(0, -5)], 0, 0, 0); assert.ok(one.to[2] < 0 && Math.abs(one.dark - 1) < 1e-9 && Math.abs(Math.hypot(...one.to) - 1) < 1e-9);
});

test('from one lamp to the next it draws in, fades and comes out on the other side, with no jump', () => {
  const lamps = [post(-9), post(9)], at = x => lampShadow(lamps, x, 0, 0), mid = at(0), near = at(-7);
  assert.ok(near.dark > 0.9 && mid.dark < 0.6, `${near.dark} ${mid.dark}`); assert.ok(Math.hypot(...tip(mid)) < 0.01);
  assert.ok(tip(at(-3))[0] > 0.3 && tip(at(3))[0] < -0.3);
  for (let x = -12; x < 12; x += 0.05) { // a step at a walk, one frame
    const a = at(x), b = at(x + 0.05); assert.ok(Math.abs(a.dark - b.dark) < 0.03, `dark jumps at ${x}`); assert.ok(Math.hypot(...a.to.map((v, k) => v - b.to[k])) < 0.06, `turns at ${x}`);
  }
});

test('a lamp that comes into reach changes nothing at once, and far from every lamp there is no shadow', () => {
  const near = post(-3), a = lampShadow([near], 0, 0, 0), b = lampShadow([near, post(17.9)], 0, 0, 0); assert.ok(Math.abs(a.dark - b.dark) < 0.01);
  for (const lamps of [[], [post(40)], [{ ...post(2), at: [2, 30, 0] }], [{ ...post(2), at: [2, -4, 0] }]]) assert.equal(lampShadow(lamps, 0, 0, 0).dark, 0);
});

test('by day the patch leaves the sun to the shadow map; where there is no such map the body throws a simple one', () => {
  const sky = { mapped: true, grey: false, sun: 1, shadow: 1 };
  assert.equal(patchOnDirect(40, sky), 0); assert.equal(patchOnDirect(40, { ...sky, grey: true }), 1); assert.equal(patchOnDirect(-20, sky), 1);
  assert.equal(sunShadow(40, sky), 0); assert.equal(sunShadow(40, { ...sky, mapped: false }), 1); assert.equal(sunShadow(-3, { ...sky, mapped: false }), 0);
});
