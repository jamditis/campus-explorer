// What stands for a square of the campus: its full tiles, or in each of its cells one of its lighter levels, and which
// files of those are to be in memory. A square is 160 m wide and has up to four cells of 80 m
// (tools/web-export/levels.mjs). Pure, no three: viewer/levels.js does as it says. docs/STATE-MACHINES.md "Detail levels"
import { levelFor, SHOW } from './level-math.js';

/** Pixels that a square may be off on the screen and still pass for a while: the first view opens on it, and a phone lets its full tiles go. */
export const ROUGH = 2;

/**
 * The squares of the manifest's `levels` over `tiles`, as { at, errors, tiles, cells, files }: `errors` has 0 for the full
 * tiles before those of the levels, and `files` begins with level 1. Each tile of a square gets it as `square`; a centred one
 * of no square (a tower clock), or of one with nothing to see (trunks that only stop a walker), stands `alone`: in memory everywhere. A
 * manifest without levels has no squares, and none alone.
 */
export function joinSquares(tiles, levels) {
  if (!levels) return [];
  const by = new Map(tiles.map(t => [t.file, t])), errors = [0, ...levels.errors];
  const squares = levels.squares.map(s => {
    const square = { at: s.at, errors, tiles: s.tiles.flatMap(f => by.get(f) ?? []), cells: s.cells.map(({ q, box }) => ({ q, box, now: -1, want: -1 })) };
    square.files = s.files.map((file, i) => ({ file, bytes: s.bytes[i], k: i + 1, base: i === s.files.length - 1, square })); return square;
  }).filter(s => s.tiles.length && s.cells.length);
  for (const square of squares) for (const t of square.tiles) t.square = square;
  for (const t of tiles) if (t.center && !t.square) t.alone = true;
  return squares;
}

/** Metres from { x, y, z } to a box [x0, y0, z0, x1, y1, z1]; without `y` over the ground alone. */
export const boxAway = (b, { x, y, z }) => Math.hypot(Math.max(b[0] - x, 0, x - b[3]), y === undefined ? 0 : Math.max(b[1] - y, 0, y - b[4]), Math.max(b[2] - z, 0, z - b[5]));
/** The same to the nearest cell of a square. */
export const squareAway = (square, p) => Math.min(...square.cells.map(c => boxAway(c.box, p)));
/** How many pixels an error of `metres` comes to at `away` metres; `angle`: of one pixel (level-math.js pixelAngle). undefined, for nothing there: Infinity. */
export const pixelsOf = (metres, away, angle) => (metres === undefined ? Infinity : metres && metres / (Math.max(away, 0.01) * angle));
/** From so many metres on an error is as good as none. */
export const reachOf = (metres, angle) => metres / (SHOW * angle);

/**
 * What each cell of a square draws: 0 for the full tiles, which only the square as a whole can draw, the number of a level, or -1 while
 * nothing is in. `away`: metres to each cell; `isIn(k)`: whether level k, or all of the full tiles (0), is in memory. What a
 * cell draws now (`cell.now`) stays a little longer (level-math.js KEEP).
 */
export function drawIn(square, away, angle, isIn) {
  const now = square.cells.map((c, i) => levelFor(away[i], square.errors, angle, c.now, isIn));
  return now.includes(0) ? now.map(() => 0) : now;
}

/** How many pixels the worst cell of a square would be off without its full tiles. */
export const bareOf = (square, away, angle, isIn) => Math.max(...away.map(d => pixelsOf(square.errors[levelFor(d, square.errors, angle, -1, k => k > 0 && isIn(k))], d, angle)));

/**
 * How many pixels the worst of a square's cells in view (`seen`) is off now. One that draws the first level counts as none: the first view does
 * not wait for full tiles.
 */
export const roughOf = (square, away, angle, seen) => Math.max(0, ...square.cells.map((c, i) => (!seen[i] || c.now === 0 || c.now === 1 ? 0 : pixelsOf(square.errors[c.now], away[i], angle))));

/**
 * The level that each cell of a square asks for: what it is to draw, for the first one where that is the full tiles, until those are in. 0 for no
 * level: the full tiles draw the whole square and stay (`stays`). `steps`: how much coarser than what the eye needs, of STEP each (stepsOf). What
 * a cell asked for last (`cell.want`) stays a little longer.
 */
export function asksOf(square, away, angle, steps = 0, stays = false) {
  if (stays && square.cells.some((c, i) => levelFor(away[i], square.errors, angle, c.now) === 0)) return square.cells.map(() => 0);
  return square.cells.map((c, i) => Math.max(1, levelFor(away[i], square.errors, angle * STEP ** steps, c.want)));
}

const STEP = 1.1, MOST = 14, EASY = 0.92; // up to 1.9 pixels, under ROUGH; finer again when that leaves a little room, so that nothing goes to and fro
/**
 * How many steps coarser than what the eye needs all levels are asked for, so that they fit under `cap` together. Without it the far ones would find no
 * place and stand many pixels off, and at the edge of the cap files would come and go. `now`: the steps of the last look; `needs(steps)`: bytes.
 */
export function stepsOf(now, needs, cap) {
  let n = now; while (n > 0 && needs(n - 1) <= cap * EASY) n--;
  while (n < MOST && needs(n) > cap) n++;
  return n;
}

const STEADY = 0.85; // a file in memory counts as nearer by so much: at the cap two of them do not take turns
/**
 * Which level files are to be in memory: { want: a Set, drop: what is in memory and is to go, the first first, cut: what is asked for and
 * finds no place, held: bytes of what is wanted }. `files`: [{ away: metres to the cells that ask for it or draw it, Infinity where none does; later:
 * the same for a view that is to come, after all that is asked for now; spare: metres to its square; base: true for a last level, which always stays; here: in memory or on its way; holds: [[key, bytes]] as near-math.js contentsOf
 * says it: a picture that several show counts once }]. What nothing asks for stays while there is room.
 */
export function chooseFiles(files, cap = Infinity) {
  const want = new Set(), cut = [], drop = [], counted = new Set(), rank = f => (f.base ? -1 : f.away * (f.here ? STEADY : 1)); let held = 0, full = false;
  const more = f => f.holds.reduce((n, [key, b]) => n + (counted.has(key) ? 0 : b), 0), take = f => { held += more(f); for (const [key] of f.holds) counted.add(key); want.add(f); };
  const asked = files.filter(f => f.base || f.away < Infinity).sort((a, b) => rank(a) - rank(b));
  const next = files.filter(f => !f.base && f.away === Infinity && f.later < Infinity).sort((a, b) => a.later * (a.here ? STEADY : 1) - b.later * (b.here ? STEADY : 1));
  const rest = files.filter(f => f.here && !f.base && f.away === Infinity && !(f.later < Infinity)).sort((a, b) => a.spare - b.spare);
  for (const f of [...asked, ...next]) {
    // the first that finds no place is the last to be asked for: a small one farther off would come and go
    if (!f.base && ((full && !f.here) || held + more(f) > cap)) { full = true; cut.push(f); if (f.here) drop.unshift(f); continue; }
    take(f);
  }
  for (const f of rest) if (!full && held + more(f) <= cap) take(f); else drop.unshift(f);
  return { want, drop, cut, held };
}

/**
 * Which file comes first: the last level of every square, so that all of the campus stands in outline, those in view and near before the
 * others; then the one whose cells are the most pixels off, those in view first. `f`: { base, seen, off, away, spare }.
 */
export const comesFirst = (a, b) => !!b.base - !!a.base || !!b.seen - !!a.seen || (a.base ? a.spare - b.spare : b.off - a.off || a.away - b.away);
