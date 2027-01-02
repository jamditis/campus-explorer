// The opening poster: a still of the welcome's settled opening view (app.arrivalPose), rendered by the viewer from a
// built site, in two shapes, -wide.webp (1280 x 800) and -tall.webp (390 x 844 at 2x), and with the trees of three days:
// poster-summer, poster-autumn and poster-winter (index.html picks one by the date). A first visit
// shows it from the first paint behind the welcome card (index.html, style.css html.poster) and cross-fades into the
// live view once that view is in. The six files are
// in viewer/, the only renders in git (AGENTS.md rule 9).
// Render them anew when the opening view looks different, not with every change: each set stays in the history.
//   node tools/viewer-test/poster.mjs --out viewer [--url URL] [--kb 90] [--only winter,tall]
// Without --url it serves the built site (tools/web-export/site.sh) as the other checks do. Each file is webp at the
// highest quality that keeps it under --kb.
import { createHash } from 'node:crypto';
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { launch, serve, still } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const out = arg('--out', 'viewer'), KB = +arg('--kb', 90);
const site = arg('--url') ? null : await serve();
const url = arg('--url') ?? site.url;
// the site must be built from this tree's tiles: models/main/sources.json (site.sh) against models/main/*.glb here
const tiles = join(dirname(fileURLToPath(import.meta.url)), '../../models/main');
const here = Object.fromEntries(readdirSync(tiles).filter(f => f.endsWith('.glb'))
  .map(f => [f, createHash('sha256').update(readFileSync(join(tiles, f))).digest('hex')]));
const res = await fetch(new URL('models/main/sources.json', url));
const served = res.ok ? await res.json() : {};
const off = [...new Set([...Object.keys(here), ...Object.keys(served)])].filter(f => here[f] !== served[f]).sort();
console.log(`tiles: ${Object.keys(here).length} here, ${Object.keys(served).length} served, ${off.length} differ`);
if (!res.ok || off.length) {
  console.error(res.ok ? `the site is not built from these tiles: ${off.join(', ')}` : 'the site has no models/main/sources.json');
  site?.close(); process.exit(1);
}
const browser = await launch({ angle: process.env.CAMPUS_GPU || 'vulkan' });
mkdirSync(out, { recursive: true });
const only = arg('--only')?.split(',') ?? [];
const TREES = { summer: null, autumn: [9, 24], winter: [11, 22] }; // the month from 0 and the day; summer: the day that the checks open on
const shapes = [
  { shape: 'wide', viewport: { width: 1280, height: 800 }, scale: 1 },
  { shape: 'tall', viewport: { width: 390, height: 844 }, scale: 2, mobile: true },
];
try {
  for (const s of shapes) for (const [trees, day] of Object.entries(TREES)) {
    const name = `poster-${trees}-${s.shape}.webp`; if (only.some(k => !name.includes(k))) continue;
    const ctx = await browser.newContext({ viewport: s.viewport, deviceScaleFactor: s.scale, isMobile: !!s.mobile, hasTouch: !!s.mobile });
    const page = await ctx.newPage();
    page.setDefaultTimeout(10 * 60 * 1000);
    // full quality (the desktop profile on both), so the still shows the finished campus; every tile first (`all`): in software this view waits more than ten minutes for its own
    await page.goto(still(url + '?lite=0&all'));
    await page.waitForFunction(() => window.__campus?.loaded, null, { polling: 500 });
    // the settled view: every square in view in, in full or in a level, the levels of the rest landed, the town with
    // its trees, and the opening overlay lifted
    await page.waitForFunction(() => { const { app } = window.__campus, w = app.world; return !app.covered && app.townIn() && w.viewState().ready && !w.levels.waiting.length; }, null, { polling: 500 });
    await page.evaluate(day => {
      const { app } = window.__campus;
      app.flyTo(app.arrivalPose(), { duration: 0 });
      if (day) { if (!app.season) throw new Error('the trees do not follow the date'); const d = new Date(app.time.date); d.setMonth(...day); app.setTime(d); }
      // the card stays in the page (it hides the chrome round the view) but not in the picture
      const st = document.createElement('style'); st.textContent = '#welcome,#load,#toast,#menu-call,#credit{visibility:hidden!important}'; document.head.append(st);
      app.invalidate(true);
    }, day);
    // the near trees grow for the day, and come in over some frames
    await page.waitForFunction(() => { const { app, trees } = window.__campus, w = app.world; app.invalidate(); return app.treesIn() && trees.stats.grown.waiting === 0 && !w.levels.waiting.length; }, null, { polling: 1000 });
    await page.waitForTimeout(4000); // shadows, the last textures and labels settle
    const png = await page.screenshot({ type: 'png' });
    // webp in the page, at the highest quality under the size
    const webp = await page.evaluate(async ({ b64, kb }) => {
      const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; c.getContext('2d').drawImage(img, 0, 0);
      for (let q = 0.9; q >= 0.2; q -= 0.05) {
        const d = c.toDataURL('image/webp', q), bytes = Math.round((d.length - 'data:image/webp;base64,'.length) * 3 / 4);
        if (bytes <= kb * 1024) return { d, q, bytes };
      }
      const d = c.toDataURL('image/webp', 0.2); return { d, q: 0.2, bytes: Math.round(d.length * 3 / 4) };
    }, { b64: png.toString('base64'), kb: KB });
    writeFileSync(join(out, name), Buffer.from(webp.d.split(',')[1], 'base64'));
    console.log(`${name}: ${s.viewport.width * s.scale} x ${s.viewport.height * s.scale}, quality ${webp.q.toFixed(2)}, ${Math.round(webp.bytes / 1024)} KB`);
    await ctx.close();
  }
} finally {
  await browser.close();
  site?.close();
}
