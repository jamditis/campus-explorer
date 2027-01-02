// Places that answer a walker: practice behind a window, the lights over the field at dusk
// (viewer/finds-moments.js), and the art on the lawns the tiles lack (viewer/finds-art.js). Met in walk mode only.
// Loaded after the campus (app.js). Nothing runs while you are far from every place: the check waits for the
// camera to move, and less often the farther the nearest place is. Data and sources: viewer/finds.json.
import { parseFinds, findAt, nearestDistance } from './finds-math.js';
import { createMoments } from './finds-moments.js';
import { createArt } from './finds-art.js';
import { bring, fetchJson } from './fetching.js';

const FAST_WALK = 8; // m/s, faster than a run: a place this far away cannot be reached sooner

export async function createFinds(app) {
  const json = await bring(() => fetchJson('./viewer/finds.json')), finds = parseFinds(json);
  const moments = createMoments(app);
  const art = createArt(app, json.art);
  let here = null, nextAt = 0, endMoment = () => {};

  function check() {
    // not walking, or between places: look again as soon as the walker stands somewhere (a teleport skips the wait)
    if (app.away || app.state.mode !== 'walk' || !app.player.placed || app.player.busy) { nextAt = 0; if (here) leave(); return; }
    const now = performance.now();
    if (now < nextAt && !here) return;
    const p = app.player.focus, f = findAt(finds, p.x, p.z, here);
    // look again when a fast walker could first reach the nearest place
    nextAt = now + Math.min(5000, 1000 * nearestDistance(finds, p.x, p.z) / FAST_WALK);
    if (f === here) return;
    if (here) leave();
    if (f) { here = f; endMoment = moments.start(f); }
  }
  function leave() {
    here = null;
    endMoment(); endMoment = () => {};
  }
  app.on('camera', check);
  app.on('mode', check);
  app.on('cinema', ({ running }) => { if (running && here) leave(); });
  check(); // a walk that began while this module loaded (a shared walk link) may already stand at a place

  return { art, get finds() { return finds; }, get here() { return here?.id ?? null; } };
}
