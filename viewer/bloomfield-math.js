// Pure. Which squares of Bloomfield come first, and how its files and the campus are waited for. No three, no DOM.

const HALF = 80, NEAR = 230; // half a square of the map; metres round the visitor that are in before the cover goes

/** Metres from (x, z) to the nearest point of a square. */
export const awayFrom = ({ at }, x, z) => Math.hypot(Math.max(0, Math.abs(at[0] - x) - HALF), Math.max(0, Math.abs(at[1] - z) - HALF));

/** `squares` as those round the spot where the visitor begins and the others, both the nearest first. */
export function beginWith(squares, { x, z }) {
  const all = squares.map(s => [awayFrom(s, x, z), s]).sort((a, b) => a[0] - b[0]), n = all.filter(([d]) => d < NEAR).length;
  return { first: all.slice(0, n).map(a => a[1]), rest: all.slice(n).map(a => a[1]) };
}

/** The spot { x, z } that a link's view is about: where it walks or flies, or what it circles. Null without one. */
export function viewCentre(view) {
  const at = view?.mode === 'walk' || view?.mode === 'fly' ? view.position : view?.target;
  return at ? { x: at[0], z: at[2] } : null;
}

/** The height of the town's land at (x, z), from its net of heights (bloomfield.json `ground`), between its points in proportion. */
export function levelOf({ x0, z0, step, wide, y }, x, z) {
  const cell = (v, n) => { const i = Math.max(0, Math.min(n - 2, Math.floor(v))); return [i, Math.max(0, Math.min(1, v - i))]; };
  const [i, a] = cell((x - x0) / step, wide), [j, b] = cell((z - z0) / step, y.length / wide), at = (p, q) => y[q * wide + p];
  return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
}

/** The plain ground of one square until its file is there, from the town's net of heights (bloomfield.json `ground`: rows of `wide` from north to south; the file's name has the square's place, counted east and north from `origin`): { position, index }. */
export function plainGround({ origin, x0, z0, step, wide, y }, { file }) {
  const [east, north] = file.match(/(-?\d+)_(-?\d+)\.glb$/).slice(1).map(Number), rows = y.length / wide, side = 2 * HALF / step, position = [], index = [];
  const span = (v, from, n) => { const a = (v - from) / step; return [Math.max(0, a), Math.min(n - 1, a + side)]; };
  const [i0, i1] = span(origin[0] + east * 2 * HALF, x0, wide), [j0, j1] = span(origin[1] - (north + 1) * 2 * HALF, z0, rows), n = i1 - i0 + 1;
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
    position.push(x0 + i * step, y[j * wide + i], z0 + j * step);
    if (i < i1 && j < j1) { const a = (j - j0) * n + i - i0; index.push(a, a + n, a + 1, a + 1, a + n, a + n + 1); }
  }
  return { position, index };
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
