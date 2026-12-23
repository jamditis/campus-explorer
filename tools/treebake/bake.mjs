// Bake the pictures of the trees' cards (viewer/treecards*.webp, viewer/treecards.json): one row for each of ROWS, a grown tree
// (viewer/tree-grow-math.js) from the views of viewer/treecards-math.js. cards.html draws them in a browser with the viewer's own materials and says
// what each texel is; this packs the numbers. viewer/treecards.js loadCards says which picture holds what.
//
//   PLAYWRIGHT_PATH=... node tools/treebake/bake.mjs [--gpu] [--out DIR]
//
// Needs sharp (npm ci --prefix tools/web-export) and an ordinary user (Chrome's sandbox). Run it again when the trees grow another way, when their
// materials change (viewer/leaves.js, viewer/growntrees.js, the light of a card) or their greens; commit what it writes.
import { writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { ROOT, serve, launch, still } from '../viewer-test/lib.mjs';
import { TREE_AZ, TREE_EL, TREE_FRAME, viewsOf } from '../../viewer/treecards-math.js';

/** The pictures' trees. A tree of another age shows its kind's grown one; the three below them look too unlike it (UNVERIFIED, by eye). */
export const ROWS = [...['AmericanBeech', 'HoneyLocust', 'LondonPlane', 'NorwaySpruce', 'PinOak', 'RedMaple', 'SugarMaple', 'Sweetgum', 'TulipPoplar', 'WhitePine', 'OldCedar'].map(n => [n, 'grown']),
  ['PinOak', 'old'], ['TulipPoplar', 'old'], ['WhitePine', 'young']];
const TONE = 2.5; // viewer/treecards.js

/** The files of `list`, what cards.js bakeCards gives for each row, as Float32Arrays: { name: bytes }. */
export async function pack(list) {
  const sharp = createRequire(join(ROOT, 'tools/web-export/x.js'))('sharp');
  const F = TREE_FRAME, cols = viewsOf().length, rows = list.length, W = cols * F, H = rows * F, byte = v => Math.round(Math.min(1, Math.max(0, v)) * 255);
  const cover = Buffer.alloc(W * H), tone = Buffer.alloc(W * H), w = W / 2, h = F / 2, open = Buffer.alloc(w * H * 3); // `open`: two halves, each w x H / 2
  for (const [r, t] of list.entries()) {
    for (let y = 0; y < F; y++) for (let x = 0; x < W; x++) { const i = y * W + x, o = (r * F + F - 1 - y) * W + x; cover[o] = Math.round(Math.min(1, t.cover[i]) * 3) * 85; tone[o] = byte(Math.sqrt(t.tone[i] / TONE)); }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 5, o = ((r * h + h - 1 - y) * w + x) * 3, below = o + w * (H / 2) * 3;
      for (let k = 0; k < 3; k++) open[o + k] = byte(t.open[i + k] / 2 + 0.5);
      open[below] = open[below + 2] = byte(t.open[i + 3]); open[below + 1] = byte(t.open[i + 4]);
    }
  }
  const grey = data => sharp(data, { raw: { width: W, height: H, channels: 1 } });
  return {
    'treecards.webp': await grey(cover).webp({ lossless: true, effort: 6 }).toBuffer(), // four steps, kept as they are: smaller than a lossy picture, and sharp
    'treecards-tone.webp': await grey(tone).webp({ quality: 50, effort: 6 }).toBuffer(),
    'treecards-n.webp': await sharp(open, { raw: { width: w, height: H, channels: 3 } }).webp({ quality: 70, effort: 6 }).toBuffer(),
    'treecards.json': Buffer.from(JSON.stringify({ az: TREE_AZ, el: TREE_EL, frame: F, grid: [cols, rows], rows: list.map(t => t.row) }, null, 1).replace(/\[\s+([-\d.,\s]+?)\s+\]/g, (_, l) => `[${l.replace(/\s+/g, ' ')}]`) + '\n'),
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), out = args.includes('--out') ? resolve(args[args.indexOf('--out') + 1]) : join(ROOT, 'viewer');
  const server = await serve(ROOT), browser = await launch(args.includes('--gpu') ? { angle: 'vulkan' } : null);
  try {
    const page = await (await browser.newContext({ viewport: { width: 400, height: 300 } })).newPage(); page.setDefaultTimeout(20 * 60 * 1000);
    page.on('pageerror', e => console.error('page error:', e.message)); page.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) console.error('page:', m.text()); });
    await page.goto(still(`${server.url}tools/treebake/cards.html`)); await page.waitForFunction(() => window.ready, null, { polling: 200 });
    const list = [];
    for (const row of ROWS) {
      const [t] = await page.evaluate(r => window.bakeCards([r]), row), floats = s => { const b = Buffer.from(s, 'base64'); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
      const bias = t.bias.flat(); console.log(row.join(' '), 'card against mesh', Math.min(...bias), 'to', Math.max(...bias));
      list.push({ row: t.row, cover: floats(t.cover), tone: floats(t.tone), open: floats(t.open) });
    }
    for (const [f, b] of Object.entries(await pack(list))) { writeFileSync(join(out, f), b); console.log(f, b.length); }
  } finally { await browser.close(); server.close(); }
}
