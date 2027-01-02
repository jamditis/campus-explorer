// Where a walk that a tap began goes next (viewer/stroll.js): no page, no three.js (tests/stroll.test.mjs).

export const FAR_M = 60; // a tap on something farther off leads this far toward it
const RUN_FROM = 9, RUN_TO = 4; // m: farther than the first the walker runs, until they are as near as the second
const STUCK_S = 0.5, STUCK_M = 0.2; // less than this much nearer in this time: something stands in the way
const TURN = 3, TURN_MOST = 2.2; // the view comes round at 1/s of the angle that is left, and at most at this many rad/s
const half = a => Math.atan2(Math.sin(a), Math.cos(a));

/** How far (px) a finger is from the line between two points of the screen. */
export function offLine(x, y, [ax, ay], [bx, by]) {
  const dx = bx - ax, dy = by - ay, k = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(x - ax - dx * k, y - ay - dy * k);
}

/** From `at` toward `to` (`near`: how close is there) with the view at `yaw` and `pitch`, which goes to `to.tilt` if there is one: what the walker does in a step of `dt` seconds. `way` is the walk's own record, `{}` at first; `way.looks`: the view is the visitor's. Null: it is over. */
export function strollStep(way, at, to, { yaw, pitch = 0 }, dt) {
  const dx = to.x - at.x, dz = to.z - at.z, far = Math.hypot(dx, dz), off = half(Math.atan2(-dx, -dz) - yaw);
  const turn = way.looks || far < 0.05 ? 0 : Math.max(-TURN_MOST, Math.min(TURN_MOST, off * TURN)) * dt;
  const down = to.tilt == null || way.looks ? 0 : to.tilt - pitch, tilt = down * Math.min(1, TURN * dt);
  way.best ??= far; way.still ??= 0;
  if (far < way.best - STUCK_M) { way.best = far; way.still = 0; } else way.still += dt;
  if (far <= to.near || way.still > STUCK_S) way.there = true;
  if (way.there) return !to.face || way.looks || Math.abs(off) < 0.06 && Math.abs(down) < 0.06 ? null : { moveX: 0, moveZ: 0, turn, tilt, run: false };
  way.run = far > (way.run ? RUN_TO : RUN_FROM);
  return { moveX: -Math.sin(off), moveZ: Math.cos(off), turn, tilt, run: way.run };
}
