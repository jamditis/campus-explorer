// Images for textures, decoded before their first draw. A texture made from an <img> is decoded on the main thread when
// it is first drawn; the campus's first frame drew two dozen of them at once, which held a phone for over a second. An
// ImageBitmap is decoded on another thread while it loads.
import { Source } from 'three';
import { fetchBytes } from './fetching.js';

/**
 * Show `image` in `texture` when the graphics chip has it. A texture that is worn already would be sent by the next picture, which waits for it, 50 ms for one of 2048 x 2048 on a phone:
 * so another texture takes it there, when its turn in the line comes (`pictures.toChip`), and the two share what is on the chip, as three.js does for two textures of one source. `origin`: as for pictures.js lend.
 */
export async function wearSent(texture, image, origin, { renderer, pictures }) {
  const ahead = texture.clone(), source = ahead.source = new Source(image); ahead.needsUpdate = true;
  await pictures?.toChip?.(ahead); renderer.initTexture(ahead);
  texture.dispose(); texture.source = source; texture.version++; // not needsUpdate: that would send the source again
  renderer.initTexture(texture); ahead.dispose();
  await pictures?.lend(new Map([[texture, origin]])); texture.onUpdate?.(texture); // it is there, so its picture can go
}

async function behindTiles(url) {
  const res = await fetch(url, { priority: 'low' }); // what the browser gives an <img>
  if (!res.ok) throw Object.assign(new Error(`${url}: ${res.status}`), { status: res.status });
  return res.blob();
}

/**
 * Load the image at `url` into `texture` and mark it for upload; resolves to the texture. The texture's own `flipY`
 * says which way up the image goes. An ImageBitmap has to be flipped as it is decoded, so `flipY` is false after that.
 * A browser that cannot do it gets an <img>.
 * `first`: a webp that other downloads wait for (viewer/hold.js). It shares the connection with the tiles, and fails
 * after 30 s with no data, so the caller has to try again; `signal` stops it. Every other image goes behind the tiles.
 * `pictures` (viewer/pictures.js) lets the image go once the GPU has it, and brings it back after a lost context: until
 * then the texture shows `rgba`. Without it the texture keeps its image.
 * `renderer`: the picture goes to the chip first, in the line of the tiles (wearSent).
 */
export async function loadInto(texture, url, { first = false, signal = null, pictures = null, rgba, renderer = null } = {}) {
  const flip = texture.flipY, blob = first ? new Blob([await fetchBytes(url, { signal })], { type: 'image/webp' }) : await behindTiles(url);
  let image = null;
  try {
    image = await createImageBitmap(blob, { imageOrientation: flip ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    texture.flipY = false;
  } catch {
    const src = URL.createObjectURL(blob); image = new Image(); image.src = src;
    try { await image.decode(); } finally { URL.revokeObjectURL(src); }
  }
  if (renderer) { await wearSent(texture, image, { url, flip, rgba }, { renderer, pictures }); return texture; }
  // the GPU texture of a stand-in has fixed storage of its size: dispose frees it (looked up by the old source), and the
  // next draw makes a new one of the file's size
  texture.dispose(); texture.source = new Source(image); texture.needsUpdate = true;
  await pictures?.lend(new Map([[texture, { url, flip, rgba }]]));
  return texture;
}
