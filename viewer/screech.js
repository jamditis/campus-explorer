// What only Screech does (avatar.js loads this with them): the eye that goes first and blinks, the mouth with its tongue, the wobble after a run,
// and now and then, while they stand, a look the wrong way and a scratch at the belly. All of it is their look: where they stand is the walker's.
import { clamp, ease, half, smooth } from './avatar-math.js';

const WOBBLE_S = 1.15, FIDGET_S = 3.4; // their clips "stop" and "fidget" (tools/walker/screech.py)
const LID = 0.2, SHUT = 1.6, BLINK_S = 0.42; // rad their lid hangs, and is down when it is shut
const HIDDEN = 1e-3; // the size of a mouth that is not open: no triangle of it is seen
const RAN = 4, RAN_S = 0.8, STOPS = 1.2; // m/s from which a stop makes them wobble, how long they remember it, and the m/s where the stop begins

/** `bone`: their bones. `wake`: asks for a frame when they want to fidget; false when nobody would see it. */
export function createScreech(bone, wake) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let open = 0, ran = 0, wobble = 1, fidget = 1, some = 0, blink = 1, next = 2.5, timer = 0, busy = false, last = 0, was = 0, off = false;
  const later = () => { clearTimeout(timer); timer = calm.matches ? 0 : setTimeout(() => { if (calm.matches) return; if (wake()) { fidget = 0; blink = 1; next = 0.3; } else later(); }, 15000 + 5000 * Math.random()); };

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
    /** The face, after the clips. `ahead`: how far the eye still has to go to where they look (rad). */
    face(dt, { pace, air, ahead }) {
      const want = Math.max(smooth(3.2, 5, pace), air, wobble < 0.5 ? 1 : 0);
      open += (want - open) * ease(want > open ? 14 : 7, dt || 1); if (Math.abs(want - open) < 0.01) open = want;
      for (const n of ['mouth', 'tongue']) bone[n].scale.setScalar(Math.max(HIDDEN, open));
      const moving = pace > 0 || air > 0 || fidget < 1 || wobble < 1;
      if (blink < 1) blink = Math.min(1, blink + dt / BLINK_S); else if (moving && (next -= dt) <= 0) { blink = 0; next = 2.5 + 3 * Math.random(); }
      const down = blink < 1 ? smooth(0, 0.4, blink) * (1 - smooth(0.5, 1, blink)) : 0;
      const look = fidget < 1 ? 0.3 * smooth(0, 0.1, fidget) * (1 - smooth(0.3, 0.45, fidget)) - 0.2 * smooth(0.4, 0.5, fidget) * (1 - smooth(0.75, 0.9, fidget)) : 0;
      last += (clamp(half(ahead) * 0.7, -0.4, 0.4) + look - last) * ease(16, dt || 1); if (Math.abs(last) < HIDDEN) last = 0;
      bone.eye.rotation.set(0, last, 0); bone.lid.rotation.set(-(LID + (SHUT - LID) * down), 0, 0);
      busy = open !== want || blink < 1 || fidget < 1 || wobble < 1 || some > 0 || (last !== 0 && ahead === 0);
    },
    /** They have come to rest: from here on the clock runs to their next fidget. */
    rest: later,
    /** They are set down somewhere else, or are taken off. */
    reset() { clearTimeout(timer); open = ran = last = some = was = 0; off = false; wobble = fidget = blink = 1; busy = false; },
  };
}
