// The numbers of the walking character and of the camera behind it: no three.js, no page (tests/avatar.test.mjs).

/** The characters a visitor can walk as (models/walkers/<id>.glb), the first one unless they chose another. */
const WALKERS = ['hawk', 'hawkette', 'screech'];
/** m from the middle of each to its hands as it runs, or stands if that is more: so far from a wall it is drawn (`beside` in avatar.js). */
export const GIRTH = { hawk: 0.55, hawkette: 0.55, screech: 0.65 };
/** m: half the width of each one's trunk, for the shadow that lamps throw of it (footing-glsl.js). By eye. */
export const TRUNK = { hawk: 0.24, hawkette: 0.23, screech: 0.3 };
/** The start of each file's SHA-256 (tools/web-export/walker_pack.mjs and hands_pack.mjs print it). The service worker answers with a stored file first: under
 *  the address of its content, a returning visitor never gets an old body with this code. */
const FILES = { hawk: 'bcf7a6d1f8aa', hawkette: 'ceb36327afb6', screech: '8b763a634507', 'hand-hawk': '846a953ada28', 'hand-hawkette': 'b82f2c0ac3a8', 'hand-screech': 'dc521da42370' };
export const walkerFile = name => `./models/walkers/${name}.glb?v=${FILES[name]}`;
export const walkerOf = id => (WALKERS.includes(id) ? id : WALKERS[0]);

export const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
/** The share of the way to go in `dt` seconds, the same at every frame rate. */
export const ease = (rate, dt) => 1 - Math.exp(-rate * dt);
/** `angle` brought to within half a turn of 0. */
export const half = angle => Math.atan2(Math.sin(angle), Math.cos(angle));

const SLOW = 1.2, BRISK = 2.8, FULL = 6.5; // m/s: a stroll, the walk of the keys, the run
const LONGER = 0.23; // how much of the jog is in the brisk walk: its steps are then 2.4 m a cycle
/**
 * How the clips mix at `speed` (m/s) and how many cycles a second they run, so that the foot on the ground stands still there:
 * a cycle covers the mixed strides of the clips (`strides`, metres: how far each one's foot runs back under the body).
 */
export function gait(speed, strides) {
  const walking = Math.sqrt(Math.min(1, speed / SLOW)), run = speed < BRISK ? LONGER * smooth(SLOW, BRISK, speed) : LONGER + (1 - LONGER) * smooth(BRISK, FULL, speed);
  const sprint = run * smooth(3.5, FULL, speed), mix = { idle: 1 - walking, walk: walking * (1 - run), jog: walking * (run - sprint), sprint: walking * sprint };
  const stride = mix.walk * strides.walk + mix.jog * strides.jog + mix.sprint * strides.sprint;
  return { mix, rate: stride > 1e-3 ? speed / stride : 0 };
}

/** How solid the character is with the camera `far` metres from its head: whole past 1.1 m, gone at 0.55 m, so it never fills the picture. */
export const solidity = far => smooth(0.55, 1.1, far);

/**
 * How far out the camera stands, as a share of its full way: `(open, dt, soon)` gives the next one. What is free now (`open`) is the most.
 * When something comes between, the camera comes in within about a fifth of a second and passes it, for one jump tears the picture; it goes
 * out gently. What will be in the way in a moment (`soon`) draws it in before it is there. Its pace never changes at a stroke. `dt` 0: there at once.
 */
export function createReach() {
  let at = 1, pace = 0;
  return (open, dt, soon = 1) => {
    if (!(dt > 0)) { pace = 0; return at = open; }
    const to = Math.min(open, soon), gap = to - at, want = open < at ? Math.min(gap * CUT, -LEAST) : gap * (gap < 0 ? 11 : 4);
    pace += clamp(want - pace, -PULL * dt, PULL * dt); const next = Math.max(at + pace * dt, Math.min(at, NEAREST)); if (next <= NEAREST) pace = Math.max(0, pace);
    if (Math.abs(to - next) < 1e-3 || (to - next) * gap < 0 || gap === 0) { pace = gap / dt; at = to; } else at = next; // it is there, and goes on as fast as that itself moves
    return at;
  };
}
const NEAREST = 0.1; // the share that player.js always leaves free: what lets go while the camera comes in does not send it through the head
const CUT = 20, LEAST = 2, PULL = 80; // 1/s, shares a second and shares a second squared: the way in past something that cuts the view

/** The share of the picture that things under the lens may fill (player.js `filled`). Up to a fifth, a car at the edge of the picture is still seen as a car; over a quarter, its roof is one plain sheet. */
export const MOST = 0.2;
/** How many steps further out the camera looks before it goes there: a share of its full way. */
export const BEYOND = 0.15;
/** s: how far ahead the camera looks for a car or a wall that it can still come in for slowly. */
export const LATER = 0.9;
const NEAR_END = 0.32, IN = 1.4, OUT = 0.45, GENTLE = 6, HELD = 0.8; // shares of the way, shares a second (in, out), shares a second squared, s
/**
 * How far out the camera may stand over the cars, hedges and low roofs beside the walker, as a share of its full way: `(fills, beyond, dt, later)` gives the
 * next one. `fills`: the share of the picture that they fill now; `beyond`: the same from `BEYOND` further out; `later`: the share of the way that is free in `LATER` seconds. It
 * comes in faster the more they fill, and in time for what is to come. It goes out after `HELD` seconds with room, so that the gaps between parked cars do not swing it. `dt` 0: `fills` is a function of the share, and it is there at once.
 */
export function createRoom() {
  let at = 1, pace = 0, free = 0;
  return (fills, beyond, dt, later = 1) => {
    if (!(dt > 0)) { pace = free = 0; for (at = 1; at > NEAR_END && fills(at) > MOST;) at = Math.max(NEAR_END, at - BEYOND); return at; }
    free = fills <= MOST && beyond <= MOST && later > at ? free + dt : 0;
    const over = fills > MOST ? 0.2 + 8 * (fills - MOST) : 0, gap = at - Math.max(later, NEAR_END), due = gap > 0.01 ? Math.max(0.5, 2.5 * gap) : 0;
    const want = over || due ? -Math.min(IN, Math.max(over, due)) : free > HELD ? Math.min(OUT, 2 * (1 - at) + 0.02) : 0;
    pace += clamp(want - pace, -GENTLE * dt, GENTLE * dt); const next = at + pace * dt; at = clamp(next, NEAR_END, 1); if (at !== next) pace = 0;
    return at;
  };
}
/** The share where the camera is drawn: in as the looks say, out never faster than a share a second and never at a stroke: `(to, dt)`. */
export function createDrift() {
  let at = 1, pace = 0;
  return (to, dt) => {
    if (!(dt > 0) || to <= at) { pace = 0; return at = to; }
    pace = Math.min(pace + GENTLE / 2 * dt, 1, 4 * (to - at) + 0.02); return at = Math.min(to, at + pace * dt);
  };
}
