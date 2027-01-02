import test from 'node:test';
import assert from 'node:assert/strict';
import { SETTLE_FAILS } from '../viewer/fetching.js';
import { LET, ROUND, WALLS, bringSquares, createSquares } from '../viewer/town-squares.js';

const row = n => Array.from({ length: n }, (_, i) => ({ file: `${i}`, at: [i * 160, 0] })), EYE = { x: 0, z: 0 }, on = ({ at }, x, z) => Math.hypot(Math.max(0, Math.abs(x - at[0]) - 80), Math.max(0, Math.abs(z - at[1]) - 80));
const settle = async () => { for (let i = 0; i < 30; i++) await null; };
const quiet = async f => { const { warn } = console; console.warn = () => {}; try { return await f(); } finally { console.warn = warn; } };
/** Lines over the squares `list` that note what they do in `did`. */
const lines = (squares, o = {}) => { const did = []; return { did, fill: bringSquares(squares, { lines: 1, held: () => null, wanted: () => true, eye: () => EYE, load: async f => f, unpack: async f => f.file, dress() {}, drop: r => did.push(`drop ${r}`), add: r => did.push(`add ${r}`), apart: async job => job(), ...o }) }; };

test('the nearest square to the visitor comes next, before it one that somebody waits for, and the last ask comes first', () => {
  const list = row(6), s = createSquares(list, on, () => 0), next = (...a) => s.next(...a)?.file;
  assert.equal(next({ x: 480, z: 0 }), '3'); assert.equal(next(EYE), '0'); s.prioritize(640, 0); s.prioritize(800, 0); assert.equal(next(EYE), '5'); assert.equal(next(EYE), '4');
  assert.equal(next(EYE), '1', 'then the nearest again'); assert.equal(next(EYE), '2'); assert.equal(next(EYE), undefined);
});

test('with a reach only the squares round the visitor come, and those that somebody waits for', () => {
  const s = createSquares(row(6), on, () => 0), next = (...a) => s.next(...a)?.file;
  assert.equal(next(EYE, 0), undefined); s.prioritize(800, 0); assert.equal(next(EYE, 0), '5');
  assert.deepEqual([next(EYE, ROUND), next(EYE, ROUND), next(EYE, ROUND)], ['0', '1', undefined]); assert.equal(next({ x: 480, z: 0 }, ROUND), '3');
});

test('the far country comes before all but what somebody waits for, and no spot waits for it', () => {
  const far = { file: 'far', wide: true }, s = createSquares([far, ...row(3)], on, () => 0); s.prioritize(320, 0); assert.equal(s.next(EYE, ROUND).file, '2'); s.came(s.next({ x: 320, z: 0 }, ROUND)); assert.deepEqual(s.left.map(f => f.file), ['0', '1', '2']);
  const t = createSquares([far, ...row(1)], on, () => 0); t.came(t.next(EYE)); assert.ok(!t.isReady(0, 0)); t.came(t.next(EYE)); assert.ok(t.isReady(0, 0)); t.failed(far); assert.ok(t.isReady(0, 0));
});

test('a spot is ready when its squares stand; one that failed again and again counts as loaded, and is asked for after growing waits', () => {
  let t = 0; const [a] = row(1), s = createSquares([a], on, () => t); assert.ok(s.isReady(900, 0), 'no square there: nothing to wait for'); assert.ok(!s.isReady(0, 0)); assert.ok(!s.isLoaded(0, 0)); assert.ok(!s.settled);
  for (let i = 1; i <= SETTLE_FAILS; i++) { assert.ok(!s.isLoaded(0, 0)); assert.equal(s.next(EYE), a, `try ${i}`); s.failed(a); assert.equal(s.next(EYE), null); t += 2 ** (i - 1) * 5000; }
  assert.ok(s.settled && s.isLoaded(0, 0)); assert.ok(!s.isReady(0, 0)); assert.deepEqual(s.left, [a]); assert.equal(s.next(EYE), a); s.came(a); assert.ok(s.isReady(0, 0)); assert.deepEqual(s.left, []);
  let asked = 0; s.onAsk(() => { asked++; }); s.prioritize(0, 0); assert.equal(asked, 0, 'it is in');
});

