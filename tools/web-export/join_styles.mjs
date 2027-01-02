// style.css names one file per area of the page (styles/*.css), in the order in which one overrules another. In the site build they all go into
// style.css itself, so a visitor loads one file; a checkout works as it is.
//   node tools/web-export/join_styles.mjs SITE      (SITE: a folder with style.css and styles/, which goes)
import { readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

/** The whole style sheet of the page in folder `dir`, with its addresses as seen from there. */
export const joinedStyles = dir => readFileSync(join(dir, 'style.css'), 'utf8').replace(/^@import url\("\.\/(styles\/[a-z-]+\.css)"\);$/gm, (_, f) => readFileSync(join(dir, f), 'utf8').trimEnd().replaceAll('url(../', 'url('));

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const site = resolve(process.argv[2]), css = joinedStyles(site); if (/^@import/m.test(css)) throw new Error('style.css: an area was left out');
  writeFileSync(join(site, 'style.css'), css); rmSync(join(site, 'styles'), { recursive: true }); console.log(`styles: ${css.length} bytes in style.css`);
}
