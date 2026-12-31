// The numbers of the walking character and of the camera behind it: no three.js, no page (tests/avatar.test.mjs).

/** The characters a visitor can walk as (models/walkers/<id>.glb), the first one unless they chose another. */
const WALKERS = ['hawk', 'hoodie', 'tee', 'screech'];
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
 * How far out the camera stands, as a share of its full way: never past what is free now (`open`), and out again gently.
 * What will be in the way in a moment (`soon`) draws it in before it is there, so that a corner does not make the picture jump.
 */
export function reach(now, open, dt, soon = 1) {
  if (open <= now || !(dt > 0)) now = open;
  const to = Math.min(open, soon); if (!(dt > 0) || to === now) return now;
  const next = now + (to - now) * ease(to < now ? 11 : 4, dt); return Math.abs(to - next) < 1e-3 ? to : next;
}
