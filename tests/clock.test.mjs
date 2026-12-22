import test from 'node:test';
import assert from 'node:assert/strict';
import { createClock, STEP_MS } from '../viewer/clock.js';

const MIN = 60000;
/** The app as clock.js sees it, at `t`. */
function stage(t) {
  const on = [], a = {
    t: Date.parse(t), covered: false, times: [],
    on(k, f) { on.push(f); }, frame(ms = 0) { a.t += ms; for (const f of on) f({}); },
    setTime(date, { preset = false, live = false } = {}) { a.time = { date, preset, live }; a.times.push(a.time); },
    resetTime() { a.setTime(new Date(0), { preset: true }); },
  };
  Object.assign(a, createClock(a, { now: () => a.t }));
  return a;
}

test('the sun follows the clock, a step a minute, and rests while the loading screen is up', () => {
  const a = stage('2026-12-22T17:00:00Z'); a.followTime(); assert.deepEqual([a.time.live, a.time.preset, a.time.date.getTime()], [true, false, a.t]);
  a.frame(STEP_MS / 2); assert.equal(a.times.length, 1); a.frame(STEP_MS / 2); assert.equal(a.times.length, 2); assert.equal(a.time.date.getTime(), a.t);
  a.covered = true; a.frame(9 * STEP_MS); assert.equal(a.times.length, 2); a.covered = false; a.frame(); assert.equal(a.time.date.getTime(), a.t, 'and catches up, as after a hidden tab');
});
test('a time someone chose stands still, and each kind of time is put back as it was', () => {
  const a = stage('2026-12-22T17:00:00Z'), noon = new Date('2026-06-21T16:00:00Z');
  a.setTime(noon); const chosen = a.time; a.frame(5 * STEP_MS); assert.equal(a.time, chosen); a.resetTime(); const preset = a.time; a.frame(5 * STEP_MS); assert.equal(a.time, preset);
  a.followTime(); const live = a.time; a.t += 20 * MIN;
  a.putTime(chosen); assert.deepEqual([a.time.date, a.time.live, a.time.preset], [noon, false, false]); a.putTime(preset); assert.equal(a.time.preset, true);
  a.putTime(live); assert.deepEqual([a.time.live, a.time.date.getTime()], [true, a.t], 'live is the time it is now, not the time it was');
});
