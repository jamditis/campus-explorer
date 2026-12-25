// Windows on the town's houses (far_houses.glb): the file has bare walls, and the wall's shader (look.js cityLights) draws the
// panes, dark by day and one by one lit after dark, so they cost no triangle and no byte. Pure, tested in
// tests/house-math.test.mjs.

/** Metres of wall for one window, of height for one storey, and what of a wall's foot is ground, plinth or steps up to the floor (the wall begins 0.3 m under the lowest ground at the house). UNVERIFIED: usual for such houses. */
export const WIDE = 2.9, STOREY = 2.8, PLINTH = 1;
/** What of a cell is left under the lowest storey: less than where a window begins in its cell (look.js), so none stands cut off at the foot. */
const FOOT = 0.15;

/**
 * Where each corner of a mesh lies in its wall's grid of windows: (cells along the wall, storeys down from the eave). `P`
 * holds the corners of single triangles, nine numbers each. Every triangle of a wall reaches from its foot to the eave and from
 * end to end (tools/web-export/farhouse.py), so the grid ends with a whole cell at both ends and at the eave. Each wall's grid
 * begins at whole numbers of its own, by its place: they choose which of its windows are lit (look.js cityLights), so no two walls that
 * one sees together show the same ones. Roofs, gables and walls too small for a window get (-1, -1).
 */
export function houseCells(P) {
  const out = new Float32Array(P.length / 9 * 6).fill(-1);
  for (let t = 0, o = 0; t < P.length; t += 9, o += 6) {
    const y = [P[t + 1], P[t + 4], P[t + 7]], low = Math.min(...y), high = Math.max(...y), rows = Math.floor((high - low - PLINTH) / STOREY + 0.35);
    if (rows < 1) continue;
    // an upright wall: its longest side in plan is its length, and the third corner stands over one of its ends
    let far = 0, a = 0, b = 0; for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) { const d = Math.hypot(P[t + i * 3] - P[t + j * 3], P[t + i * 3 + 2] - P[t + j * 3 + 2]); if (d > far) { far = d; a = i; b = j; } }
    const cells = Math.floor(far / WIDE + 0.35), c = 3 - a - b; if (!cells) continue;
    const gap = k => Math.hypot(P[t + c * 3] - P[t + k * 3], P[t + c * 3 + 2] - P[t + k * 3 + 2]); if (Math.min(gap(a), gap(b)) > 0.12) continue;
    // counted from the end that lies west (north for a wall that runs north), so that the wall's two triangles agree
    const x = P[t + a * 3] - P[t + b * 3], z = P[t + a * 3 + 2] - P[t + b * 3 + 2], first = Math.abs(x) > Math.abs(z) ? x < 0 : z < 0, deep = (high - low) / (rows + FOOT);
    // the middle of the wall, to half a metre, so that its two triangles agree
    const m = Math.round(P[t + a * 3] + P[t + b * 3]) * 7 + Math.round(P[t + a * 3 + 2] + P[t + b * 3 + 2]) * 31, dx = (m % 97 + 97) % 97, dy = (m % 29 + 29) % 29;
    for (let k = 0; k < 3; k++) { const atA = k === a || k === c && gap(a) < gap(b); out[o + k * 2] = dx + (atA === first ? 0 : cells); out[o + k * 2 + 1] = dy + (high - y[k]) / deep; }
  }
  return out;
}
