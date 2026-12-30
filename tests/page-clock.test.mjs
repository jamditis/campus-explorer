// tools/viewer-test/lib.mjs pageClock: the limits of the smoke test count only time in which the page answers.
import test from 'node:test';
import assert from 'node:assert/strict';
import { pageClock } from '../tools/viewer-test/lib.mjs';

test('a held thread uses one second of a limit, and a wait in vain ends', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'setTimeout'] });
  let now = 0; t.mock.method(performance, 'now', () => now); globalThis.window = {}; t.after(() => { delete globalThis.window; });
  const pass = async ms => { now += ms; t.mock.timers.tick(100); for (let i = 0; i < 5; i++) await null; };
  pageClock(); const { __answered: answered, __within: within } = window;
  let there = null; const late = within(5, () => there);
  await pass(40000); assert.equal(answered(), 1000); // one picture of 40 s
  there = 'on'; await pass(100); assert.equal(await late, 'on');
  let ended = 'no'; within(5, () => false).then(got => { ended = got; });
  for (let i = 0; i < 49; i++) await pass(100);
  assert.equal(ended, 'no'); await pass(100); await pass(100); assert.equal(ended, null);
});
