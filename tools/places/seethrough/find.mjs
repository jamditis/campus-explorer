// node find.mjs <place> <from> <count>: looks from the spots [from, from + count) and writes found/<place>-<from>.json. A piece that has its file is not run again.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { openPlace, picture } from './page.mjs';
const [place, from, count] = [process.argv[2], +process.argv[3], +process.argv[4]];
const spots = JSON.parse(readFileSync(`points-${place}.json`)).slice(from, from + count), file = `found/${place}-${String(from).padStart(5, '0')}.json`;
mkdirSync('found', { recursive: true });
if (!spots.length || existsSync(file)) process.exit(0);
const t0 = Date.now(), { browser, page, problems } = await openPlace(place);
await page.addScriptTag({ path: 'detect.js' }).catch(async () => page.evaluate(readFileSync('detect.js', 'utf8'))); // the page's policy may refuse a script tag
await page.evaluate(() => { window.installDetector(); return window.prepare(); });
const t1 = Date.now(), total = { looked: 0, inside: 0, nowhere: 0 };
for (let i = 0; i < spots.length; i += 25) {
  const r = await page.evaluate(s => window.walk(s), spots.slice(i, i + 25)).catch(e => { console.log('Error at spot', from + i, e.stack.split('\n').slice(0, 6).join(' / ')); process.exit(1); });
  for (const k in total) total[k] += r[k];
}
const found = await page.evaluate(() => window.findings()), secs = { load: (t1 - t0) / 1000, walk: (Date.now() - t1) / 1000 };
if (problems.some(p => /Context Lost/.test(p))) { console.error('context lost: piece not written'); process.exit(1); }
writeFileSync(file, JSON.stringify({ place, from, spots: spots.length, ...total, secs, problems, found }));
console.log(file, JSON.stringify(total), `load ${secs.load.toFixed(0)} s, walk ${secs.walk.toFixed(0)} s, found ${found.length}`);
// SHOTS=n: pictures of the piece's n biggest sights, to check by eye what the numbers say
for (const [i, s] of [...found].sort((a, b) => b.size - a.size).slice(0, +process.env.SHOTS || 0).entries()) { mkdirSync('check', { recursive: true }); await picture(page, s, `check/${place}-${from}-${i}.png`); }
await browser.close();
