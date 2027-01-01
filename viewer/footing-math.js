// How a walking body meets the ground, in numbers: which way the lamps throw its shadow and how dark. Pure: no three.js.
// The shader that draws it is footing-glsl.js; look.js hands the one to the other.
import { poolAt } from './lamp-math.js';

const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
const CHEST = 1;    // m over the feet: where the light comes from is taken from there
const LOWEST = 0.4; // tangent of the lowest light: a shadow is at most 2.5 times as long as the body is high, and then too faint to see its end

/**
 * The one shadow that all lamps together throw of a body with its feet at (x, y, z): away from the middle of their light, and the darker the more
 * of it comes from one side. Between two lamps it draws in under the feet, fades and comes out on the other side; no lamp takes over from another.
 * @param {{ at: number[], k: number, h: number }[]} lamps heads, strength and height over the ground, as paintLamps takes them
 * @returns {{ to: number[], dark: number }} the unit vector to the light, and the share of it that the shadow takes, 0 to 1
 */
export function lampShadow(lamps, x, y, z) {
  let sum = 0, sx = 0, sy = 0, sz = 0;
  for (const { at, k, h } of lamps) {
    const dx = at[0] - x, dz = at[2] - z, far = Math.hypot(dx, dz), up = at[1] - y;
    const e = k * poolAt(far, h) * (1 - smooth(9, 18, up)) * smooth(-0.5, 0.5, up); // as lamp-glsl.js dims what hangs too high
    if (!(e > 0)) continue;
    const dy = Math.max(up - CHEST, LOWEST * far, 0.1), n = Math.hypot(far, dy);
    sum += e; sx += e * dx / n; sy += e * dy / n; sz += e * dz / n;
  }
  const n = Math.hypot(sx, sy, sz);
  return n > 0 ? { to: [sx / n, sy / n, sz / n], dark: n / sum } : { to: [0, 1, 0], dark: 0 };
}

/**
 * How much of the direct light the dark patch under the feet takes too. Where the shadow map draws the sun's own shadow that is enough, and the
 * patch keeps to the sky's light; after dark, under a grey sky (its shadows are blobs that miss a body) and without a shadow map it takes both.
 */
export const patchOnDirect = (elevation, { mapped, grey }) => (mapped && !grey ? 1 - smooth(-1, 6, elevation) : 1);
/** How dark the sun's shadow of the simple body is: only where no shadow map draws the real one (Low). `sun`, `shadow`: the weather's (weather-math.js). */
export const sunShadow = (elevation, { mapped, grey, sun, shadow }) => (mapped || grey ? 0 : smooth(0, 4, elevation) * Math.min(1, sun) * shadow);