test('spots asked for in one go are all known before the first line takes a square, and the first spot has the first line', () => {
  const s = createSquares(row(5), on, () => 0), got = []; s.onAsk(() => { for (let q; got.length < 4 && (q = s.next(EYE, 0)); ) got.push(q.file); });
  s.inTurn([[480, 0], [320, 0], [640, 0]]); assert.deepEqual(got, ['3', '2', '4']);
});

test('a square that fails comes back after its wait, and the others come meanwhile', () => quiet(async () => {
  let t = 0, n = 0, rests = 0; const s = createSquares(row(3), on, () => t), seen = [], { did, fill } = lines(s, { load: async f => { seen.push(f.file); if (!n++) throw new Error('no'); return f; }, rested: () => { rests++; } });
  fill(); await settle(); assert.deepEqual(did, ['add 1', 'add 2']); assert.equal(rests, 1); fill(); await settle(); assert.deepEqual(seen, ['0', '1', '2']);
  t = 5000; fill(); await settle(); assert.deepEqual(did, ['add 1', 'add 2', 'add 0']); assert.ok(s.isReady(0, 0)); assert.equal(rests, 2);
}));

test('no square comes in while a film leads out of the town; "Go back" brings the rest, and a town that is left gets no more', async () => {
  const begin = () => {
    const c = { halt: null, here: true, come: [] }; c.squares = createSquares(row(5), on);
    Object.assign(c, lines(c.squares, { lines: 2, held: () => c.halt, wanted: () => c.here, load: f => new Promise(r => { c.come.push(() => r(f)); }) }));
    c.next = async () => { c.come.splice(0).forEach(f => f()); await settle(); }; c.stop = () => { let go; c.halt = new Promise(r => { go = r; }); return () => { c.halt = null; go(); c.fill(); }; };
    c.fill(); return c;
  };
  const c = begin(); await settle(); await c.next(); assert.deepEqual(c.did, ['add 0', 'add 1']);
  let resume = c.stop(); await c.next(); c.fill(); assert.deepEqual(c.did, ['add 0', 'add 1'], 'what was on its way waits too'); assert.equal(c.come.length, 0, 'and nothing more is asked for');
  resume(); await settle(); assert.deepEqual(c.did.slice(2), ['add 2', 'add 3'], 'the visitor went back'); await c.next(); assert.equal(c.did.length, 5); assert.deepEqual(c.squares.left, []);
  const d = begin(); await settle(); resume = d.stop(); await d.next(); d.here = false; resume(); await settle(); assert.deepEqual(d.did, []); // the campus is shown
});

test('a square that is dressed and does not get to stand is dropped: the visitor left between the two, or dressing failed', () => quiet(async () => {
  const run = async o => { let here = true, t = 0; const c = lines(createSquares(row(1), on, () => t), { wanted: () => here, dress: r => { c.did.push(`dress ${r}`); o(() => { here = false; }); } }); c.fill(); await settle(); t = 5000; c.fill(); await settle(); return c.did; };
  assert.deepEqual(await run(() => {}), ['dress 0', 'add 0']); assert.deepEqual(await run(leave => leave()), ['dress 0', 'drop 0']);
  let n = 0; assert.deepEqual(await run(() => { if (!n++) throw new Error('no'); }), ['dress 0', 'drop 0', 'dress 0', 'add 0']);
}));

test('each piece of a square has a turn of its own; one that is not wanted any more ends between two pieces and is dropped', async () => {
  for (const stop of [Infinity, 2]) {
    let turns = 0, here = true; const pieces = [], c = lines(createSquares(row(1), on), { wanted: () => here, apart: async job => { turns++; return job(); }, dress: async (r, turn) => { for (const k of ['a', 'b', 'c']) await turn(() => { pieces.push(k); if (pieces.length === stop) here = false; }); } });
    c.fill(); await settle(); assert.deepEqual([...pieces, ...c.did], stop === 2 ? ['a', 'b', 'drop 0'] : ['a', 'b', 'c', 'add 0']); assert.equal(turns, stop === 2 ? 3 : 4);
  }
});

test('the dressing of a square does not begin behind a film, nor when the town is not wanted any more', async () => {
  for (const stays of [true, false]) {
    let free, film = null, here = true; const c = lines(createSquares(row(1), on), { held: () => film, wanted: () => here, unpack: async f => { film = new Promise(done => { free = () => { film = null; done(); }; }); return f.file; }, dress: r => { c.did.push(`dress ${r}`); } });
    c.fill(); await settle(); assert.deepEqual(c.did, [], 'the film plays'); here = stays; free(); await settle(); assert.deepEqual(c.did, stays ? ['dress 0', 'add 0'] : ['drop 0']);
  }
});

