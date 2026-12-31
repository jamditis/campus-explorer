// The end of a movement: how much of what is left of a drag one frame passes on, and how far the picture moved between two
// frames, so that the loop (app.js) draws no frame that nobody can see. Pure.

const PASS = 0.08; // the share of a drag that OrbitControls passes on in a 60th of a second (its dampingFactor)
/** The share for a frame of `dt` seconds: a drag goes on for the same time at every frame rate. */
export const glideShare = dt => 1 - (1 - PASS) ** (dt * 60);

/** Pixels a second: a glide or a flight slower than this has ended. A fifteenth of a pixel a frame at 60 a second. */
export const GLIDE_END = 4;
/** Pixels: a view that has moved less than this since the last picture has not moved. */
export const SEEN_PX = 0.05;

// where on the picture the movement is measured: its middle and its corners
const SPOTS = [[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1]];
/**
 * How far the picture moved between two camera poses `a` and `b` (matrixWorld elements), pixels: the most at the middle or
 * a corner, of things `near` metres away and of things far off. `tan`: half the lens's angle; `height`: of the picture.
 */
export function pictureShift(a, b, { tan, aspect, height, near }) {
  const tx = a[12] - b[12], ty = a[13] - b[13], tz = a[14] - b[14]; let most = 0;
  for (const [u, v] of SPOTS) {
    const x = u * tan * aspect, y = v * tan; // the point (x, y, -1) before the camera `a`, as a direction of the world
    const wx = a[0] * x + a[4] * y - a[8], wy = a[1] * x + a[5] * y - a[9], wz = a[2] * x + a[6] * y - a[10];
    for (const far of [0, 1 / near]) { // the same point 1 m out, or `near` metres with the eye's own move scaled to it
      const px = wx + tx * far, py = wy + ty * far, pz = wz + tz * far;
      const depth = -(b[8] * px + b[9] * py + b[10] * pz);
      if (depth < 1e-3) return Infinity; // behind the new camera: another view
      const dx = (b[0] * px + b[1] * py + b[2] * pz) / depth - x, dy = (b[4] * px + b[5] * py + b[6] * pz) / depth - y;
      most = Math.max(most, Math.hypot(dx, dy));
    }
  }
  return most / tan * height / 2;
}

/**
 * The near plane (metres) of an orbit whose eye is `rise` metres over what it looks at: `least` near the ground, farther from the air, where nothing comes
 * close. The depth of a pixel is so much finer: with 0.5 m, two surfaces 1 cm apart are one from 300 m away, and a roof flickers with the coping under it.
 */
export const orbitNear = (rise, least) => Math.min(8, Math.max(least, rise * 0.015));
