// Room in a block of fixed size, handed out in pieces and given back: where a part's points and corners lie in a page of
// viewer/parts.js. First fit, and what is given back joins the free room beside it. Pure.

/** `size` places: `take(n)` gives the start of `n` in a row, or -1 when no gap is that long; `give(start, n)` frees them. */
export function createSlots(size) {
  let gaps = size > 0 ? [[0, size]] : []; // [start, length], by start, never two that touch
  return {
    size,
    take(n) {
      const i = gaps.findIndex(g => g[1] >= n); if (i < 0 || n <= 0) return -1;
      const g = gaps[i], at = g[0];
      if (g[1] === n) gaps.splice(i, 1); else { g[0] += n; g[1] -= n; }
      return at;
    },
    give(start, n) {
      let i = gaps.findIndex(g => g[0] > start); if (i < 0) i = gaps.length;
      const before = gaps[i - 1], after = gaps[i], joins = before && before[0] + before[1] === start, meets = after && start + n === after[0];
      if (joins && meets) { before[1] += n + after[1]; gaps.splice(i, 1); } else if (joins) before[1] += n; else if (meets) { after[0] = start; after[1] += n; } else gaps.splice(i, 0, [start, n]);
    },
    /** Places that nobody has. */
    get free() { return gaps.reduce((n, g) => n + g[1], 0); },
    get gaps() { return gaps.map(g => [...g]); },
  };
}