test('a phone lends the squares that nobody near needs, and has them again before the visitor is there', () => {
  let t = 0; const list = row(6), s = createSquares(list, on, () => t), idle = x => s.idle({ x, z: 0 }).map(q => q.file); for (const q of list) s.came(q);
  assert.deepEqual(idle(0), ['3', '4', '5'], 'farther than LET'); assert.deepEqual(s.idle(EYE, { x: 500, z: 0 }).map(q => q.file), [], 'nor what a walker stands on while the view waits for another place'); assert.equal(400 - LET, 120); for (const q of s.idle(EYE)) s.lend(q); assert.deepEqual(idle(0), []); assert.deepEqual(s.left, [], 'they stand');
  assert.ok(!s.isReady(480, 0)); assert.ok(!s.isLoaded(480, 0), 'nobody walks there yet'); assert.equal(s.next(EYE), null, 'farther than WALLS');
  assert.equal(s.next({ x: 400 - WALLS, z: 0 }), null); assert.equal(s.next({ x: 401 - WALLS, z: 0 }).file, '3'); assert.ok(WALLS < LET, 'a step back and forth brings and lends nothing');
  assert.ok(!s.lostNear(399, 0, 2)); s.failed(list[3]); assert.ok(s.lostNear(399, 0, 2)); assert.ok(!s.lostNear(390, 0, 2)); assert.ok(s.stands(list[3])); assert.equal(s.next({ x: 480, z: 0 }).file, '4', 'the one that failed waits'); t = 5000; assert.equal(s.next({ x: 480, z: 0 }).file, '3'); s.came(list[3]); assert.ok(s.isReady(480, 0));
});

test('an errand waits for the square under its spot and for those round it that are out, and keeps them until the next', async () => {
  const list = row(7), s = createSquares(list, on, () => 0), told = [], bring = (x, r, o) => { const n = told.push(undefined) - 1; s.bring(x, 0, r, o).then(ok => { told[n] = ok; }); return n; };
  for (const q of list.slice(0, 6)) s.came(q); assert.equal(await s.bring(0, 0, 100), true); for (const i of [3, 4, 5]) s.lend(list[i]);
  let woken = 0; s.onAsk(() => { woken++; }); const a = bring(800, 100); assert.equal(woken, 1); assert.equal(s.next(EYE), list[5], 'where the visitor will stand comes first'); assert.equal(s.next(EYE), list[4]); assert.equal(s.next(EYE, 0), null, 'the seventh never came: its plain ground holds nobody up');
  s.came(list[5]); await settle(); assert.equal(told[a], undefined); s.came(list[4]); await settle(); assert.equal(told[a], true);
  assert.deepEqual(s.idle(EYE), [], 'the errand needs them'); await s.bring(0, 0); assert.deepEqual(s.idle(EYE), [list[4], list[5]]);
  s.lend(list[4]); const d = bring(640, 0); assert.equal(s.next(EYE), list[4]); s.failed(list[4]); assert.equal(s.next(EYE, 0), null, 'it waits'); s.again(); assert.equal(s.next(EYE), list[4], 'the network is back'); s.came(list[4]); await settle(); assert.equal(told[d], true); await s.bring(0, 0);
  const b = bring(960, 0); assert.equal(s.next(EYE), list[6]); s.failed(list[6]); await settle(); assert.equal(told[b], undefined, 'it is tried again'); s.came(list[6]); await settle(); assert.equal(told[b], true);
});

test('what an errand has so far stays until the rest of it is there, also when another one begins', async () => {
  const list = row(7), s = createSquares(list, on, () => 0); for (const q of list) s.came(q); for (const i of [4, 5]) s.lend(list[i]);
  let said; s.bring(800, 0, 100).then(ok => { said = ok; }); assert.equal(s.next(EYE), list[5]); s.came(list[5]); await settle(); assert.equal(said, undefined);
  await s.bring(0, 0); assert.ok(!s.idle(EYE).some(q => [list[4], list[5], list[6]].includes(q)), 'the first errand still needs them'); assert.equal(s.next(EYE), list[4]); s.came(list[4]); await settle(); assert.equal(said, true);
  assert.ok(s.idle(EYE).includes(list[5]), 'it is over');
});

