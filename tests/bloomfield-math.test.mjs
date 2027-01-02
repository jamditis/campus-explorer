import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { FINE, awayFrom, beginWith, campusReady, eyeFrom, heightsOf, inLines, inOrder, levelOf, offSquare, plainGround, viewCentre } from '../viewer/bloomfield-math.js';

const at = (x, z) => ({ file: `${x}_${z}`, at: [x, z] });

test('the distance to a square is to its nearest edge, and nothing for one who stands in it', () => {
  assert.equal(awayFrom(at(0, 0), 30, -70), 0);
  assert.equal(awayFrom(at(0, 0), 180, 0), 100);
});
test('an eye high over a square is far from its gutters, and one on foot is not', () => {
  assert.equal(eyeFrom(at(0, 0), { x: 0, y: 41.7, z: 0 }, 40), 0);
  assert.ok(eyeFrom(at(0, 0), { x: 0, y: 200, z: 0 }, 40) > FINE.keep); assert.ok(FINE.show < FINE.keep && FINE.keep < FINE.ask);
});
test('the squares round the visitor come first, and all come once, the nearest first', () => {
  const squares = [at(800, 0), at(0, 0), at(160, 0), at(480, 0)], { first, rest } = beginWith(squares, { x: 0, z: 0 });
  assert.deepEqual(first.map(s => s.at[0]), [0, 160]);
  assert.deepEqual(rest.map(s => s.at[0]), [480, 800]);
});
test('one who looks along a known way gets the squares beside them and ahead at once, and those behind them later', () => {
  const squares = [at(0, 0), at(160, 0), at(-160, 0), at(-320, 0), at(320, 0), at(480, 0)], { first, rest } = beginWith(squares, { x: 30, z: 0 }, { x: 60, z: 0 });
  assert.deepEqual(first.map(s => s.at[0]), [0, 160]); // 320 begins 210 m ahead, -160 lies 110 m behind
  assert.deepEqual(rest.map(s => s.at[0]), [-160, 320, -320, 480]);
  assert.deepEqual(beginWith(squares, { x: 70, z: 0 }, { x: 0, z: 0 }).first.map(s => s.at[0]), [0, 160, -160]);
});

test('until a square is there, plain ground lies in its place: whole over the town, face up, on the heights of the net', () => {
  const { ground, squares, bounds } = JSON.parse(readFileSync(new URL('../viewer/bloomfield.json', import.meta.url), 'utf8')); let area = 0;
  for (const square of squares) {
    const { position: p, index } = plainGround(ground, square);
    assert.ok(p.every(Number.isFinite) && index.length, square.file);
    for (let k = 0; k < index.length; k += 3) {
      const [a, b, c] = index.slice(k, k + 3).map(v => p.slice(v * 3, v * 3 + 3)), up = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]);
      assert.ok(up > 0, square.file); area += up / 2;
    }
  }
  assert.equal(area, (bounds.max[0] - bounds.min[0]) * (bounds.max[2] - bounds.min[2]));
  assert.ok(Math.min(...ground.y) > bounds.min[1] && Math.max(...ground.y) < 80);
  const { low, usual } = heightsOf(ground); assert.equal(low, Math.min(...ground.y)); assert.ok(usual > 35 && usual < 45, `${usual}`);
});

test('a spot is on the square whose plain ground lies under it, also where the things on it stand to one side', () => {
  const { ground, squares } = JSON.parse(readFileSync(new URL('../viewer/bloomfield.json', import.meta.url), 'utf8')), on = (x, z) => squares.filter(s => offSquare(ground, s, x, z) === 0).map(s => s.file);
  assert.deepEqual(on(-80, 7650), ['bloomfield_-1_-4.glb']); assert.deepEqual(on(0, 7650), ['bloomfield_-1_-4.glb', 'bloomfield_0_-4.glb']); assert.deepEqual(on(3000, 7650), []); assert.equal(offSquare(ground, { file: 'bloomfield_-1_-4.glb' }, 30, 7480), 50);
  for (const s of squares) {
    const { position: p, index: [a, b, c] } = plainGround(ground, s), mid = k => (p[a * 3 + k] + p[b * 3 + k] + p[c * 3 + k]) / 3;
    assert.deepEqual(on(mid(0), mid(2)), [s.file]);
  }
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

test('the land under a building is known from the net of heights, and a link begins where it walks or at what it circles', () => {
  const town = JSON.parse(readFileSync(new URL('../viewer/bloomfield.json', import.meta.url), 'utf8'));
  for (const p of town.places.filter(p => p.kind === 'building')) assert.ok(Math.abs(levelOf(town.ground, p.x, p.z) - p.floor) < 1, p.name);
  assert.equal(levelOf({ x0: 0, z0: 0, step: 10, wide: 2, y: [0, 10, 20, 30] }, 5, 5), 15); assert.equal(levelOf({ x0: 0, z0: 0, step: 10, wide: 2, y: [0, 10, 20, 30] }, 99, -5), 10, 'past its edge: the edge');
  const position = [1, 2, 3], target = [4, 5, 6]; assert.deepEqual([viewCentre({ mode: 'walk', position, target }), viewCentre({ mode: 'orbit', position, target }), viewCentre(null)], [{ x: 1, z: 3 }, { x: 4, z: 6 }, null]);
});

test('jobs go one by one, each in its turn, and one that fails holds up nothing', async () => {
  const log = [], job = inOrder(async () => { log.push('turn'); }), all = [job(async () => { log.push('a'); await new Promise(setImmediate); log.push('a ends'); return 1; }), job(() => { log.push('b'); throw new Error('no'); }), job(() => { log.push('c'); return 3; })];
  assert.deepEqual((await Promise.allSettled(all)).map(r => r.value ?? r.reason.message), [1, 'no', 3]); assert.deepEqual(log, ['turn', 'a', 'a ends', 'turn', 'b', 'turn', 'c']);
});
