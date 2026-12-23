// The time the campus shows while nobody has chosen one: the clock's. The sun stands where it stands over Montclair now
// and goes on with every minute.
export const STEP_MS = 60000;

/** Adds followTime and putTime to what `app` can do with its time (app.js setTime). `now`: node --test puts its own in. */
export function createClock(app, { now = Date.now } = {}) {
  const followTime = () => app.setTime(new Date(now()), { live: true });
  /** Give back a time that was `app.time` before: the clock's is the time it is now. */
  const putTime = t => (t.live ? followTime() : t.preset ? app.resetTime() : app.setTime(t.date));
  // no frames, so no steps, while the page is hidden
  app.on('frame', () => { if (app.time.live && !app.covered && Math.abs(now() - app.time.date) >= STEP_MS) followTime(); });
  return { followTime, putTime };
}
