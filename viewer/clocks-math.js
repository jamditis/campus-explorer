// Pure. The clocks on the campus's towers. The build makes each clock (blender/scripted/clocks) a dial, a mesh named
// SW_clock_<clock>_dial..., and two hands, nodes named CLOCK_<clock>_hour and CLOCK_<clock>_minute, that stand at
// twelve and carry extras `clock` in Blender world axes ({ id, hand: 'hour' | 'minute', centre: [x, y, z], axis:
// [x, y, z] }: the middle of the dial and the way it faces). Here: where the hands stand at a moment, those extras in
// viewer axes, and the turn of a hand. No DOM and no three: points are arrays, matrices 16 numbers, column-major.
import { zonedParts } from './sun.js';
import { toViewer, turnAbout } from './doors-math.js';

/** Both hands at the instant `date` as the clocks in Montclair show it: radians from twelve, clockwise. */
export function handAngles(date) {
  const { hour, minute, second } = zonedParts(date), m = minute + second / 60;
  return { hour: (hour % 12 + m / 60) * Math.PI / 6, minute: m * Math.PI / 30 };
}

const num3 = a => Array.isArray(a) && a.length === 3 && a.every(Number.isFinite);

/** A hand from its node's extras, in viewer axes, or null when they are not those of a usable hand. */
export function handFrom(e) {
  if (!e || typeof e.id !== 'string' || !e.id || (e.hand !== 'hour' && e.hand !== 'minute') || !num3(e.centre) || !num3(e.axis)) return null;
  const a = toViewer(e.axis), l = Math.hypot(...a);
  return l < 1e-6 ? null : { id: e.id, hand: e.hand, centre: toViewer(e.centre), axis: a.map(v => v / l) };
}

/** The turn (a matrix to put before the hand's own world matrix) from twelve to `angle`, clockwise as the dial is read. */
export const handTurn = (hand, angle) => turnAbout(hand.centre, hand.axis, -angle);

/** 'hand' or 'dial' for a mesh or node of a clock, by its name; null for everything else. */
export const clockPart = name => (/^CLOCK_/.test(name) ? 'hand' : /^SW_clock_/.test(name) ? 'dial' : null);

/**
 * How many steps of the depth buffer a part of a clock is drawn ahead of where it is (look.js). From 650 m a step is as
 * large as the 5 cm between a dial and its wall, and the wall would show through. The hour hand is ahead of the dial, the
 * minute hand ahead of both. 0 for everything else.
 */
export const stepsAhead = name => ({ dial: 8, hand: /_minute$/.test(name) ? 16 : 12 })[clockPart(name)] ?? 0;
