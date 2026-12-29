import test from 'node:test';
import assert from 'node:assert/strict';
import { awayFrom, beginWith, campusReady, inLines } from '../viewer/bloomfield-math.js';

const at = (x, z) => ({ file: `${x}_${z}`, at: [x, z] });

test('the distance to a square is to its nearest edge, and nothing for one who stands in it', () => {
  assert.equal(awayFrom(at(0, 0), 30, -70), 0);
  assert.equal(awayFrom(at(0, 0), 180, 0), 100);
});
test('the squares round the visitor come first, and all come once, the nearest first', () => {
  const squares = [at(800, 0), at(0, 0), at(160, 0), at(480, 0)], { first, rest } = beginWith(squares, { x: 0, z: 0 });
  assert.deepEqual(first.map(s => s.at[0]), [0, 160]);
  assert.deepEqual(rest.map(s => s.at[0]), [480, 800]);
});

/** An app as far as campusReady asks it. */
function fakeApp(ready) {
  const on = new Map();
  return { state: { ready }, on(type, fn) { on.set(type, fn); return () => on.delete(type); }, emit(type, x) { on.get(type)?.(x); }, on_: on };
}
test('who asks for the town before the campus is in waits for it, and hears when it does not come', async () => {
  await campusReady(fakeApp(true));
  const good = fakeApp(false), wait = campusReady(good); good.emit('scene:ready'); await wait;
  assert.equal(good.on_.size, 0);
  const bad = fakeApp(false), fails = campusReady(bad); bad.emit('scene:error', { error: new Error('no campus') });
  await assert.rejects(fails, /no campus/); assert.equal(bad.on_.size, 0);
});
test('a file that fails stops the others only when they are done, so that nothing comes in after the error', async () => {
  const done = []; let late;
  const run = inLines([1, 2, 3, 4], 2, async n => {
    if (n === 1) throw new Error('one');
    if (n === 2) await new Promise(go => { late = go; });
    done.push(n);
  });
  let over = false; run.catch(() => { over = true; });
  await new Promise(go => setTimeout(go, 5)); assert.equal(over, false); late();
  await assert.rejects(run, /one/); assert.deepEqual(done, [2]);
});
