// Images for textures, decoded before their first draw. A texture made from an <img> is decoded on the main thread when
// it is first drawn; the campus's first frame drew two dozen of them at once, which held a phone for over a second. An
// ImageBitmap is decoded on another thread while it loads.
import { Source } from 'three';
import { fetchBytes } from './fetching.js';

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
 */
export async function loadInto(texture, url, { first = false, signal = null, pictures = null, rgba } = {}) {
  const flip = texture.flipY, blob = first ? new Blob([await fetchBytes(url, { signal })], { type: 'image/webp' }) : await behindTiles(url);
  let image = null;
  try {
    image = await createImageBitmap(blob, { imageOrientation: flip ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    texture.flipY = false;
  } catch {
    const src = URL.createObjectURL(blob); image = new Image(); image.src = src;
    try { await image.decode(); } finally { URL.revokeObjectURL(src); }
  }
  // the GPU texture of a stand-in has fixed storage of its size: dispose frees it (looked up by the old source), and the
  // next draw makes a new one of the file's size
  texture.dispose(); texture.source = new Source(image); texture.needsUpdate = true;
  await pictures?.lend(new Map([[texture, { url, flip, rgba }]]));
  return texture;
}
