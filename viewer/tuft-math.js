// Pure. The grass tufts round the camera (viewer/scenery.js draws them). Each has its place in the world: a cell of the ground gives it by a hash, so a tuft stands where it
// stood before, however the camera goes, and what is known of a cell is kept. Asking the ground is the dear part, a ray for each cell.

/** Metres round the camera with tufts; they shrink away from WHOLE on. So far (m) the camera goes until they are laid again. */
export const REACH = 15, STEP = 2.5;
/** The most tufts at a time: where lawn is all round, they stand thinner. */
export const MOST = 6000;
const WHOLE = 9, CELL = REACH * Math.sqrt(Math.PI / (MOST * 1.6)); // MOST * 1.6 cells in the circle: 13.6 a square metre
const RANKS = 32;      // the cells in as many turns: each turn is spread over the whole circle, and it ends with the turn that has enough
const STOREY = 8;      // m: the eye is over ground so much higher or lower, and a ray from there may meet another level
const KEEP = 40000;    // cells

const mix = h => { h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D); h = Math.imul(h ^ (h >>> 12), 0x297A2D39); return (h ^ (h >>> 15)) >>> 0; };
const hash = (i, j) => mix(Math.imul(i, 0x1F123BB5) ^ Math.imul(j, 0x5F356495));
/** The tuft of a cell: its place, turn and size, and `rank`, the turn it is asked in. */
function tuftOf(i, j) {
  let h = hash(i, j); const next = () => (h = mix(h + 0x6D2B79F5)) / 4294967296;
  return { rank: h % RANKS, x: (i + next()) * CELL, z: (j + next()) * CELL, turn: next() * Math.PI * 2, wide: 0.8 + next() * 0.4, tall: 0.8 + next() * 0.5, tone: 0.9 + next() * 0.2, y: undefined };
}

/** `ask(x, z, top)`: the height of the lawn under a point at `top`, null where there is none, undefined when that cannot be told yet: it is asked again the next time. */
export function createTufts(ask) {
  const known = new Map(); // cell: its tuft; `y` as ask() gave it
  let cx = 0, cz = 0, top = null, turns = null, turn = 0, at = 0, found = 0;
  const far = (t, r) => (t.x - cx) ** 2 + (t.z - cz) ** 2 > r * r;
  return {
    /** Tufts round (x, z), over ground that a ray from `from` meets first: step() does the work. */
    start(x, z, from) {
      if (top !== null && Math.abs(from - top) > STOREY) known.clear(); if (!known.size) top = from;
      cx = x; cz = z; turn = at = found = 0; turns = Array.from({ length: RANKS }, () => []);
      if (known.size > KEEP) for (const [k, t] of known) if (far(t, 2 * REACH)) known.delete(k);
      const n = Math.ceil(REACH / CELL), ci = Math.floor(x / CELL), cj = Math.floor(z / CELL);
      for (let i = ci - n; i <= ci + n; i++) for (let j = cj - n; j <= cj + n; j++) {
        const k = i * 1048576 + j; let t = known.get(k); if (!t) known.set(k, t = tuftOf(i, j));
        if (!far(t, REACH)) turns[t.rank].push(t);
      }
    },
    /** Ask on while `go()`. True when all have been asked. */
    step(go) {
      for (; turn < RANKS && found < MOST; turn++, at = 0) {
        for (const list = turns[turn]; at < list.length; at++) {
          const t = list[at]; if (t.y === undefined) { if (!go()) return false; t.y = ask(t.x, t.z, top); }
          if (t.y != null) found++;
        }
      }
      return true;
    },
    /** Each tuft that stands, as far as they are asked: `f(tuft, y, size)`, size 1 to WHOLE and 0 at REACH. */
    each(f) {
      let n = 0;
      for (const list of turns ?? []) for (const t of list) {
        if (t.y == null) continue; if (n++ >= MOST) return;
        const d = Math.min(1, Math.max(0, (Math.hypot(t.x - cx, t.z - cz) - WHOLE) / (REACH - WHOLE))); f(t, t.y, 1 - d * d * (3 - 2 * d));
      }
    },
    forget() { known.clear(); },
    get size() { return known.size; },
  };
}
