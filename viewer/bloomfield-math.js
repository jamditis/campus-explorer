// Pure. Which squares of Bloomfield come first. No three, no DOM.

const HALF = 80, NEAR = 230; // half a square of the map; metres round the visitor that are in before the cover goes

/** Metres from (x, z) to the nearest point of a square. */
export const awayFrom = ({ at }, x, z) => Math.hypot(Math.max(0, Math.abs(at[0] - x) - HALF), Math.max(0, Math.abs(at[1] - z) - HALF));

/** `squares` as those round the spot where the visitor begins and the others, both the nearest first. */
export function beginWith(squares, { x, z }) {
  const all = squares.map(s => [awayFrom(s, x, z), s]).sort((a, b) => a[0] - b[0]), n = all.filter(([d]) => d < NEAR).length;
  return { first: all.slice(0, n).map(a => a[1]), rest: all.slice(n).map(a => a[1]) };
}
