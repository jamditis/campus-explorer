// What the wooden houses of the towns wear, drawn in code: "siding", boards that lap one over the next, and
// "shingle", asphalt shingles on a roof. RGB keeps the mid-grey mean (about sRGB 160) that look.js expects of every
// category texture; alpha is height, and `relief` the metres its whole range stands for (relief-math.js).
import { hash2 } from './treecards-math.js';

/** Boards 11 cm to the weather. Walls sample with v = world up, so the boards lie level on every wall. */
export const SIDING = { size: 1.1, px: 256, board: 0.11, relief: 0.012 };
/** Granules in blotches a tab wide, with no direction: a slope's courses do not follow the world's axes. */
export const SHINGLE = { size: 2.4, px: 256, tab: 0.3, relief: 0.006 };

/** RGBA pixels of one tile of boards, px x px, seamless (the tile holds whole boards). */
export function sidingPixels({ size, px, board } = SIDING) {
  const n = Math.round(size / board), out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) {
    const at = (y + 0.5) / px * n, row = Math.floor(at), f = at - row; // f: from the foot of a board to its head
    const lap = Math.min(1, (1 - f) / 0.1); // under the next board's edge: a thin line of shade
    for (let x = 0; x < px; x++) {
      const i = (y * px + x) * 4, tone = 165 - 74 * (1 - lap) + 5 * (hash2(row, 7) - 0.5) + 6 * (hash2(x >> 5, row) - 0.5);
      out[i] = out[i + 1] = out[i + 2] = Math.round(tone); out[i + 3] = Math.round(235 - 170 * f);
    }
  }
  return out;
}

/** RGBA pixels of one tile of shingles, px x px, seamless. */
export function shinglePixels({ size, px, tab } = SHINGLE) {
  const n = Math.round(size / tab), out = new Uint8Array(px * px * 4);
  const smooth = (x, y, k) => { // noise of k cells to the tile, which wraps
    const u = x / px * k, v = y / px * k, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b);
    const at = (p, q) => hash2((p + k) % k + 31 * k, (q + k) % k);
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t;
  };
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
    const i = (y * px + x) * 4, lot = smooth(x, y, n) - 0.5, wide = smooth(x, y, 3) - 0.5, grain = hash2(x, y + 977) - 0.5;
    const tone = Math.round(160 + 34 * lot + 14 * wide + 38 * grain);
    out[i] = out[i + 1] = out[i + 2] = tone; out[i + 3] = Math.round(140 + 60 * lot + 90 * grain);
  }
  return out;
}
