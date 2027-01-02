// How often and how sharp the loop draws (app.js). Every mode, the film too, shows an even share of the screen's refreshes:
// about 60 pictures a second. A device that cannot hold that for a while first gets a lower resolution while the view moves,
// if that makes its frames shorter, then a slower even rate, down to 30. The way back is tried after a good stretch, and
// less often each time it fails, so nothing swings. Pure: the loop says when it ran and what it drew.
// docs/STATE-MACHINES.md "Frame loop"
import { frameSkip, frameTime } from './shot-math.js';

const SLICE_MS = 6, SLICE_MOST_MS = 100;
/** Milliseconds of work between two pictures for a load behind a film, after a wait of `waited` ms for the last picture. Where pictures are slow, a fixed 6 ms to each made a load of 4 s take 28: the work keeps a quarter of the time. */
export const sliceFor = waited => Math.min(SLICE_MOST_MS, Math.max(SLICE_MS, waited / 3));

/** Shares of the full resolution for a moving picture. A still one always has all of it. Half is soft to the eye: only where 30 a second would not hold without it. */
export const STEPS = [1, 0.85, 0.7, 0.5];
const LAST = STEPS.length - 1, SOFTEST = LAST - 1; // the last step while there is a slower rate to go to
const SLOWEST_MS = 35;       // the longest step from picture to picture that is chosen: about 30 a second
const ONSET_MS = 200;        // a movement keeps the full resolution for so long: for a short one a new drawing surface costs more than it saves
const REST_MS = 250;         // so long after the last movement comes the one sharp picture. The events of a slow drag come closer together
const WINDOW = 30, WINDOW_MS = 1000, FEWEST = 4; // frames judged together: so many, or what a second brings
const PAUSE_MS = 250;        // no frame counts for longer: a tab that was hidden is not slow
const JERKY = 0.25;          // the share of late frames that a rate cannot live with: it shows 48 of 60
const FAILS = 0.15;          // what a step or a rate on trial may not exceed
const FEW = 0.05, LONG = 4;  // fewer late frames, over so many windows: three a second. A softer picture may take them away, half the rate is worse than they are
const SHORTER = 0.88;        // a step that helps makes the frames shorter by an eighth or more
const RAISE_MS = 5000, RAISE_MOST_MS = 40000; // movement without late frames before more is tried; doubled at each failure
const PROVEN_MS = 20000;     // movement after which more has held
const SHUT_MS = 30000, SHUT_MOST_MS = 300000; // movement for which the resolution is left alone once it has not helped
const FAST_MS = 12.5;        // over 80 pictures a second (a 90 Hz phone) the rate gives way before the resolution does

/**
 * The rates that a screen with a refresh every `ms` can show in even steps, as refreshes to a picture, fastest first. A
 * 90 Hz screen starts at 90: 60 pictures on 90 refreshes would stand 11 and 22 ms in turn, which is the jerk to avoid,
 * and 45 for all would be less smooth than the phone can do; one that cannot hold 90 gets the 45.
 */
export function ratesOf(ms) {
  const out = [frameSkip(ms)];
  while ((out.at(-1) + 1) * ms <= SLOWEST_MS) out.push(out.at(-1) + 1);
  return out;
}

/** The screen's own refresh, ms, from the gaps between animation frames. */
function createBeat() {
  let gaps = [], ms = 1000 / 60, late = false;
  return {
    get ms() { return ms; },
    /** `drew`: a picture was drawn in between. It may have taken longer than a refresh, so it can only show a faster screen. */
    add(gap, drew) {
      const after = late; late = gap > ms * 1.25;
      if (!(gap > 1) || gap > 50 || (after && gap < ms * 0.9)) return; // a short gap after a long one: the browser is back in step
      const n = gap / ms; if (drew && n > 1.25 && Math.abs(n % 1 - 0.5) > 0.1) return;
      gaps.push(drew && n > 1.25 ? ms / 2 : gap); // one and a half refreshes: the screen has gone to twice the rate, as a phone does at a touch
      if (gaps.length > 16) gaps.shift();
      if (gaps.length >= 8) ms = frameTime(gaps);
    },
  };
}

