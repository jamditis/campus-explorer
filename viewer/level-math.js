// Which of its levels a thing is drawn with: the coarsest whose error cannot be seen on this screen. A level is a
// lighter version of the same thing with a known error, the farthest (m) the true surface lies from it (but for specks of
// about that size, which it leaves out). Pure, no three: used for the campus squares (square-math.js) and for the land
// round them (land-levels.js).

/** A level is taken when its error is at most half a pixel, and kept until 0.6 of one, so a step back and forth changes nothing. */
export const SHOW = 0.5, KEEP = 0.6;

/**
 * The angle (radians) of one pixel in the middle of the picture: `fov` the camera's angle from top to bottom in degrees,
 * `height` that of the drawing buffer in pixels.
 */
export const pixelAngle = (fov, height) => 2 * Math.tan(fov * Math.PI / 360) / height;

/**
 * The level to draw, as a number into `errors`, or -1 when none is there to draw. `errors`: the error (m) of each level,
 * finest first; the full version has 0; a level that this thing does not have is `undefined`. `distance`: from the eye to the nearest
 * point of its box (m). `held`: the level drawn now, -1 for none. `ready(i)`: whether level `i` is in memory. While the
 * right level is not in, the next finer one stands in, or, when there is none, the next coarser one: never nothing.
 */
export function levelFor(distance, errors, angle, held = -1, ready = () => true) {
  const pixels = i => errors[i] / (Math.max(distance, 0.01) * angle), there = i => errors[i] !== undefined && ready(i);
  let right = 0;
  for (let i = 1; i < errors.length; i++) if (pixels(i) <= (i === held ? KEEP : SHOW)) right = i;
  for (let i = right; i >= 0; i--) if (there(i)) return i;
  for (let i = right + 1; i < errors.length; i++) if (there(i)) return i;
  return -1;
}

/** The `errors` of piece `cell` of a land tile: 0 for the tile's own, then each of the manifest's `levels` that has the piece. */
export const landErrors = (levels, cell) => [0, ...levels.map(l => (l.cells.includes(cell) ? l.err : undefined))];
