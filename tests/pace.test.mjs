import { test } from 'node:test';
import assert from 'node:assert/strict';
import { STEPS, ratesOf, atRest, createAsker, createPace, createTicker } from '../viewer/pace.js';

const near = (a, b, by, what) => assert.ok(Math.abs(a - b) <= by, `${what ?? ''} ${a} is not ${b}`);

/**
 * A device in simulated time: a screen of `hz` and a frame that takes `fixed` ms and `pix` ms for all its pixels. Each may
 * be a function of the time in seconds, as `moves(s)` is: whether the camera moves then, and `glides(s)`: without a hand.
 * The next callback comes at the first refresh after the frame is done; with `queue` one frame may wait behind another, so
 * a frame a little too long is late only now and then.
 */
function device({ hz = 60, fixed = 4, pix = 4, moves = () => true, glides = () => false, pace = createPace(), queue = false }) {
  const at = (v, s) => (typeof v === 'function' ? v(s) : v); let ms = 0, rate = pace.interval, owed = 0;
  const d = { pace, pictures: [], runs: [], settles: [], resizes: 0, rates: 0,
    run(seconds) {
      const end = ms + seconds * 1000, from = d.pictures.length;
      while (ms < end) {
        const s = ms / 1000, beat = 1000 / at(hz, s); let cost = 0;
        if (pace.due(ms)) {
          const moved = moves(s), settle = pace.view(ms, moved, glides(s));
          d.runs.push(ms); if (settle) d.settles.push(ms);
          if (moved || settle) {
            const k = pace.scale; if (k !== (d.pictures.at(-1)?.k ?? 1)) d.resizes++;
            pace.drew(); d.pictures.push({ at: ms, k }); cost = at(fixed, s) + at(pix, s) * k * k;
          }
          if (Math.abs(pace.interval - rate) > 4) { d.rates++; rate = pace.interval; }
        }
        let n = Math.max(1, Math.ceil(cost / beat - 1e-6));
        if (queue) { owed = Math.max(0, owed + cost - beat); n = 1 + Math.floor(owed / beat + 1e-6); owed -= (n - 1) * beat; }
        ms += n * beat;
      }
      return d.pictures.slice(from);
    } };
  return d;
}
const gaps = list => list.slice(1).map((p, i) => p.at - list[i].at);
/** How many of the steps from picture to picture change their length by more than a millisecond. */
const uneven = list => { const g = gaps(list); return g.slice(1).filter((v, i) => Math.abs(v - g[i]) > 1).length / g.length; };
const rate = list => 1000 * (list.length - 1) / (list.at(-1).at - list[0].at);

test('the even rates of a screen, from about 60 a second down to about 30', () => {
  const fps = hz => ratesOf(1000 / hz).map(k => Math.round(hz / k));
  assert.deepEqual(fps(60), [60, 30]);
  assert.deepEqual(fps(120), [60, 40, 30]);
  assert.deepEqual(fps(90), [90, 45, 30]);
  assert.deepEqual(fps(144), [72, 48, 36, 29]);
  assert.deepEqual(fps(75), [75, 38]);
  assert.deepEqual(fps(30), [30]); // a phone that saves power
});

test('a 60 Hz screen: every refresh, as before', () => {
  const d = device({ hz: 60 }), seen = d.run(5);
  near(rate(seen), 60, 0.5); assert.equal(uneven(seen), 0); assert.equal(seen.length, d.runs.length);
  assert.deepEqual([d.resizes, d.rates], [0, 0]);
});

test('a 120 Hz screen: an even 60, where every refresh gave steps of two lengths', () => {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const d = device({ hz: 120, fixed: () => 6 + 8 * rnd(), pix: 0 }); d.run(1);
  const seen = d.run(10);
  near(rate(seen), 60, 0.5); assert.equal(uneven(seen), 0); assert.equal(d.resizes, 0);
});

