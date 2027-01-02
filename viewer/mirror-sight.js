// Whether a lamp's light reaches the wet ground that would mirror it to the eye (look.js mirrorLamps). The shader knows no walls: without this a lamp
// behind a house shows as a bright patch at the foot of the house's near wall. No three.js and no DOM, so node --test can run it.

const START = 0.6, END = 0.3; // metres of the way left out at the lamp (its own glass and arm) and at the ground

/** The spot on the ground between the eye and a lamp `h` metres high that mirrors it: as far along as the eye is high beside the lamp. */
export function mirrorSpot(eye, [x, y, z], h) {
  const up = Math.max(eye.y - (y - h), 0.5), t = up / (up + h);
  return [eye.x + (x - eye.x) * t, y - h + END, eye.z + (z - eye.z) * t];
}

/**
 * `blocked(from, dir, far)`: whether something stands on that way. An answer holds until the eye has gone `step` metres or for `age` draws, for houses
 * come in while one stands; each draw asks again for at most `most` lamps, first those that had to wait in the last one, and for all it has not asked about yet.
 */
export function createMirrorSight(blocked, { step = 1.5, age = 90, most = 3 } = {}) {
  const known = new WeakMap(); let now = 0, left = 0, due = new Set(), wait = new Set();
  const walled = (eye, to) => { const d = [to[0] - eye.x, to[1] - eye.y, to[2] - eye.z], far = Math.hypot(...d); return far > START && blocked([eye.x, eye.y, eye.z], d.map(v => v / far), far - START); };
  return {
    /** A new draw. */
    next() { now++; left = most; due = wait; wait = new Set(); },
    /** Whether `lamp` ({ at, kind: { h } }) is mirrored to `eye`. */
    sees(lamp, eye) {
      const was = known.get(lamp), old = !was || now - was.now > age || Math.hypot(eye.x - was.x, eye.y - was.y, eye.z - was.z) > step;
      if (was && !old) return was.sees;
      if (was && due.size && !due.has(lamp)) return was.sees; // it had its turn: first those that wait
      if (was && left <= 0) { wait.add(lamp); return was.sees; }
      if (was) left--;
      const [x, y, z] = lamp.at, to = mirrorSpot(eye, lamp.at, lamp.kind.h), d = [to[0] - x, to[1] - y, to[2] - z], far = Math.hypot(...d), dir = d.map(v => v / far);
      const from = [x + dir[0] * START, y + dir[1] * START, z + dir[2] * START], way = far - START - END; // walls stop a ray on their front side alone, so it is asked from both ends
      const sees = way <= 0 || !(blocked(from, dir, way) || blocked([from[0] + dir[0] * way, from[1] + dir[1] * way, from[2] + dir[2] * way], dir.map(v => -v), way)
        || walled(eye, to) && walled(eye, lamp.at)); // a house before the spot and the lamp: the ground at its foot lies in its shade
      known.set(lamp, { x: eye.x, y: eye.y, z: eye.z, now, sees });
      return sees;
    },
  };
}
