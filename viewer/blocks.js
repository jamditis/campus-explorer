// The ground paint of a phone as its graphics chip reads it: ETC2, half a byte a pixel, with all its smaller sizes made ahead (tools/web-export/paint_etc.mjs). There is nothing to decode
// but the gzip round it, which the browser does. A device that cannot read it, and a computer, which has the memory for every pixel, take the webp of the same sheet.
import { RGBAFormat, RGB_ETC2_Format } from 'three';
import { fetchBytes } from './fetching.js';

/** Whether this device takes sheets as blocks. `renderer`: of three.js. */
export const readsBlocks = renderer => renderer.extensions.has('WEBGL_compressed_texture_etc') && typeof DecompressionStream === 'function';

/** What stands in a texture in place of an ImageBitmap: `levels` as three.js wants them (mipmaps), `bytes` on the chip. */
export class Blocks {
  constructor(data) {
    [this.width, this.height] = new Uint32Array(data, 0, 2); this.levels = []; let at = 8;
    for (let w = this.width, h = this.height; ; w = Math.max(1, w >> 1), h = Math.max(1, h >> 1)) {
      const n = Math.ceil(w / 4) * Math.ceil(h / 4) * 8; this.levels.push({ data: new Uint8Array(data, at, n), width: w, height: h }); at += n; if (w === 1 && h === 1) break;
    }
    this.bytes = at - 8;
  }
  /** As an ImageBitmap: it is gone from the page, and has no size. */
  close() { this.width = this.height = 0; this.levels = []; }
}
export async function fetchBlocks(url) {
  const file = new Blob([await fetchBytes(url)]);
  return new Blocks(await new Response(file.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
/** Show `im` in the texture `t`, which three.js sends as blocks or as pixels from now on. */
export function wear(t, im) {
  if (im instanceof Blocks) Object.assign(t, { isCompressedTexture: true, format: RGB_ETC2_Format, mipmaps: im.levels, generateMipmaps: false });
  else if (t.isCompressedTexture) Object.assign(t, { isCompressedTexture: false, format: RGBAFormat, mipmaps: [], generateMipmaps: true });
  t.image = im;
}
