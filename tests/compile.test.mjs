import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compileReady } from '../viewer/compile.js';

// A renderer stand-in: compile returns the materials still compiling; properties.get gives each one's program.
function stand(programs, { throws = false } = {}) {
  const props = new Map(Object.entries(programs));
  return {
    compile() { if (throws) throw new Error('lost context'); return new Set(props.keys()); },
    properties: { get: m => props.get(m) ?? {} },
    drop(m) { props.delete(m); },
  };
}
const steps = () => { const q = []; return { wait: f => q.push(f), run: () => { while (q.length) q.shift()(); }, q }; };

test('resolves once every program is ready', async () => {
  let ready = false;
  const r = stand({ a: { currentProgram: { isReady: () => true } }, b: { currentProgram: { isReady: () => ready } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 });
  assert.equal(s.q.length, 1, 'still waiting on b');
  ready = true; s.run();
  assert.equal(await p, 0);
});

test('#222: a material whose program has gone (tile unloaded) settles instead of throwing in the timer', async () => {
  const r = stand({ a: { currentProgram: { isReady: () => false } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: s.wait, now: () => 0 });
  r.drop('a'); // properties.get now gives an empty object: no currentProgram
  s.run();
  assert.equal(await p, 0);
  const broken = stand({ a: { currentProgram: { isReady: () => { throw new TypeError('gone'); } } } });
  assert.equal(await compileReady(broken, {}, {}, null, { wait: s.wait, now: () => 0 }), 0);
});

test('settles after the time limit with the count still compiling, and on a failed compile', async () => {
  let t = 0;
  const r = stand({ a: { currentProgram: { isReady: () => false } } });
  const s = steps();
  const p = compileReady(r, {}, {}, null, { wait: f => { t += 10; s.wait(f); }, now: () => t, limit: 50 });
  s.run();
  assert.equal(await p, 1);
  assert.equal(await compileReady(stand({}, { throws: true }), {}, {}), 0);
});
