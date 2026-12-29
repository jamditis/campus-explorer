// Texture size limits for the lite profile (phones). iOS Safari reloads a tab that holds too much memory, and a
// decoded image costs its width x height x 4 bytes in the page and again on the GPU. The scripted area's baked
// facade sheets run to 2950 px; at full size they held most of a phone's texture memory.

import { aside } from './aside.js';

/** Longest side in pixels of a tile's images in the lite profile. */
export const LITE_TEX = 1024;

const fitting = new WeakMap(); // original image -> promise of its resized ImageBitmap

/**
 * `im` itself when its longest side is within `max` (or it is not a decoded image), else a promise of a copy
 * resized to `max` on its longest side. Each original is resized once, so callers that share it wait on the same
 * copy, and an ImageBitmap original is gone from here on: a worker scales it (aside.js), as the browser would do it on the page's thread. Await the
 * result before the texture's first upload. A failed resize, or a browser without createImageBitmap, keeps the original.
 */
export function fitImage(im, max) {
  if (fitting.has(im)) return fitting.get(im);
  const w = im?.width, h = im?.height;
  if (!w || !h || Math.max(w, h) <= max || typeof createImageBitmap !== 'function') return im; // no ImageBitmap: GLTFLoader's image elements stay as they are
  const bitmap = im instanceof ImageBitmap; if (!bitmap && !(im instanceof HTMLImageElement)) return im;
  const k = max / Math.max(w, h), how = {
    resizeWidth: Math.max(1, Math.round(w * k)), resizeHeight: Math.max(1, Math.round(h * k)),
    // as GLTFLoader's ImageBitmapLoader decodes: no premultiply, no conversion. 'medium': in WebKit an ImageBitmap
    // resized at 'high' costs about 4 times as long in its upload (iOS Simulator, 2048 px: 250 ms against 50 ms)
    resizeQuality: 'medium', premultiplyAlpha: 'none', colorSpaceConversion: 'none',
  };
  fitting.set(im, (bitmap ? aside('smaller', { image: im, how }) : createImageBitmap(im, how)).catch(e => { console.warn('texture kept at full size', e); return e.image ?? im; }));
  return fitting.get(im);
}
