// What only Screech does (avatar.js loads this with them): the eye that goes first and blinks, the mouth with its tongue, the wobble after a run,
// and now and then, while they stand, a look the wrong way and a scratch at the belly. All of it is their look: where they stand is the walker's.
import { clamp, ease, half, smooth } from './avatar-math.js';

const WOBBLE_S = 1.15, FIDGET_S = 3.4; // their clips "stop" and "fidget" (tools/walker/screech.py)
const WIDE = 0.95; // rad the lid goes up while they hold their breath
const LID = 0.2, SHUT = 1.6, BLINK_S = 0.42; // rad their lid hangs, and is down when it is shut
const GASP_S = 0.9; // the mouth stays open while the air and the screech come out
const HIDDEN = 1e-3; // the size of a mouth that is not open: no triangle of it is seen
const FULL = { hips: [1.22, 1.3, 1.25], spine1: [1.5, 1.3, 1.45], belly: [1.05, 1.02, 1.12], neck: [0.62, 0.68, 0.62], cheek: 2, arm: 0.55, foot: 0.82 }, FILL = 9, EMPTY = 7; // how round they are with their breath held, and how fast it goes in and out (1/s)
const RAN = 4, RAN_S = 0.8, STOPS = 1.2; // m/s from which a stop makes them wobble, how long they remember it, and the m/s where the stop begins

/** `bone`: their bones. `wake`: asks for a frame when they want to fidget; false when nobody would see it. */
export function createScreech(bone, wake) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let full = 0, push = 0, gasp = 0; // the breath they hold, how fast it changes, and s left of letting it go
  let open = 0, ran = 0, wobble = 1, fidget = 1, some = 0, blink = 1, next = 2.5, timer = 0, busy = false, last = 0, was = 0, off = false;
  const later = () => { clearTimeout(timer); timer = calm.matches ? 0 : setTimeout(() => { if (calm.matches) return; if (wake()) { fidget = 0; blink = 1; next = 0.3; } else later(); }, 15000 + 5000 * Math.random()); };

  /** As round as `k`: 0 as they are, 1 full of air; a little more or less as it wobbles. */
  function swell(k) {
    const to = (n, [x, y, z]) => bone[n].scale.set(1 + (x - 1) * k, 1 + (y - 1) * k, 1 + (z - 1) * k);
    for (const n of ['hips', 'spine1', 'belly', 'neck']) to(n, FULL[n]);
    for (const s of ['L', 'R']) { bone[`cheek${s}`].scale.setScalar(1 + (FULL.cheek - 1) * k); bone[`arm${s}`].scale.setScalar(1 + (FULL.arm - 1) * k); bone[`foot${s}`].scale.setScalar(1 + (FULL.foot - 1) * k); }
  }
  /** In with one gulp that goes a little too far, and out at once with a gasp; with reduced motion they are round, or not, without the wobble. */
  function breathe(dt, hold) {
    if (!hold && full === 0) { gasp = Math.max(0, gasp - dt); return; }
    const to = hold ? 1 : 0; if (!hold && full > 0.5 && gasp === 0) gasp = GASP_S; gasp = Math.max(0, gasp - dt);
    if (calm.matches || !(dt > 0)) { full = to; push = 0; } else {
      const rate = hold ? FILL : EMPTY * 1.6, soft = hold ? 0.45 : 0.6; // a spring: under 1 it swings past
      for (let left = Math.min(dt, 0.1); left > 1e-6; left -= 1 / 120) { const h = Math.min(left, 1 / 120); push += ((to - full) * rate * rate - 2 * soft * rate * push) * h; full += push * h; }
      if (Math.abs(to - full) < 2e-3 && Math.abs(push) < 0.02) { full = to; push = 0; }
    }
    swell(full);
  }

  return {
    get busy() { return busy; },
    /** The clips that play over their standing pose now, each with its share and its time, 0 to 1. */
    clips(dt, { speed, grounded }) {
      const slows = speed < STOPS && speed <= was + 1e-3, going = !grounded || (speed > 0.15 && !slows); was = speed; clearTimeout(timer); // the walker runs out over half a second
      if (speed > RAN) ran = RAN_S; else ran = Math.max(0, ran - dt);
      if (going) { fidget = 1; off = wobble < 1; } else if (ran > 0 && speed < STOPS) { ran = 0; off = false; wobble = calm.matches ? 1 : 0; }
      if (wobble < 1) wobble = Math.min(1, wobble + dt * (off ? 4 : 1 / WOBBLE_S));
      if (fidget < 1) fidget = Math.min(1, fidget + dt / FIDGET_S);
      some += ((fidget < 1 ? 1 : 0) - some) * ease(10, dt); if (some < HIDDEN) some = 0;
      const swung = wobble < 1 ? (off ? 1 - wobble : 1) * smooth(0, 0.08, wobble) : 0;
      return { stop: [swung, wobble], fidget: [some, fidget] };
    },
    /** The face and the breath, after the clips. `soar`: they float on it. `ahead`: how far the eye still has to go to where they look (rad). */
    face(dt, { pace, air, soar = false, ahead }) {
      breathe(dt, soar);
      const want = soar ? 0 : gasp > 0 ? 1 : Math.max(smooth(3.2, 5, pace), air, wobble < 0.5 ? 1 : 0);
      open += (want - open) * ease(want > open ? 14 : 7, dt || 1); if (Math.abs(want - open) < 0.01) open = want;
      for (const n of ['mouth', 'tongue']) bone[n].scale.setScalar(Math.max(HIDDEN, open));
      const moving = pace > 0 || air > 0 || fidget < 1 || wobble < 1;
      if (blink < 1) blink = Math.min(1, blink + dt / BLINK_S); else if (moving && (next -= dt) <= 0) { blink = 0; next = 2.5 + 3 * Math.random(); }
      const down = blink < 1 ? smooth(0, 0.4, blink) * (1 - smooth(0.5, 1, blink)) : 0;
      const look = fidget < 1 ? 0.3 * smooth(0, 0.1, fidget) * (1 - smooth(0.3, 0.45, fidget)) - 0.2 * smooth(0.4, 0.5, fidget) * (1 - smooth(0.75, 0.9, fidget)) : 0;
      last += (clamp(half(ahead) * 0.7, -0.4, 0.4) + look - last) * ease(16, dt || 1); if (Math.abs(last) < HIDDEN) last = 0;
      bone.eye.rotation.set(0, last, 0); bone.lid.rotation.set(-(LID + (SHUT - LID) * down) + WIDE * Math.min(1, full) * (1 - down), 0, 0);
      busy = full !== 0 || gasp > 0 || open !== want || blink < 1 || fidget < 1 || wobble < 1 || some > 0 || (last !== 0 && ahead === 0);
    },
    /** They have come to rest: from here on the clock runs to their next fidget. */
    rest: later,
    /** They are set down somewhere else, or are taken off. */
    reset() { clearTimeout(timer); open = ran = last = some = was = full = push = gasp = 0; swell(0); off = false; wobble = fidget = blink = 1; busy = false; },
  };
}