test('a 90 Hz screen: 90 while the device keeps up, else an even 45 at full resolution', () => {
  const fast = device({ hz: 90, fixed: 6, pix: 2 }); near(rate(fast.run(5)), 90, 1); assert.equal(uneven(fast.run(5)), 0);
  const slow = device({ hz: 90, fixed: 6, pix: 9 }); slow.run(4);
  const seen = slow.run(4); near(rate(seen), 45, 0.5); assert.equal(uneven(seen), 0);
  assert.equal(slow.resizes, 0, 'no softer picture for a rate over 80');
  const more = device({ hz: 90, fixed: 6, pix: 20 }); more.run(15); near(rate(more.run(3)), 45, 0.5); assert.ok(more.pace.step > 0, 'but for one over 40');
});

test('144 and 165 Hz: every second refresh', () => {
  near(rate(device({ hz: 144 }).run(5)), 72, 2); near(rate(device({ hz: 165 }).run(5)), 82.5, 2);
});

test('a screen that changes its own rate: a phone goes to 120 at a touch and back to 60', () => {
  const d = device({ hz: s => (s % 4 < 2 ? 60 : 120) }); d.run(4);
  const seen = d.run(12); near(rate(seen), 60, 1.5);
  assert.ok(gaps(seen).every(g => g < 25.1), `the longest step: ${Math.max(...gaps(seen))} ms`);
  assert.deepEqual([d.resizes, d.rates], [0, 0]);
  // at rest it showed 60, and no frame is ever shorter than a refresh of 60: steps of one and a half say that it is 120 now
  const slow = device({ hz: s => (s < 1 ? 60 : 120), fixed: 23, pix: 0, moves: s => s > 1 }); slow.run(9);
  near(slow.pace.refresh, 8.3, 0.1); assert.equal(uneven(slow.run(3)), 0);
});

test('slow frames say nothing about the screen: a device that never holds 60 is still measured against it', () => {
  const pace = createPace(); device({ hz: 60, fixed: 50, pix: 0, pace }).run(10);
  near(pace.refresh, 16.7, 0.1);
  const still = createPace(); device({ hz: 120, moves: () => false, pace: still }).run(1); // at rest the ticks are the screen's own
  near(still.refresh, 8.3, 0.1); near(still.interval, 16.7, 0.1);
  const saver = createPace(); device({ hz: 30, fixed: 4, pix: 0, moves: s => s > 1, pace: saver }).run(6); // a phone that saves power shows 30
  near(saver.interval, 33.3, 0.1); assert.equal(saver.step, 0);
});

test('a browser that gives a late frame its own time and the next one the time of the screen: the short gap is not a refresh', () => {
  const pace = createPace(); let t = 0;
  for (let i = 0; i < 400; i++) { t += i % 2 ? 5.1 : 28.2; assert.ok(pace.due(t)); pace.arrived(); pace.view(t, true); pace.drew(); }
  near(pace.refresh, 16.7, 0.1); near(pace.interval, 16.7, 0.1);
});

test('too many pixels: a lower step of the resolution holds 60, and it stays', () => {
  const d = device({ hz: 60, fixed: 6, pix: 20 }); // 26 ms: 30 to 50 a second, and no reaction before
  d.run(9); const seen = d.run(3);
  near(rate(seen), 60, 1); assert.ok(d.pace.step > 0); assert.ok(seen.every(p => STEPS.includes(p.k)));
  const was = d.resizes; d.run(300);
  assert.ok(d.resizes - was <= 24, `${d.resizes - was} changes of the surface in five minutes of motion`);
  assert.ok(rate(d.run(60)) > 58);
});

test('a hitch four times a second, as the trees and shadows follow the view: 60 stays 60, and the picture sharp', () => {
  // two late frames of thirty. Neither a lower resolution nor half the rate takes them away
  let next = 0; const beat = long => s => { if (s < next) return 6; next = s + 0.25; return 6 + long; };
  for (const long of [15, 40]) {
    next = 0; const d = device({ hz: 60, fixed: beat(long), pix: 2 }); d.run(300);
    assert.equal(d.rates, 0, `${long} ms: ${d.rates} changes of the rate`);
    const soft = d.pictures.filter(p => p.k < 1).length / d.pictures.length; assert.ok(soft < 0.03, `${long} ms: ${soft} of the pictures softer`);
    assert.ok(d.resizes <= 10, `${long} ms: ${d.resizes} changes of the surface in five minutes`);
  }
});