/** Which step of the resolution and which rate a device holds, from the times between its pictures. */
function createGovernor() {
  let step, floor, state, tried, back, full, gaps, span, skip, strain, few, good, held, wait, shut, shutFor, calm, calmFor;
  const clear = () => { gaps = []; span = 0; }, fresh = () => { few = { late: 0, n: 0 }; };
  const change = (s, f) => { step = s; floor = f; clear(); fresh(); skip = 2; strain = good = 0; }; // the first two pay for the new surface
  const retry = () => { wait = RAISE_MS; shut = calm = 0; shutFor = calmFor = SHUT_MS; };
  const reset = () => { change(0, 0); retry(); state = 'watch'; tried = back = null; full = 0; held = Infinity; };
  reset();
  const rateOf = refresh => { const rates = ratesOf(refresh); return rates.find(k => k * refresh >= floor - 1) ?? rates.at(-1); };
  /** The last step of the resolution at the rate `k`. */
  const lastOf = (refresh, k = rateOf(refresh)) => (k === ratesOf(refresh).at(-1) ? LAST : SOFTEST);
  /** The sharpest step whose frames, `ms` long at full resolution, fit into `room` ms, if pixels are all that costs. */
  const stepFor = (ms, room, most) => { const i = STEPS.findIndex(k => k * k * ms <= room * 1.02); return i < 0 ? most : Math.min(i, most); };

  /** A slower even rate that `ms` fits into; the resolution as high as it allows. False when there is none. */
  function slower(ms, refresh) {
    const rates = ratesOf(refresh), next = rates.filter(k => k > rateOf(refresh)); if (!next.length) return false;
    const k = next.find(n => n * refresh >= ms) ?? next.at(-1);
    change(shut > 0 || !full ? 0 : stepFor(full, k * refresh, lastOf(refresh, k)), k * refresh);
    return true;
  }
  function lower(ms, refresh) {
    if (back && held < PROVEN_MS) { fail(); return; } // what was tried last does not hold after all
    const room = rateOf(refresh) * refresh, most = lastOf(refresh);
    if (step === 0) full = ms;
    if (room < FAST_MS && ratesOf(refresh).length > 1) { change(step, ratesOf(refresh)[1] * refresh); return; }
    if (step >= most || shut > 0) { if (!slower(ms, refresh)) strain = 0; return; }
    tried = { step, ms }; state = 'trial';
    change(Math.max(step + 1, stepFor(ms / STEPS[step] ** 2, room, most)), floor);
  }
  /** After a good stretch: one step sharper, or with all of the resolution one rate faster, which a softer picture may hold sooner. */
  function raise(refresh) {
    const rates = ratesOf(refresh), i = rates.indexOf(rateOf(refresh)), was = { step, floor };
    if (step > 0) change(step - 1, floor);
    else if (i > 0) change(shut > 0 || rates[i - 1] * refresh < FAST_MS ? 0 : SOFTEST, i > 1 ? rates[i - 1] * refresh : 0);
    else { wait = RAISE_MS; return; }
    back = was; held = 0; state = 'probe';
  }
  const failed = () => { wait = Math.min(wait * 2, RAISE_MOST_MS); back = null; held = Infinity; };
  function fail() { change(back.step, back.floor); failed(); state = 'watch'; }

  /** `ms` between two pictures of a movement, both at this step and this rate. */
  function sample(ms, refresh) {
    ms = Math.min(ms, PAUSE_MS); held += ms; shut -= ms; calm -= ms;
    if (skip > 0) { skip--; return; }
    gaps.push(ms); span += ms;
    const m = state === 'ease' ? 2 : 1; if (gaps.length < m * WINDOW && (gaps.length < FEWEST || span < m * WINDOW_MS)) return;
    const n = gaps.length, late = gaps.filter(g => g > (rateOf(refresh) + 0.5) * refresh).length / n, took = span;
    const kept = [...gaps].sort((a, b) => a - b).slice(0, Math.ceil(n * 0.9)), mean = kept.reduce((a, b) => a + b) / kept.length; // without the hitches
    clear();
    if (state === 'probe') { state = 'watch'; if (late > FAILS) fail(); return; }
    if (state === 'trial') {
      state = 'watch';
      if (late <= FAILS) return; // it holds
      // a screen shows whole refreshes, so a gain can stay unseen at the first step: the lowest one decides
      if (step < lastOf(refresh)) { state = 'trial'; change(step + 1, floor); return; }
      if (mean > tried.ms * SHORTER) { // the pixels are not what takes the time: all of them again, and for a while no such trial
        shut = shutFor; shutFor = Math.min(shutFor * 2, SHUT_MOST_MS);
        if (!slower(tried.ms, refresh)) change(tried.step, floor);
      } else slower(mean, refresh);
      return;
    }
    if (state === 'ease') { // the lower step stays when it took half of the late frames away; else they are no matter of pixels, and stand
      state = 'watch'; if (late <= tried.late / 2) { if (back) failed(); return; }
      calm = calmFor; calmFor = Math.min(calmFor * 2, SHUT_MOST_MS); change(tried.step, floor); return;
    }
    if (held >= PROVEN_MS && back) { back = null; wait = RAISE_MS; }
    // half of the frames late: at once; a quarter: the second time in a row
    if (late >= JERKY) { good = 0; fresh(); strain += late >= 0.5 ? 1 : 0.5; if (strain >= 1) lower(mean, refresh); return; }
    strain = 0; few.late += late * n; few.n += n;
    if (few.n >= LONG * WINDOW) {
      const share = few.late / few.n; fresh();
      if (share > FEW && step < SOFTEST && shut <= 0 && calm <= 0 && rateOf(refresh) * refresh >= FAST_MS) { tried = { step, late: share }; change(step + 1, floor); state = 'ease'; return; }
    }
    // once more of it has held, the next comes soon
    good += took; if (good >= (back ? RAISE_MS : wait) * (step > 0 ? 1 : 2)) raise(refresh);
  }
  return { sample, reset, retry, rateOf, get step() { return step; } };
}

