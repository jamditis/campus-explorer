import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { counted } from '../viewer/draw-count.js';

// as three.js counts: each render() starts at zero unless autoReset is off
const renderer = () => {
  const info = { autoReset: true, render: { triangles: 0 }, reset() { this.render.triangles = 0; } };
  return { info, pass(n) { if (info.autoReset) info.reset(); info.render.triangles += n; } };
};

test('a frame of several passes counts every pass, not only the last one that covers the screen', () => {
  const r = renderer(), frame = () => { r.pass(3_400_000); r.pass(1); r.pass(1); };
  assert.equal(counted(r.info, frame), 3_400_002);
  assert.equal(counted(r.info, frame), 3_400_002, 'the next frame starts at zero');
  r.pass(12); assert.equal(r.info.render.triangles, 12, 'other draws count as before');
});

test('a draw that fails leaves the counter as it was', () => {
  const r = renderer();
  assert.throws(() => counted(r.info, () => { throw new Error('lost'); }), /lost/);
  assert.equal(r.info.autoReset, true);
});

test('the stats line takes the count of the whole frame', () => {
  const src = readFileSync(new URL('../app.js', import.meta.url), 'utf8');
  assert.match(src, /triangles = counted\(renderer\.info, \(\) => app\.look\.render\(pace\.scale\)\)/);
  assert.ok(!/emit\('stats'[^\n]*info\.render/.test(src));
});