test('late frames now and then without a beat, one of ten: not half the rate for them', () => {
  let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const hz of [60, 120]) { const d = device({ hz, fixed: () => 6 + (rnd() < 0.1 ? 22 : 0), pix: 2 }); assert.ok(rate(d.run(120)) > 50, `${hz} Hz`); assert.ok(d.pictures.filter(p => p.k < 1).length < d.pictures.length * 0.25); }
});

test('a little too many pixels: a late frame now and then goes with one lower step, and it stays', () => {
  const d = device({ hz: 60, fixed: 6, pix: 12.5, queue: true }), first = d.run(1); assert.ok(uneven(first) > 0.1);
  d.run(3); const seen = d.run(4); assert.equal(uneven(seen), 0); assert.ok(seen.every(p => p.k === 0.85));
  const was = d.resizes; d.run(300); assert.ok(d.resizes - was <= 24, `${d.resizes - was} changes of the surface in five minutes`);
});

test('after hitches that no resolution helps, a view too heavy for the graphics chip still gets a lower one', () => {
  let next = 0; const d = device({ hz: 60, fixed: s => { if (s < next) return 6; next = s + 0.25; return 21; }, pix: s => (s < 12 ? 2 : 20) }); d.run(12); assert.equal(d.pace.step, 0);
  d.run(4); assert.ok(d.pace.step > 0); near(d.pace.interval, 16.7, 0.1);
});

test('a tab that was hidden in the middle of a movement: the pause is no stretch of good movement', () => {
  const pace = createPace(), d = device({ hz: 60, fixed: 26, pix: 1, pace }); d.run(5); near(pace.interval, 33.3, 0.1);
  const run = pace.due; let slept = 0; pace.due = t => run(t + slept); const see = pace.view; pace.view = (t, ...a) => see(t + slept, ...a);
  for (let i = 0; i < 3; i++) { slept += 600000; d.run(1); near(pace.interval, 33.3, 0.1); }
});

test('the processor is the limit: the resolution goes back up at once, and the rate goes to an even 30', () => {
  const d = device({ hz: 60, fixed: 26, pix: 1 }); // no resolution helps
  d.run(6); const seen = d.run(3);
  assert.ok(seen.every(p => p.k === 1), 'not softer for nothing'); near(rate(seen), 30, 0.5); assert.equal(uneven(seen), 0);
  const soft = d.pictures.filter(p => p.k < 1); assert.ok(soft.length < 100, `${soft.length} softer pictures while it was tried`);
});

test('slower than 30 whatever is tried: as sharp as can be, and calm', () => {
  const d = device({ hz: 60, fixed: 36, pix: 3 }); d.run(8); // half the resolution for good before
  const was = d.resizes, seen = d.run(20); assert.ok(seen.filter(p => p.k === 1).length > seen.length * 0.9);
  assert.ok(d.resizes - was <= 2);
});

test('a 120 Hz phone that needs 20 ms: an even 40 or better, not steps of 17 and 25', () => {
  const d = device({ hz: 120, fixed: 18, pix: 2 }); d.run(6);
  const seen = d.run(3); near(rate(seen), 40, 0.5); assert.equal(uneven(seen), 0); assert.ok(seen.every(p => p.k === 1));
});

test('no swinging: ten minutes at a load that sits on the edge change little, and less and less', () => {
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const [fixed, pix] of [[15, 2.5], [6, 11.5], [30, 4], [12, 9]]) {
    const d = device({ hz: 60, fixed: () => fixed + 1.5 * rnd(), pix }); d.run(300);
    const was = [d.resizes, d.rates]; d.run(300);
    assert.ok(d.resizes - was[0] <= 24, `${fixed}+${pix}: ${d.resizes - was[0]} changes of the surface in five minutes`);
    assert.ok(d.rates - was[1] <= 12, `${fixed}+${pix}: ${d.rates - was[1]} changes of the rate in five minutes`);
  }
});

