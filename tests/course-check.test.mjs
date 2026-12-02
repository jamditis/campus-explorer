import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createCourseCheck, angleDiff } from '../viewer/follow-math.js';

// A walk as legs { s: seconds, course, look (where the phone points, relative to the course), err (compass
// error), speed }; one fix a second with a seeded noise of up to 5 degrees on the course and the compass.
function walk(legs) {
  let seed = 7;
  const noise = () => { seed = (seed * 16807) % 2147483647; return (seed / 2147483647 - 0.5) * 10; };
  const check = createCourseCheck(), out = [];
  let t = 0;
  for (const { s, course, look = 0, err = 0, speed = 1.3 } of legs) {
    for (let i = 0; i < s; i++, t++) out.push(check.fix(t, course + noise(), speed, 6, course + look + err + noise()));
  }
  return { target: check.target, out };
}

test('a compass 25 degrees off is corrected after a turn', () => {
  const { target } = walk([{ s: 20, course: 0, err: 25 }, { s: 20, course: 90, err: 25 }]);
  assert.ok(Math.abs(angleDiff(target, 25)) < 4, `target ${target}`);
});

test('one straight leg never sets a correction, error or look aside (the #262 case)', () => {
  assert.equal(walk([{ s: 60, course: 0, err: 25 }]).target, 0);
  assert.equal(walk([{ s: 20, course: 0 }, { s: 20, course: 0, look: 30 }, { s: 20, course: 0 }]).target, 0);
});

test('a look aside on one leg and straight ahead after the turn leaves the compass alone', () => {
  const { out } = walk([{ s: 20, course: 0, look: 30 }, { s: 20, course: 90 }]);
  assert.ok(out.every(v => v === 0), 'no correction at any fix');
});

test('the correction goes back to zero when the compass agrees with the course on two legs after a turn', () => {
  const { out, target } = walk([{ s: 20, course: 0, err: 25 }, { s: 20, course: 90, err: 25 }, { s: 20, course: 180 }, { s: 20, course: 270 }]);
  assert.ok(out.some(v => Math.abs(v - 25) < 4), 'corrected on the way');
  assert.equal(target, 0);
});

test('one look aside the other way does not clear a correction already set', () => {
  const { target } = walk([{ s: 20, course: 0, err: 25 }, { s: 20, course: 90, err: 25 }, { s: 20, course: 90, err: 25, look: -25 }, { s: 20, course: 90, err: 25 }]);
  assert.ok(Math.abs(angleDiff(target, 25)) < 4, `target ${target}`);
});

test('a leg from before a correction cannot pair with one look aside to clear it', () => {
  const { target } = walk([{ s: 20, course: 0 }, { s: 20, course: 90, err: 25 }, { s: 20, course: 180, err: 25 }, { s: 20, course: 180, err: 25, look: -25 }]);
  assert.ok(Math.abs(angleDiff(target, 25)) < 4, `target ${target}`);
});

test('a small look aside on the leg that set a correction does not clear it', () => {
  const { target } = walk([{ s: 20, course: 0, err: 10 }, { s: 20, course: 90, err: 10 }, { s: 20, course: 90, err: 10, look: -10 }]);
  assert.ok(Math.abs(angleDiff(target, 10)) < 4, `target ${target}`);
});

test('a later look aside does not move a correction already set', () => {
  const { target } = walk([{ s: 20, course: 0, err: -20 }, { s: 20, course: 270, err: -20 }, { s: 20, course: 180, err: -20, look: 40 }]);
  assert.ok(Math.abs(angleDiff(target, -20)) < 4, `target ${target}`);
});

test('slow walking, a missing course and weak fixes are not used', () => {
  assert.equal(walk([{ s: 20, course: 0, err: 25, speed: 0.5 }, { s: 20, course: 90, err: 25, speed: 0.5 }]).target, 0);
  const check = createCourseCheck();
  for (let t = 0; t < 40; t++) check.fix(t, t < 20 ? null : 90, 1.3, 6, 115);
  for (let t = 40; t < 80; t++) check.fix(t, 0, 1.3, 50, 25);
  assert.equal(check.target, 0);
});
