// The glide of third person: a second press of jump in the air opens the wings. No three.js, no page (tests/wings.test.mjs).
// player.js moves the walker by it and does the walls and the ground; avatar.js and screech.js show it.
import { clamp, ease, half } from './avatar-math.js';

/**
 * How each character flies: m/s while the keys walk (`slow`) and run (`fast`), metres ahead for each metre down (`ratio`), the sharpest turn
 * (rad/s), and the sway to the sides (m/s) of one who only floats. A Harris's hawk in a wind tunnel glides at 6 to 16 m/s and 7 to 11 to 1
 * (https://cob.silverchair.com/jeb/article-pdf/3284090/jexbio_149_1_469.pdf); a hawk of 1.75 m with a scarf gets a little less.
 */
const HAWK = { slow: 6, fast: 10, ratio: 6, turn: 1.3, sway: 0 };
const WINGS = { hawk: HAWK, hawkette: HAWK, screech: { slow: 3, fast: 4.5, ratio: 4.5, turn: 1, sway: 0.7 } };
const BEAT = 1.8; // m/s up: the one beat that opens them, once for each time off the ground
const GAIN = 0.12, MOST = 3; // m/s more for each metre lost on the way down, and at most
const SWAY_S = 2.6; // s from side to side and back

/** `on`, `turning` (rad/s), `heading` (rad, as the walker's yaw) and `speed` (m/s). `vel` is the walker's { x, y, z }. */
export function createWings() {
  let kind = HAWK, heading = 0, speed = 0, turning = 0, from = 0, t = 0, on = false, beaten = false;
  return {
    get on() { return on; }, get heading() { return heading; }, get speed() { return speed; }, get turning() { return turning; },
    /** True from the first beat until the ground: off the model is no way for them. */
    get used() { return beaten; },
    /** Open the wings of `who` at height `y`, looking along `yaw` if they stood still. */
    open(who, vel, y, yaw) {
      kind = WINGS[who] ?? HAWK; speed = Math.hypot(vel.x, vel.z); heading = speed > 0.5 ? Math.atan2(-vel.x, -vel.z) : yaw;
      if (!beaten) vel.y = Math.max(vel.y, BEAT); beaten = on = true; turning = t = 0; from = y;
    },
    /** One frame: `vel` turns toward the wish (`x`, `z`: where the keys push, 0 to 1 long), sinks softly, and is faster the more height is gone. */
    step(dt, vel, { x, z, run = false, calm = false }, y) {
      const push = Math.hypot(x, z), off = push > 0.05 ? half(Math.atan2(-x, -z) - heading) : 0, back = Math.abs(off) > 2.3; // a pull back brakes and turns nobody round
      turning += ((back ? 0 : clamp(off * 2.5, -kind.turn, kind.turn) * Math.min(1, push * 1.5)) - turning) * ease(5, dt);
      heading = half(heading + turning * dt);
      const want = back ? kind.slow * 0.65 : (run ? kind.fast : kind.slow) + Math.min(MOST, Math.max(0, from - y) * GAIN);
      speed += (want - speed) * ease(speed < want ? 1.6 : 0.9, dt); t += dt;
      const side = calm ? 0 : kind.sway * Math.sin(t / SWAY_S * 2 * Math.PI), sin = Math.sin(heading), cos = Math.cos(heading);
      vel.x = -sin * speed + cos * side; vel.z = -cos * speed - sin * side;
      vel.y += (-Math.max(speed, kind.slow) / kind.ratio - vel.y) * ease(4, dt);
    },
    close() { on = false; turning = 0; },
    /** On the ground again: the next time off it has its beat. */
    landed() { on = beaten = false; turning = 0; },
  };
}
