// The plan cells a grid index holds, answered for a whole box at once: the sums over x and y let `meet` ask one
// question for any box, where a loop over its cells takes 4 million steps for a triangle of the 4 km skirt. Pure.

/** A cell's key, from its whole-number x and y. */
export const cellId = (x, y) => (x + 1e5) * 4e5 + y + 1e5;

/** The summed counts of the cells with `keys` (cellId): { x0, x1, y0, y1, w, s }, s[(x - x0) * w + y - y0] the cells left of x and below y. */
export function sumCells(keys) {
  const at = Float64Array.from(keys), X = k => Math.floor(k / 4e5) - 1e5, Y = k => k % 4e5 - 1e5;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const k of at) { const x = X(k), y = Y(k); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  if (!at.length) return { x0: 0, x1: -1, y0: 0, y1: -1, w: 1, s: new Int32Array(1) };
  const w = y1 - y0 + 2, s = new Int32Array((x1 - x0 + 2) * w);
  for (const k of at) s[(X(k) - x0 + 1) * w + Y(k) - y0 + 1] = 1;
  for (let i = w; i < s.length; i++) if (i % w) s[i] += s[i - 1] + s[i - w] - s[i - w - 1];
  return { x0, x1, y0, y1, w, s };
}

/** Whether a cell of x0..x1, y0..y1 (whole numbers, ends included) is held. */
export function meet(g, x0, x1, y0, y1) {
  const l = Math.max(x0, g.x0) - g.x0, h = Math.min(x1, g.x1) - g.x0 + 1, d = Math.max(y0, g.y0) - g.y0, u = Math.min(y1, g.y1) - g.y0 + 1;
  return l < h && d < u && g.s[h * g.w + u] - g.s[l * g.w + u] - g.s[h * g.w + d] + g.s[l * g.w + d] > 0;
}
