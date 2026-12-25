// The university's crest (viewer/crest.svg) as a picture, for the end cards: node crest.mjs OUT.png [SIZE]
// It is only drawn larger, never altered; machine.py asks for it once, under the films' lock. The browser is the one
// of the viewer's checks (tools/viewer-test/lib.mjs): its sandbox is on, and it does not start as root.
import { readFileSync, renameSync, writeFileSync } from 'node:fs';
import { launch } from '../viewer-test/lib.mjs';

const [out, size = 1040] = process.argv.slice(2);
const svg = readFileSync(new URL('../../viewer/crest.svg', import.meta.url), 'utf8').replace('width="260" height="260"', `width="${size}" height="${size}"`);
const browser = await launch();
try {
  const page = await browser.newPage({ viewport: { width: +size, height: +size } });
  await page.setContent(`<body style="margin:0">${svg}`);
  writeFileSync(`${out}.part`, await page.screenshot());
  renameSync(`${out}.part`, out);
} finally { await browser.close(); }
