// Draw the round pictures of the menu's Walk as buttons (viewer/walker-*.webp) from the figures of models/walkers: one row for each of ROWS, all
// under the same lens and light (portraits.html). A new figure is one row here.
//   node tools/viewer-test/slot.mjs node tools/walker/portraits.mjs [OUTDIR] [--gpu]
// Needs sharp (npm ci --prefix tools/web-export) and an ordinary user (Chrome's sandbox).
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import { ROOT, serve, launch, still } from '../viewer-test/lib.mjs';

// back: the colour behind it; middle and tall: the part of its height that shows, in metres; turn: how far it looks past the camera, in radians (0.5)
const ROWS = [
  { id: 'hawk', back: '#bcd7ea', middle: 1.58, tall: 0.56 },
  { id: 'hawkette', back: '#e8dcc4', middle: 1.58, tall: 0.56 },
  { id: 'screech', back: '#c5ddc0', middle: 0.8, tall: 0.94, turn: 0.3 },
];
const PX = 176; // a side: twice what the largest button shows

const sharp = createRequire(join(ROOT, 'tools/web-export/x.js'))('sharp');
const args = process.argv.slice(2), out = args.find(a => !a.startsWith('--')) ?? join(ROOT, 'viewer');
const server = await serve(ROOT), browser = await launch(args.includes('--gpu') ? { angle: 'vulkan' } : undefined);
try {
  const page = await browser.newPage(); page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto(still(`${server.url}tools/walker/portraits.html`)); await page.waitForFunction(() => window.ready);
  for (const row of ROWS) {
    const png = Buffer.from((await page.evaluate(([r, px]) => window.portrait(r, px), [row, 4 * PX])).split(',')[1], 'base64');
    const webp = await sharp(png).resize(PX, PX).webp({ quality: 82, effort: 6 }).toBuffer(); // drawn four times as large: smooth edges on any machine
    writeFileSync(join(out, `walker-${row.id}.webp`), webp); console.log(`walker-${row.id}.webp`, webp.length);
  }
} finally { await browser.close(); server.close(); }