test('a view that gets lighter gets its 60 and its full resolution back', () => {
  const d = device({ hz: 60, fixed: 6, pix: s => (s < 20 ? 40 : 6) }); d.run(20); assert.ok(d.pace.step > 0);
  d.run(90); assert.equal(d.pace.step, 0); near(rate(d.run(3)), 60, 0.5);
  const c = device({ hz: 60, fixed: s => (s < 20 ? 28 : 8), pix: 1 }); c.run(20); near(c.pace.interval, 33.3, 0.1);
  c.run(60); near(rate(c.run(3)), 60, 0.5);
});

test('from the air to eye level: a lighter view need not wait out the failures of the heavy one', () => {
  const heavy = s => (s < 200 ? 28 : 8), d = device({ hz: 60, fixed: heavy, pix: 1 }); d.run(200); near(d.pace.interval, 33.3, 0.1);
  d.pace.retry(); d.run(12); near(rate(d.run(2)), 60, 0.5);
});

test('one long frame now and then, as a tile comes in, changes nothing', () => {
  let n = 0; const d = device({ hz: 60, fixed: () => (n++ % 45 === 44 ? 90 : 6), pix: 4 }); d.run(60);
  assert.deepEqual([d.resizes, d.rates], [0, 0]);
});

test('frames in which a tile arrived do not count', () => {
  const pace = createPace(), d = device({ hz: 60, fixed: 40, pix: 0, pace }), run = pace.view;
  pace.view = (now, moved) => { pace.arrived(); return run(now, moved); };
  d.run(20); assert.deepEqual([d.resizes, d.rates], [0, 0]);
});

test('a touch of a moment does not change the surface; a longer one does, once, and once more after it', () => {
  const d = device({ hz: 60, fixed: 6, pix: 20, moves: s => s < 8 || (s > 10 && s < 10.15) || (s > 12 && s < 13) });
  d.run(9.5); assert.ok(d.pace.step > 0); assert.equal(d.pace.scale, 1);
  let was = d.resizes; const quick = d.run(2); assert.ok(quick.length > 3); assert.equal(d.resizes, was); assert.equal(d.settles.length, 2);
  was = d.resizes; const long = d.run(3); assert.equal(d.resizes - was, 2, 'down and up'); assert.equal(long.at(-1).k, 1);
});

test('a flick: the view runs out for more than a second, and stays sharp; after a long drag it stays as it was', () => {
  const d = device({ hz: 60, fixed: 6, pix: 20, moves: s => s < 8 || (s > 10 && s < 11.5) || (s > 14 && s < 16.5), glides: s => (s > 10.15 && s < 14) || s > 15.2 });
  d.run(9.9); assert.ok(d.pace.step > 0);
  let was = d.resizes; d.run(3); assert.equal(d.resizes, was);
  was = d.resizes; d.run(6); assert.equal(d.resizes - was, 2);
});

test('after a stop: one sharp picture, a quarter of a second later, and not before the hand has stopped', () => {
  const d = device({ hz: 60, moves: s => s < 1 }); d.run(2);
  assert.equal(d.settles.length, 1); near(d.settles[0] - 1000, 250, 20);
  assert.equal(d.pictures.at(-1).at, d.settles[0], 'nothing after it');
  // the events of a slow drag come every 60 ms: that is no stop
  const drag = device({ hz: 60, moves: s => s < 2 && Math.round(s * 60) % 4 === 0 }); drag.run(3);
  assert.equal(drag.settles.length, 1);
});

test('?capture: every refresh and full resolution, however slow', () => {
  const d = device({ hz: 120, fixed: 30, pix: 60, pace: createPace({ fixed: true }) }); d.run(20);
  assert.equal(d.pictures.length, d.runs.length); assert.ok(d.pictures.every(p => p.k === 1)); assert.equal(d.rates, 0);
  const light = device({ hz: 120, pace: createPace({ fixed: true }) }); near(rate(light.run(2)), 120, 1);
  const still = device({ hz: 60, moves: s => s < 1, pace: createPace({ fixed: true }) }); still.run(2); near(still.settles[0] - 1000, 0, 17);
});

test('another quality starts anew', () => {
  const d = device({ hz: 60, fixed: 26, pix: 1 }); d.run(8); assert.ok(d.pace.interval > 30);
  d.pace.reset(); near(d.pace.interval, 16.7, 0.1); assert.equal(d.pace.step, 0);
});

