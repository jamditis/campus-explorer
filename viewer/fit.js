// Texture size limits for the lite profile (phones). iOS Safari reloads a tab that holds too much memory, and a
// decoded image costs its width x height x 4 bytes in the page and again on the GPU. The scripted area's baked
// facade sheets run to 2950 px; at full size they held most of a phone's texture memory.

/** Longest side in pixels in the lite profile: a full tile's images, a far version's. */
export const LITE_TEX = { tile: 1024, far: 512 };

const fitting = new WeakMap(); // original image -> promise of its resized ImageBitmap

/**
 * `im` itself when its longest side is within `max` (or it is not a decoded image), else a promise of a copy
 * resized to `max` on its longest side. Each original is resized once, so callers that share it wait on the same
 * copy, and an ImageBitmap original is closed as soon as the copy exists. Await the result before the texture's
 * first upload. A failed resize, or a browser without createImageBitmap, keeps the original.
 */
export function fitImage(im, max) {
  const w = im?.width, h = im?.height;
  if (!w || !h || Math.max(w, h) <= max || typeof createImageBitmap !== 'function') return im; // no ImageBitmap: GLTFLoader's image elements stay as they are
  if (!(im instanceof ImageBitmap || im instanceof HTMLImageElement)) return im;
  if (!fitting.has(im)) {
    const k = max / Math.max(w, h);
    fitting.set(im, createImageBitmap(im, {
      resizeWidth: Math.max(1, Math.round(w * k)), resizeHeight: Math.max(1, Math.round(h * k)),
      // as GLTFLoader's ImageBitmapLoader decodes: no premultiply, no conversion. 'medium': in WebKit an ImageBitmap
      // resized at 'high' costs about 4 times as long in its upload (iOS Simulator, 2048 px: 250 ms against 50 ms)
      resizeQuality: 'medium', premultiplyAlpha: 'none', colorSpaceConversion: 'none',
    }).then(small => { im.close?.(); return small; }, e => { console.warn('texture kept at full size', e); return im; }));
  }
  return fitting.get(im);
}