/** `fixed` (?capture): every refresh and full resolution, whatever the device needs for it, and the sharp picture at the first still frame. */
export function createPace({ fixed = false } = {}) {
  const beat = createBeat(), gov = createGovernor();
  let seen = null, drawn = false, ran = -Infinity; // the last animation frame, whether it drew, the last one that ran the loop
  let going = false, since = 0, movedAt = 0, soft = false, last = null, now = 0, counts = false, busy = 0;
  const rate = () => (fixed ? 1 : gov.rateOf(beat.ms));
  return {
    /** An animation frame at `t`: whether the loop runs in it. */
    due(t) {
      if (seen !== null) beat.add(t - seen, drawn);
      seen = t; drawn = false;
      const k = rate(); if (k > 1 && t - ran < (k - 0.5) * beat.ms) return false; // by the clock, not by counting: a screen may change its refresh at any time
      ran = t; return true;
    },
    /** The loop slept: what comes next says nothing about the screen. */
    slept() { seen = null; },
    /**
     * What the run at `t` has to show. True once after each movement, REST_MS later: the sharp picture is due. `gliding`: the
     * hand has let go, and the view only runs out. A flick that is sharp up to there stays so to its end.
     */
    view(t, moved, gliding = false) {
      if (moved && last !== null && !busy && !fixed) gov.sample(t - last, beat.ms);
      if (busy) busy--;
      const settle = going && !moved && (fixed || t - movedAt >= REST_MS);
      if (settle) going = false;
      if (moved) { if (!going || (gliding && !soft)) since = t; going = true; movedAt = t; }
      soft = going && !fixed && t - since >= ONSET_MS;
      now = t; counts = moved && (soft || gov.step === 0); last = null;
      return settle;
    },
    /** The run drew a picture. */
    drew() { drawn = true; if (counts) last = now; },
    /** A tile came in: the long frame it makes says nothing about the next ones. */
    arrived() { busy = 2; },
    reset: () => gov.reset(), retry: () => gov.retry(),
    /** The share of the full resolution for the picture of this run. */
    get scale() { return soft ? STEPS[gov.step] : 1; },
    get step() { return fixed ? 0 : gov.step; },
    /** Whether a movement is under way, its last quarter of a second included. */
    get going() { return going; },
    get refresh() { return beat.ms; },
    /** Milliseconds from picture to picture now. */
    get interval() { return rate() * beat.ms; },
  };
}

const AWAKE_S = 120, AWAKE_LITE_S = 45;
/**
 * The one rule for what moves by itself in a still view (clouds, rain, the red lamps, the glint of a card, the machine in a room):
 * whether it rests, so that no picture is drawn for it. `still`: seconds since the last input or move of the view; `owner`: app.view.owner.
 */
export const atRest = ({ still, lite, reduced = false, battery = false, owner = null }) => reduced || battery || (still >= (lite ? AWAKE_LITE_S : AWAKE_S) && owner !== 'film' && owner !== 'tour');
/** For something that moves by itself: call it in every frame with whether it has changed, and it asks for `fps` pictures a second at the most, the last change included. */
export function createAsker(redraw, fps) {
  let at = -Infinity, owed = false;
  return (now, changed) => { owed ||= changed; if (owed && now - at >= 1000 / fps - 2 && redraw()) { at = now; owed = false; } };
}

const DOZE_MS = 60; // with the wait for the refresh under a tenth of a second, the longest step of time that the loop passes on (app.js)
/**
 * The loop itself: `run(now, woken)` in every animation frame that is due. While `idle(now)` it sleeps DOZE_MS between two
 * runs, for the modules that look at the clock in them; `rouse()` ends the sleep with the next refresh, and that run has
 * `woken` true. An error in `run` does not stop it.
 */
export function createTicker({ pace, run, idle, request = fn => requestAnimationFrame(fn), later = (fn, ms) => setTimeout(fn, ms), clear = id => clearTimeout(id) }) {
  let asleep = false, nap = null, woken = false;
  const up = () => { nap = null; request(tick); };
  function tick(now) {
    asleep = false; const was = woken;
    try { if (pace.due(now)) { woken = false; run(now, was); } } finally {
      asleep = idle(now);
      if (asleep) { pace.slept(); nap = later(up, DOZE_MS); } else request(tick);
    }
  }
  return {
    start() { request(tick); },
    rouse() { if (!asleep) return; woken = true; if (nap !== null) { clear(nap); up(); } },
  };
}