/** A page in simulated time: animation frames every `beat` ms, timers, and the loop on them. */
function page({ pace = createPace(), idle = () => false, beat = 1000 / 60, run = () => {} } = {}) {
  let ms = 0, id = 0, frames = [], timers = new Map(); const p = { runs: [], wakes: 0, now: () => ms };
  p.ticker = createTicker({ pace, idle, run: (now, woken) => { p.runs.push({ at: now, woken }); run(now); },
    request: fn => { frames.push(fn); }, later: (fn, wait) => { timers.set(++id, { fn, at: ms + wait }); return id; }, clear: n => timers.delete(n) });
  p.go = (seconds, at = () => {}) => {
    for (const end = ms + seconds * 1000; ms < end;) {
      const next = (Math.floor(ms / beat + 1e-6) + 1) * beat;
      for (const [n, t] of timers) if (t.at <= next) { timers.delete(n); ms = Math.max(ms, t.at); t.fn(); }
      ms = next; const list = frames; frames = []; assert.ok(list.length <= 1, 'never two loops');
      if (list.length) p.wakes++; for (const fn of list) try { fn(ms); } catch (e) { p.threw = e; }
      at(ms);
    }
  };
  p.ticker.start(); return p;
}

test('the loop sleeps while it has nothing to do, and looks at the clock often enough for what moves by it', () => {
  const p = page({ idle: now => now > 1000 }); p.go(1); assert.equal(p.wakes, 60);
  p.go(1); p.wakes = 0; p.runs = []; p.go(3);
  assert.ok(p.wakes >= 36 && p.wakes <= 48, `${p.wakes} wakes in 3 s, of 180`); assert.equal(p.wakes, p.runs.length);
  assert.ok(gaps(p.runs).every(g => g < 100), 'the longest step of time that the loop passes on');
});

test('what asks for a picture wakes the loop with the next refresh, once, and it knows that it slept', () => {
  let still = true; const p = page({ idle: () => still }); p.go(2);
  for (let i = 0; i < 20; i++) {
    p.go(0.1 + i * 0.007); still = false; const from = p.runs.length, asked = p.now(); p.ticker.rouse(); p.ticker.rouse(); p.go(0.05); still = true;
    assert.ok(p.runs[from].at - asked < 17, `${p.runs[from].at - asked} ms`); assert.equal(p.runs[from].woken, true); assert.equal(p.runs[from + 1].woken, false);
  }
  const awake = page(); awake.go(1); awake.ticker.rouse(); awake.go(0.1); assert.ok(awake.runs.every(r => !r.woken));
});

test('sleep does not change what the pace knows of the screen, and a listener that throws does not stop the loop', () => {
  const pace = createPace(), p = page({ pace, beat: 1000 / 120, idle: now => now > 2000 }); p.go(20); near(pace.refresh, 8.3, 0.1);
  const bad = page({ run: () => { throw new Error('a listener'); } }); bad.go(1); assert.equal(bad.runs.length, 60); assert.equal(bad.threw.message, 'a listener');
});
test('what moves by itself rests after 2 minutes, after 45 s on a phone, with reduced motion and a low battery, and never for want of input in a film', () => {
  for (const [lite, s] of [[false, 120], [true, 45]]) {
    assert.equal(atRest({ still: s - 1, lite }), false); assert.equal(atRest({ still: s, lite }), true);
    for (const owner of ['film', 'tour']) { assert.equal(atRest({ still: 999, lite, owner }), false); assert.equal(atRest({ still: 0, lite, owner, battery: true }), true); }
    assert.equal(atRest({ still: 0, lite, reduced: true }), true);
  }
});
test('a thing that moves by itself asks for so many pictures a second at the most, and its last change is drawn too', () => {
  let n = 0, no = false; const ask = createAsker(() => { if (no) return false; n++; return true; }, 15); let t = 0;
  for (; t < 10000; t += 1000 / 60) ask(t, true); assert.ok(n > 130 && n <= 151, `${n} in 10 s`);
  n = 0; no = true; ask(t += 100, true); no = false; ask(t += 100, false); assert.equal(n, 1, 'turned down once'); ask(t += 1000, false); assert.equal(n, 1, 'nothing has changed');
});
