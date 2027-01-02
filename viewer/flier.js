// The character that flies through a shot of the film with `fly` (film-shots.js): the one that the visitor walks as, on open wings, with the
// clips and the lean of avatar.js. It is a body of its own, so the visitor's own one stays where it is. Loaded with the first such shot.
import * as THREE from 'three';
import { createAvatar } from './avatar.js';
import { flyingAt } from './shot-math.js';

const LEAN = 0.5; // what avatar.js leans for each rad/s of a turn: a walker's glide is slow, this one is not
const WARM = 40, STEP = 1 / 30; // steps that open the wings before it is seen, and the seconds of each

export function createFlier(app) {
  const group = new THREE.Group(), at = new THREE.Vector3(); group.name = 'flier'; group.visible = false; group.userData.noShelter = true; app.scene.add(group);
  const body = createAvatar(app, group, { walks: false }); let was = null; // the seconds into the shot of the last step; null: it is not there yet
  const step = (dt, { position, heading, lean }) => body.step(dt, { at: at.set(...position), yaw: heading, grounded: false, glide: { heading, turning: lean / LEAN, over: Infinity } });
  return {
    /** Its body is in, as the character that is chosen now. Throws when the file does not come. */
    bring: () => body.wear(app.walker),
    /** Put it where it is `t` seconds into `shot`. */
    show(shot, t) {
      const pose = flyingAt(shot, t);
      if (was === null) { step(0, pose); for (let i = 0; i < WARM; i++) step(STEP, pose); } else step(Math.min(0.1, Math.max(0.001, t - was)), pose);
      was = t; group.visible = true;
    },
    hide() { was = null; group.visible = false; },
  };
}
