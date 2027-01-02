// Pure. The street map of the land past campus (tools/web-export/streetmap.py), read for a point of the ground: viewer/ground-look.js draws its asphalt on the lawn there,
// and no grass may stand on it.
import { STREET } from './farview-math.js';

/** Metres from (x, z) to the nearest edge of a street, more than 0 on the street; -Infinity past the map. `map`: { w, h, data } a byte a texel, `half` the map's half width in metres round the origin. The card reads the picture the same way. */
export function streetDepth({ w, h, data, half }, x, z) {
  const u = (x + half) / (2 * half), v = (z + half) / (2 * half);
  if (!(u > 0 && v > 0 && u < 1 && v < 1)) return -Infinity;
  const px = Math.min(w - 1, Math.max(0, u * w - 0.5)), pz = Math.min(h - 1, Math.max(0, v * h - 0.5)), i = Math.min(w - 2, Math.floor(px)), j = Math.min(h - 2, Math.floor(pz)), a = px - i, b = pz - j, at = j * w + i;
  const byte = (data[at] * (1 - a) + data[at + 1] * a) * (1 - b) + (data[at + w] * (1 - a) + data[at + w + 1] * a) * b;
  return (byte - STREET.zero) / STREET.scale;
}
