// The stills of the loading screen for the first paint. A still (viewer/poster-*.webp, about 90 KB) comes after the page's
// first paint, which then showed the red gradient. So the served style.css gets each of them a second time, small, blurred
// and as a data URI, under the real one (`--tiny` in style.css). site.sh runs it before the offline shell is hashed.
//   node tools/web-export/tiny_stills.mjs SITE      (SITE: a folder with style.css and viewer/)
import { readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const STILL = /--still:url\((viewer\/poster-[a-z-]+\.webp)\)/g, SIDE = 160, BLUR = 4, QUALITY = 70, MOST = 2048;

/** `css` with `--tiny` behind each `--still`. `tiny(file)` gives the small WebP as a Buffer. */
export async function withTiny(css, tiny) {
  const files = [...new Set([...css.matchAll(STILL)].map(m => m[1]))], uris = new Map();
  if (!files.length) throw new Error('style.css names no still');
  for (const f of files) {
    const b = await tiny(f); if (b.length > MOST) throw new Error(`${f}: ${b.length} bytes at ${SIDE} pixels, more than ${MOST}`);
    uris.set(f, `data:image/webp;base64,${b.toString('base64')}`);
  }
  return css.replace(STILL, (still, f) => `${still};--tiny:url(${uris.get(f)})`);
}

// blurred in the file, so the page needs no filter; at 48 pixels the blocks of the WebP showed on a wide screen
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { default: sharp } = await import('sharp');
  const site = resolve(process.argv[2]), file = join(site, 'style.css'), before = readFileSync(file, 'utf8');
  const after = await withTiny(before, f => sharp(join(site, f)).resize({ width: SIDE, height: SIDE, fit: 'inside' }).blur(BLUR).webp({ quality: QUALITY, effort: 6, smartSubsample: true }).toBuffer());
  writeFileSync(file, after); console.log(`tiny stills: ${after.length - before.length} bytes more in style.css`);
}
