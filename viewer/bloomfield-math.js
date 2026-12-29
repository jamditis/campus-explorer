// Pure. Which squares of Bloomfield come first, and how its files and the campus are waited for. No three, no DOM.

const HALF = 80, NEAR = 230; // half a square of the map; metres round the visitor that are in before the cover goes

/** Metres from (x, z) to the nearest point of a square. */
export const awayFrom = ({ at }, x, z) => Math.hypot(Math.max(0, Math.abs(at[0] - x) - HALF), Math.max(0, Math.abs(at[1] - z) - HALF));

/** `squares` as those round the spot where the visitor begins and the others, both the nearest first. */
export function beginWith(squares, { x, z }) {
  const all = squares.map(s => [awayFrom(s, x, z), s]).sort((a, b) => a[0] - b[0]), n = all.filter(([d]) => d < NEAR).length;
  return { first: all.slice(0, n).map(a => a[1]), rest: all.slice(n).map(a => a[1]) };
}

/** Settles when the campus is in, or fails with the error that kept it away. `app`: state.ready and on(). */
export function campusReady(app) {
  if (app.state.ready) return Promise.resolve();
  return new Promise((done, fail) => {
    const end = then => { for (const o of off) o(); then(); };
    const off = [app.on('scene:ready', () => end(done)), app.on('scene:error', ({ error }) => end(() => fail(error)))];
  });
}

/** Runs `job` for each of `list`, `n` at a time. After an error no new one begins, and the error comes when those under way are done. */
export async function inLines(list, n, job) {
  const left = [...list]; let failed = null;
  await Promise.all(Array.from({ length: n }, async () => {
    while (left.length && !failed) try { await job(left.shift()); } catch (e) { failed ??= e; }
  }));
  if (failed) throw failed;
}
