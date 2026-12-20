// Images for textures, decoded before their first draw. A texture made from an <img> is decoded on the main thread when
// it is first drawn; the campus's first frame drew two dozen of them at once, which held a phone for over a second. An
// ImageBitmap is decoded on another thread while it loads.
import { Source } from 'three';

/**
 * Load the image at `url` into `texture` and mark it for upload; resolves to the texture. The texture's own `flipY`
 * says which way up the image goes. An ImageBitmap has to be flipped as it is decoded, so `flipY` is false after that.
 * A browser that cannot do it gets an <img>.
 */
export async function loadInto(texture, url) {
  // 'low': what the browser gives an <img>, so the tiles keep the connection first
  const res = await fetch(url, { priority: 'low' });
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const blob = await res.blob();
  let image = null;
  try {
    image = await createImageBitmap(blob, { imageOrientation: texture.flipY ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    texture.flipY = false;
  } catch {
    const src = URL.createObjectURL(blob); image = new Image(); image.src = src;
    try { await image.decode(); } finally { URL.revokeObjectURL(src); }
  }
  // the GPU texture of a stand-in has fixed storage of its size: dispose frees it (looked up by the old source), and the
  // next draw makes a new one of the file's size
  texture.dispose(); texture.source = new Source(image); texture.needsUpdate = true;
  return texture;
}
