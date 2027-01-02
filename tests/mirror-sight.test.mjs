import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createMirrorSight, mirrorSpot } from '../viewer/mirror-sight.js';

const lamp = { at: [20, 7, 0], kind: { h: 7 } }, eye = { x: 0, y: 1.65, z: 0 };

test('the spot that mirrors a lamp lies as far along as the eye is high beside it', () => {
  const [x, y, z] = mirrorSpot(eye, lamp.at, 7);
  assert.ok(Math.abs(x - 20 * 1.65 / 8.65) < 1e-9 && z === 0 && y > 0 && y < 0.5);
});

test('a wall between the lamp and that spot hides its streak, and one behind the lamp does not', () => {
  const wall = at => ([x], [dx], far) => { const d = (at - x) / dx; return d > 0 && d < far; }, front = at => (from, dir, far) => dir[0] > 0 && wall(at)(from, dir, far);
  assert.equal(createMirrorSight(wall(10)).sees(lamp, eye), false);
  assert.equal(createMirrorSight(front(10)).sees(lamp, eye), false); // a wall that stops rays from the eye's side alone
  assert.equal(createMirrorSight(wall(25)).sees(lamp, eye), true);
});

test('a view that stands asks the world once, and again after a step or a while', () => {
  let asked = 0; const s = createMirrorSight(() => { asked++; return false; }, { age: 10 });
  for (let i = 0; i < 8; i++) { s.next(); s.sees(lamp, eye); }
  assert.equal(asked, 3); // three rays for one lamp
  s.next(); s.sees(lamp, { ...eye, x: 2 }); assert.equal(asked, 6);
  for (let i = 0; i < 12; i++) { s.next(); s.sees(lamp, { ...eye, x: 2 }); }
  assert.equal(asked, 9);
});

test('a draw asks again for few lamps, and for a new one at once', () => {
  let asked = 0; const s = createMirrorSight(() => { asked++; return true; }, { most: 2 }), many = Array.from({ length: 6 }, (_, i) => ({ at: [20, 7, i], kind: { h: 7 } }));
  s.next(); for (const l of many) assert.equal(s.sees(l, eye), false);
  assert.equal(asked, 6);
  s.next(); for (const l of many) s.sees(l, { ...eye, x: 5 });
  assert.equal(asked, 8);
  const on = new Set(), far = createMirrorSight(([x, , z]) => { if (x > 15) on.add(Math.round(z)); return false; }, { most: 2 });
  for (let i = 0; i < 8; i++) { far.next(); if (i === 1) on.clear(); for (const l of many) far.sees(l, { ...eye, x: -2 * i }); } // the eye goes on and on
  assert.equal(on.size, 6, 'the far lamps get their turn too');
});