test('an errand to a place that does not come ends: at once without a network, else after the second failure', async () => {
  let t = 0; const [a, b] = row(2), s = createSquares([a, b], on, () => t), fail = () => { t += 5000; s.failed(s.next(EYE)); }; s.came(a); s.lend(a); let said;
  s.bring(0, 0).then(ok => { said = ok; }); fail(); await settle(); assert.equal(said, undefined); fail(); await settle(); assert.equal(said, false); assert.ok(s.stands(a));
  for (const x of [0, 160]) { said = undefined; s.bring(x, 0, 0, { offline: () => true }).then(ok => { said = ok; }); fail(); await settle(); assert.equal(said, false, `at ${x}`); }
});

test('a square that fails holds nobody up who stands beside it, and no later errand waits longer for it', async () => {
  let t = 0; const [a, b] = row(2), s = createSquares([a, b], on, () => t), ask = (x, o) => { const e = {}; s.bring(x, 0, 120, o).then(ok => { e.said = ok; }); return e; }; for (const q of [a, b]) { s.came(q); s.lend(q); }
  const miss = q => { const f = s.next(EYE); assert.equal(f, q); s.failed(f); }, first = ask(0); assert.equal(s.next(EYE), a); s.came(a); miss(b); await settle(); assert.equal(first.said, undefined); t += 5000; miss(b); await settle(); assert.equal(first.said, true, 'its own ground is there');
  for (let i = 0; i < 4; i++) { const e = ask(160); miss(b); t += 5000; miss(b); await settle(); assert.equal(e.said, false, `press ${i}: two tries, 5 s apart`); }
  const again = ask(160, { repeat: true }); await settle(); assert.equal(again.said, false, 'at once'); assert.equal(s.next(EYE), null, 'it waits for its turn'); t += 10000; const last = ask(160, { repeat: true }); assert.equal(s.next(EYE), b); s.came(b); await settle(); assert.equal(last.said, true);
});

test('who waits for a square is let go when the visitor leaves the town', async () => {
  const [a] = row(1), s = createSquares([a], on, () => 0); let said; s.came(a); s.lend(a); s.bring(0, 0).then(ok => { said = ok; }); assert.equal(s.next(EYE), a); await settle(); assert.equal(said, undefined);
  s.end(); await settle(); assert.equal(said, null); assert.equal(await s.bring(0, 0), null);
});

test('after a lost graphics context what was out comes whole again, also when its points were on their way', () => quiet(async () => {
  const list = row(4), s = createSquares(list, on, () => 0), put = []; for (const q of list) s.came(q); s.lend(list[2]); s.lend(list[3]); let give; const c = lines(s, { eye: () => ({ x: 320, z: 0 }), load: f => new Promise(r => { give = () => r(f); }), points: r => put.push(r) });
  c.fill(); await settle(); assert.deepEqual(s.fell().map(q => q.file), ['2', '3']); assert.deepEqual(s.left.map(q => q.file), ['2', '3']); give(); await settle(); assert.deepEqual(put, []); assert.deepEqual(c.did, ['add 2']); give(); await settle(); assert.deepEqual(c.did, ['add 2', 'add 3']); assert.deepEqual(s.left, []);
  s.lend(list[2]); c.fill(); await settle(); give(); await settle(); assert.deepEqual(put, ['2'], 'one that stands gets its points alone'); assert.equal(c.did.length, 2); assert.ok(s.isReady(320, 0));
  assert.deepEqual(s.fell(q => q !== list[2]), [list[2]], 'its places are back, and the rest was on the chip alone'); assert.deepEqual(s.left, [list[2]]); assert.ok(!s.isReady(320, 0)); assert.ok(s.isReady(0, 0));
}));

test('a square that has never stood and does not come is told; one that stands and is out is not', async () => {
  const list = row(2), s = createSquares(list, on, () => 0), told = [], { fill } = lines(s, { load: async () => { throw new Error('offline'); }, missed: f => told.push(f.file) });
  s.came(list[1]); s.lend(list[1]); await quiet(async () => { fill(); await new Promise(r => setTimeout(r, 20)); });
  assert.deepEqual(told, ['0']);
});
