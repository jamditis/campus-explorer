// What the wooden houses of the towns wear, drawn in code: "siding", boards that lap one over the next, and
// "shingle", asphalt shingles on a roof. RGB keeps the mid-grey mean (about sRGB 160) that look.js expects of every
// category texture; alpha is height, and `relief` the metres its whole range stands for (relief-math.js).
import { hash2 } from './treecards-math.js';

/** Boards 11 cm to the weather. Walls sample with v = world up, so the boards lie level on every wall. */
export const SIDING = { size: 1.1, px: 256, board: 0.11, relief: 0.012 };
/** Courses 15 cm to the weather of tabs 30 cm wide, each course half a tab aside. u runs along the eave, v up the slope.
 *  The tabs are all alike here: the shader gives each its own tone (`tpTab`, triplanar-math.js), so that no group of them comes again. */
export const SHINGLE = { size: 2.4, px: 256, tab: 0.3, course: 0.15, relief: 0.006 };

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

/** RGBA pixels of one tile of shingles, px x px, seamless (the tile holds whole tabs and an even number of courses). */
export function shinglePixels({ size, px, tab, course } = SHINGLE) {
  const tabs = Math.round(size / tab), rows = Math.round(size / course), out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) {
    const at = (y + 0.5) / px * rows, row = Math.floor(at), f = at - row, lap = Math.min(1, (1 - f) / 0.16); // f: from the foot of a tab to its head, under the next course's edge
    for (let x = 0; x < px; x++) {
      const u = ((x + 0.5) / px * tabs + row % 2 / 2) % tabs, slot = Math.min(1, Math.abs(u - Math.round(u)) / 0.045), grain = hash2(x, y + 977) - 0.5;
      const i = (y * px + x) * 4, tone = 171 - 46 * (1 - lap) - 30 * (1 - slot) + 30 * grain;
      out[i] = out[i + 1] = out[i + 2] = Math.round(tone); out[i + 3] = Math.round((225 - 130 * f) * (0.55 + 0.45 * slot) + 24 * grain);
    }
  }
  return out;
}
