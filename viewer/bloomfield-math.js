// Pure. Which squares of Bloomfield come first, and how its files and the campus are waited for. No three, no DOM.

const HALF = 80, NEAR = 230; // half a square of the map; metres round the visitor that are in when the view opens
const BESIDE = 60, AHEAD = 160, SIDE = 50; // for one who looks along a known way: metres round them, metres ahead, degrees to each side of that way

/** Metres from (x, z) to a square, as near as `at` tells it: the middle of what stands there, which at the edge of the town is up to 67 m from the middle of the map square. */
export const awayFrom = ({ at }, x, z) => Math.hypot(Math.max(0, Math.abs(at[0] - x) - HALF), Math.max(0, Math.abs(at[1] - z) - HALF));

/** `squares` as those that the visitor needs at once at the spot where they begin, and the others, both the nearest first. `look`: the point they face there; without it the squares count on every side. */
export function beginWith(squares, { x, z }, look = null) {
  const all = squares.map(s => [awayFrom(s, x, z), s]).sort((a, b) => a[0] - b[0]);
  const now = ([d, s]) => (look ? d < BESIDE || (d < AHEAD && ahead(s, { x, z }, look)) : d < NEAR);
  return { first: all.filter(now).map(a => a[1]), rest: all.filter(a => !now(a)).map(a => a[1]) };
}
/** Whether a part of a square (its corners, sides and middle) lies within SIDE degrees of the way from `at` to `look`. */
function ahead(square, at, look) {
  const way = Math.atan2(look.x - at.x, look.z - at.z), steps = [-HALF, 0, HALF];
  return steps.some(i => steps.some(j => Math.abs(Math.atan2(Math.sin(way - Math.atan2(square.at[0] + i - at.x, square.at[1] + j - at.z)), Math.cos(way - Math.atan2(square.at[0] + i - at.x, square.at[1] + j - at.z)))) < SIDE * Math.PI / 180));
}

export const FINE = { ask: 160, show: 100, keep: 120 }; // metres from the eye: what only a near eye sees of a square (its `near` file) is asked for, shown, and hidden again; a gutter 12 cm wide is a pixel at 100 m
/** Metres from the eye { x, y, z } to a square, the height over the land at `land` with it. */
export const eyeFrom = (square, { x, y, z }, land) => Math.hypot(awayFrom(square, x, z), Math.max(0, y - land - 10));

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

/** The lowest height of that net, and the one that half of it lies under. */
export function heightsOf({ y }) { const all = [...y].sort((a, b) => a - b); return { low: all[0], usual: all[all.length >> 1] }; }

/** The west and north edge { x, z } of a square on the map: the file's name has its place, counted east and north from `origin` (bloomfield.json `ground`). */
function cornerOf({ origin }, { file }) {
  const [east, north] = file.match(/(-?\d+)_(-?\d+)\.glb$/).slice(1).map(Number); return { x: origin[0] + east * 2 * HALF, z: origin[1] - (north + 1) * 2 * HALF };
}
/** Metres from (x, z) to a square of the map: 0 on it and on its edges. */
export function offSquare(ground, square, x, z) { const c = cornerOf(ground, square); return Math.hypot(Math.max(0, c.x - x, x - c.x - 2 * HALF), Math.max(0, c.z - z, z - c.z - 2 * HALF)); }

/** The plain ground of one square until its file is there, from the town's net of heights (bloomfield.json `ground`: rows of `wide` from north to south): { position, index }. */
export function plainGround(ground, square) {
  const { x0, z0, step, wide, y } = ground, corner = cornerOf(ground, square), rows = y.length / wide, side = 2 * HALF / step, position = [], index = [];
  const span = (v, from, n) => { const a = (v - from) / step; return [Math.max(0, a), Math.min(n - 1, a + side)]; };
  const [i0, i1] = span(corner.x, x0, wide), [j0, j1] = span(corner.z, z0, rows), n = i1 - i0 + 1;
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
/** Whether a tile of the campus is being unpacked: its bytes are here and it does not stand yet. One that is still on the line holds nothing up. */
export const unpacking = tiles => tiles.some(t => t.state === 'loading' && t.got >= t.bytes);

/** `wait` for pieces of work that share its turn: it is waited for again only when `slice` ms have gone by since the last turn began. Small pieces follow each other at once, and a long one ends the turn. `slice(waited)`: from what `wait` gives, the ms that the last picture took. */
export function sharing(wait, slice = () => 6, now = () => performance.now()) {
  let began = -Infinity, ms = 0;
  return async () => { if (now() - began < ms) return; ms = slice(await wait()); began = now(); };
}

/** One job after the other, each when `turn()` lets it: gives what the job gives, and one that fails holds up nothing. */
export function inOrder(turn) {
  let last = Promise.resolve();
  return job => { const mine = last.then(turn).then(job); last = mine.catch(() => {}); return mine; };
}
