// The relief of the pictures drawn in code (pavers, brick, flagstones, ribs): a normal map from the heights in their alpha
// channel. A height read from one screen pixel to the next, as the viewer did before, is noise near the camera.

/**
 * RGBA pixels of the normal map of a seamless picture, px x px: red along u, green along v (a later row is further along v,
 * as in a THREE.DataTexture), blue out of the face. `size`: metres per repeat, `relief`: metres from alpha 0 to alpha 255.
 */
export function reliefPixels(rgba, px, size, relief) {
  const out = new Uint8Array(px * px * 4), k = relief / 255 * px / (2 * size);
  for (let y = 0; y < px; y++) {
    const row = y * px, before = (y + px - 1) % px * px, after = (y + 1) % px * px;
    for (let x = 0; x < px; x++) {
      const a = k * (rgba[4 * (row + (x + px - 1) % px) + 3] - rgba[4 * (row + (x + 1) % px) + 3]);
      const b = k * (rgba[4 * (before + x) + 3] - rgba[4 * (after + x) + 3]), s = 127.5 / Math.sqrt(a * a + b * b + 1), i = 4 * (row + x);
      out[i] = Math.round(127.5 + a * s); out[i + 1] = Math.round(127.5 + b * s); out[i + 2] = Math.round(127.5 + s); out[i + 3] = 255;
    }
  }
  return out;
}
