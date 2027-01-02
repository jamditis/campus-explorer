// Small surprises for the people who look for them, each in a file of its own that can go without the others: its code is asked for when the
// visitor comes near the spot, and it says nothing. A new one gets a row here. What they stand on: docs/areas/places.md.
import { bring } from './fetching.js';

/** `place`: app.away there (null: Montclair). `x`, `z`, `r`: near is within r metres of the spot. `code(fails)`: its file, by another address after a failure. */
export const SPOTS = [
  { name: 'rocks', place: null, x: -20, z: -335, r: 190, code: n => (n ? import(`${import.meta.resolve('./rock-eyes.js')}?${n}`) : import('./rock-eyes.js')) },
  { name: 'birds', place: 'bloomfield', x: 49, z: 7010, r: 170, code: n => (n ? import(`${import.meta.resolve('./green-birds.js')}?${n}`) : import('./green-birds.js')) },
];

export function createSurprises(app, list = SPOTS) {
  const out = {}, left = new Set(list); let next = 0;
  function look() {
    const now = performance.now(); if (now < next) return; next = now + 500;
    const eye = app.camera.position;
    for (const s of left) {
      if ((app.away ?? null) !== s.place || Math.hypot(eye.x - s.x, eye.z - s.z) > s.r) continue;
      left.delete(s); if (!left.size) off();
      bring(s.code).then(m => { out[s.name] = m.create(app, s); }).catch(e => console.warn(`${s.name} did not start`, e));
    }
  }
  const off = app.on('frame', look); // not `camera`: a visitor who has just arrived may stand still
  look();
  return out;
}
