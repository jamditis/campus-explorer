// Pure. The ambient sound mix: each layer's gain from the sun, the camera's height over the ground and its
// distance to the nearest street. viewer/sound.js plays the layers; docs/VIEWER.md "Ambient sound" explains the mix.

/** The loops in viewer/sound/, in mixing order. */
export const LAYERS = ['birds', 'insects', 'traffic', 'wind'];

export function smoothstep(a, b, x) {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

/**
 * The street segments of viewer/paths.json (edges with the `street` flag) as a flat [x1, z1, x2, z2, ...] list.
 * @param {{ nodes: number[], edges: number[][], flags: { street: number } }} paths
 */
export function streetSegments(paths) {
  const { nodes, edges } = paths, bit = paths.flags?.street ?? 4, out = [];
  for (const [a, b, flags] of edges) {
    if (flags & bit) out.push(nodes[a * 2], nodes[a * 2 + 1], nodes[b * 2], nodes[b * 2 + 1]);
  }
  return Float32Array.from(out);
}

/** Horizontal distance in metres from (x, z) to the nearest segment; Infinity with no segments. */
export function roadDistance(x, z, segs) {
  let best = Infinity;
  for (let i = 0; i < segs.length; i += 4) {
    const ax = segs[i], az = segs[i + 1], dx = segs[i + 2] - ax, dz = segs[i + 3] - az;
    const len2 = dx * dx + dz * dz;
    const t = len2 > 0 ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / len2)) : 0;
    const ex = ax + t * dx - x, ez = az + t * dz - z, d2 = ex * ex + ez * ez;
    if (d2 < best) best = d2;
  }
  return Math.sqrt(best);
}

/**
 * Gain of each layer (0 to 1, before the master gain).
 * - birds by day: from civil dawn (sun 6 degrees under the horizon) to full at 4 degrees up;
 * - insects after dark: from the sun 10 degrees under the horizon, fading out as it reaches the horizon;
 *   birds and insects overlap at dusk and dawn;
 * - both fade as the camera rises: full at 40 m over the ground, gone at 400 m;
 * - traffic: a faint hum everywhere that rises within about 100 m of a street (inverse distance, the camera's
 *   height counted in), half as loud at night;
 * - wind: under everything, louder high up.
 * @param {{ elevation: number, height: number, road: number }} at sun elevation in degrees, camera height over
 *   the ground in metres, horizontal distance to the nearest street in metres
 */
export function layerGains({ elevation, height, road }) {
  const h = Math.max(0, height || 0);
  const day = smoothstep(-6, 4, elevation), night = 1 - smoothstep(-10, 0, elevation);
  const ground = 1 - smoothstep(40, 400, h);
  const near = Math.min(1, 25 / Math.max(25, Math.hypot(isFinite(road) ? road : 1e6, h)));
  return {
    birds: 0.55 * day * ground,
    insects: 0.5 * night * ground,
    traffic: (0.05 + 0.45 * near) * (0.5 + 0.5 * day),
    wind: 0.16 + 0.3 * smoothstep(30, 500, h),
  };
}

/**
 * The part of a decoded loop to repeat: skips the silent samples an encoder adds at either end (AAC priming,
 * Opus padding), up to `max` samples each side, so the loop has no gap.
 * @param {Float32Array} data one channel
 * @returns {{ start: number, end: number }} sample indices, end exclusive
 */
export function loopBounds(data, max = 4096, floor = 1e-4) {
  let start = 0, end = data.length;
  while (start < max && start < end - 1 && Math.abs(data[start]) < floor) start++;
  while (data.length - end < max && end > start + 1 && Math.abs(data[end - 1]) < floor) end--;
  return { start, end };
}

/**
 * Join the loop's end to its start: ramps the last `n` samples so the last one meets the first, which removes the
 * click a lossy codec leaves at the edges of a file. Changes `data` in place.
 * @param {Float32Array} data one channel
 * @param {{ start: number, end: number }} bounds from loopBounds
 */
export function joinSeam(data, { start, end }, n = 256) {
  n = Math.min(n, end - start);
  const delta = data[start] - data[end - 1];
  for (let k = 0; k < n; k++) data[end - n + k] += delta * (k + 1) / n;
}
