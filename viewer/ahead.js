// What both places need, brought while the visitor still chooses between them (the start, docs/areas/loading.md): one thing after another, so that the
// choice stays light, and no more of them once it is made. What did not come, or failed, comes with the place as it always does. No three.
import { fetchBytes } from './fetching.js';
import { SURFACES } from './surfaces.js';
import { sharing } from './bloomfield-math.js';
import { sliceFor } from './pace.js';

/** The files of the pictures that the ground and the walls wear, each once. */
export const wallpapers = (rows = Object.values(SURFACES)) => [...new Set(rows.filter(r => r.picture && !r.drawn).flatMap(r => [r.picture, ...(r.relief ? [`${r.picture}_n`] : [])]))].map(f => `./textures/${f}.webp`);

/** Runs pieces of work between two pictures, small ones together. */
function inSlices() {
  const gate = sharing(() => new Promise(done => { const from = performance.now(); requestAnimationFrame(() => done(performance.now() - from)); }), sliceFor);
  return async job => { await gate(); return job(); };
}

/** `chosen()`: whether the choice is made. `turn(job)`: runs a piece of work when the page has time for it. Resolves to how many of the steps were done. */
export async function bringAhead(app, { chosen, turn = inSlices(), get = fetchBytes }) {
  const steps = [() => app.wear(), ...wallpapers().map(f => () => get(f)), () => app.expectBloomfield(), () => app.props.load(turn)];
  let done = 0;
  for (const step of steps) { if (chosen() || app.saver) break; try { await turn(step); done++; } catch (e) { console.warn('not brought ahead', e); } }
  return done;
}
