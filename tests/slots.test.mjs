import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSlots } from '../viewer/slots.js';

test('pieces lie one after the other, and what is given back is one gap again', () => {
  const s = createSlots(100);
  assert.deepEqual([s.take(40), s.take(30), s.take(30), s.take(1)], [0, 40, 70, -1]);
  s.give(40, 30); s.give(0, 40); assert.deepEqual(s.gaps, [[0, 70]]);
  s.give(70, 30); assert.deepEqual(s.gaps, [[0, 100]]); assert.equal(s.free, 100);
});

test('no two pieces ever lie on each other, and none is lost, whatever comes and goes', () => {
  const s = createSlots(5000), held = new Map(); let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 4000; k++) {
    if (rnd() < 0.55) { const n = 1 + Math.floor(rnd() * 160), at = s.take(n); if (at >= 0) held.set(at, n); } else if (held.size) { const at = [...held.keys()][Math.floor(rnd() * held.size)]; s.give(at, held.get(at)); held.delete(at); }
    const all = [...held].concat(s.gaps).sort((a, b) => a[0] - b[0]); let end = 0;
    for (const [at, n] of all) { assert.equal(at, end); end = at + n; }
    assert.equal(end, 5000);
  }
});
