import { test } from 'node:test';
import assert from 'node:assert/strict';
import { KEEP, SHOW, landErrors, levelFor, pixelAngle } from '../viewer/level-math.js';

// viewer/level-math.js: a thing with several levels is drawn with the coarsest one whose error cannot be seen.

const ERRORS = [0, 0.03, 0.12, 0.5, 2], PHONE = pixelAngle(68, 1373), all = () => true; // a phone's picture in walk mode, 915 css pixels high at 1.5
const pixels = (level, distance, angle = PHONE) => ERRORS[level] / (distance * angle);

test('one pixel of a phone in walk mode is about a millimetre for each metre of distance', () => {
  assert.ok(Math.abs(PHONE - 0.98e-3) < 0.01e-3);
  assert.ok(Math.abs(pixelAngle(10, 1373) / PHONE - Math.tan(5 * Math.PI / 180) / Math.tan(34 * Math.PI / 180)) < 1e-12, 'a long lens (the film) has finer pixels');
});

test('the coarsest level with at most half a pixel of error', () => {
  for (let d = 1; d < 20000; d *= 1.07) {
    const level = levelFor(d, ERRORS, PHONE);
    assert.ok(pixels(level, d) <= SHOW, `${d} m: level ${level} can be seen`);
    if (level + 1 < ERRORS.length) assert.ok(pixels(level + 1, d) > SHOW, `${d} m: level ${level + 1} would do`);
  }
  assert.deepEqual([0, 60, 62, 244, 246, 1000, 5000].map(d => levelFor(d, ERRORS, PHONE)), [0, 0, 1, 1, 2, 2, 4]);
});

test('a long lens and a finer screen ask for more', () => {
  assert.equal(levelFor(300, ERRORS, PHONE), 2);
  assert.equal(levelFor(300, ERRORS, pixelAngle(20, 1373)), 1);
  assert.equal(levelFor(300, ERRORS, pixelAngle(68, 4000)), 1);
});

test('a step back and forth of 5 % changes the level once at most', () => {
  assert.ok(KEEP / SHOW > 1.05 / 0.95);
  for (let d = 20; d < 9000; d *= 1.01) {
    let held = levelFor(d, ERRORS, PHONE), changes = 0;
    for (let i = 0; i < 20; i++) { const now = levelFor(d * (i % 2 ? 0.95 : 1.05), ERRORS, PHONE, held); if (now !== held) changes++; held = now; }
    assert.ok(changes <= 1, `${d} m: ${changes} changes`);
    assert.ok(pixels(held, d * 0.95) <= KEEP);
  }
});

test('while the right level is not in: the next finer one, or else the next coarser one, and never nothing', () => {
  const at = (distance, ...has) => levelFor(distance, ERRORS, PHONE, -1, i => has.includes(i)); // level 2 is right at 300 m
  assert.equal(at(300, 4), 4, 'the first file in is drawn everywhere');
  assert.equal(at(300, 3, 4), 3);
  assert.equal(at(300, 0, 3, 4), 0, 'finer than asked costs triangles, coarser can be seen');
  assert.equal(at(300, 0, 1, 3, 4), 1);
  assert.equal(at(300, 0, 1, 2, 3, 4), 2);
  assert.equal(at(300), -1);
  for (let d = 1; d < 9000; d *= 1.2) for (let has = 1; has < 32; has++) assert.ok(has >> levelFor(d, ERRORS, PHONE, -1, i => has >> i & 1) & 1);
  assert.equal(levelFor(300, ERRORS, PHONE, 4, all), 2, 'the stand-in goes when the right one is in');
});

test('a level that a thing does not have is passed over', () => {
  const some = [0, undefined, 0.12, undefined, 2];
  assert.deepEqual([100, 300, 1500, 5000].map(d => levelFor(d, some, PHONE)), [0, 2, 2, 4]);
  assert.equal(levelFor(1500, some, PHONE, -1, i => i !== 2), 0);
  assert.equal(levelFor(100, some, PHONE, -1, i => i > 0), 2);
  assert.equal(levelFor(5000, [0], PHONE), 0);
});

test('a piece of the land has 0 for the tile itself, and no error for a level that it is not in', () => {
  const levels = [{ err: 0.03, cells: [4] }, { err: 0.12, cells: [0, 4] }, { err: 2, cells: [0, 1, 4] }];
  assert.deepEqual(landErrors(levels, 0), [0, undefined, 0.12, 2]); assert.deepEqual(landErrors(levels, 4), [0, 0.03, 0.12, 2]); assert.deepEqual(landErrors(levels, 7), [0, undefined, undefined, undefined]);
});
