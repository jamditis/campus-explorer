import test from 'node:test';
import assert from 'node:assert/strict';
import { COMES, GOES, WIDE, OFF, patchOf, patchAt, glowAt, breathes } from '../viewer/patch-math.js';

const ids = Array.from({ length: 200 }, (_, i) => `room-${i}`);

test('a patch holds its thing, and never has it in the middle', () => {
  for (const id of ids) { const p = patchOf(id, { x: 10, z: -20 }), d = Math.hypot(p.x - 10, p.z + 20); assert.ok(d >= OFF[0] - 1e-9 && d <= OFF[1] + 1e-9 && d < WIDE, `${id}: ${d}`); }
});
test('a patch is the same each time, and things do not share a side', () => {
  assert.deepEqual(patchOf('a', { x: 1, z: 2 }), patchOf('a', { x: 1, z: 2 }));
  const quarters = [0, 0, 0, 0]; for (const id of ids) { const p = patchOf(id, { x: 0, z: 0 }); quarters[(p.x > 0 ? 1 : 0) + (p.z > 0 ? 2 : 0)]++; }
  assert.ok(Math.min(...quarters) > ids.length / 8, String(quarters));
});
test('the nearest patch comes at COMES, and the one that is out stays until GOES', () => {
  const a = { id: 'a', x: 0, z: 0 }, b = { id: 'b', x: 60, z: 0 }, at = x => ({ x, z: 0 });
  assert.equal(patchAt([a], at(-COMES - 0.1)), null);
  assert.equal(patchAt([a], at(-COMES)), a);
  assert.equal(patchAt([a], at(-GOES + 0.1), a), a);
  assert.equal(patchAt([a], at(-GOES - 0.1), a), null);
  assert.equal(patchAt([a, b], at(29)), a); assert.equal(patchAt([a, b], at(31)), b);
  assert.equal(patchAt([a, b], at(31), a), a, 'no flicker halfway between two');
  assert.equal(patchAt([b], at(31), a), b, 'the one that is gone gives way');
});
test('a patch breathes three times and then stands still; with reduced motion it only stands', () => {
  const seen = []; let end = 0; for (let t = 0; breathes(t); t += 0.01) { seen.push(glowAt(t)); end = t; }
  assert.equal(seen[0], 0); assert.ok(seen.every(g => g >= 0 && g <= 1));
  assert.ok(seen.every((g, i) => !i || Math.abs(g - seen[i - 1]) < 0.03), 'no jump'); assert.ok(Math.abs(glowAt(end) - glowAt(1e6)) < 0.01);
  assert.equal(seen.filter((g, i) => i && g > seen[i - 1] && g >= (seen[i + 1] ?? 0) && g > 0.95).length, 3);
  for (const t of [0, 1, 5, 99]) assert.equal(glowAt(t, true), glowAt(1e6));
});
