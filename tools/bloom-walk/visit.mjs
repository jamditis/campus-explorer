// A visitor's page (no ?capture): start on the campus, walk, take the trip to Bloomfield, turn to night from the menu,
// then stand at each pose on foot in third person. node visit.mjs POSES.json OUTDIR [--high]
import { readFileSync, mkdirSync, appendFileSync, existsSync } from 'node:fs';
import { launch, serve } from '../viewer-test/lib.mjs';
const [posesFile, out, flag] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const poses = JSON.parse(readFileSync(posesFile, 'utf8')).filter(p => !existsSync(`${out}/${p.name}.png`));
const log = s => { console.log(s); appendFileSync(`${out}/visit.log`, s + '\n'); };
const site = process.env.SITE ? await serve(process.env.SITE) : null, base = site?.url ?? 'https://redhawk.world/';
const browser = await launch();
try {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 800 } })).newPage();
  page.on('pageerror', e => log(`page error: ${e.message}`));
  await page.goto(base); log(`site ${process.env.SITE ?? base}`);
  const until = (fn, arg, s = 180) => page.waitForFunction(fn, arg, { timeout: s * 1000, polling: 250 });
  await until(() => window.__campus); await page.waitForSelector('#welcome-walk', { state: 'visible' }); await page.waitForTimeout(5000);
  await page.click('#welcome-walk'); await until(() => window.__campus.loaded && window.__campus.app.state.mode === 'walk');
  await page.screenshot({ path: `${out}/0-campus.png` });
  await page.keyboard.down('KeyW'); await page.waitForTimeout(4000); await page.keyboard.up('KeyW');
  await page.evaluate(() => (document.getElementById('do-bloomfield') ?? document.getElementById('campus-bloomfield')).click());
  await page.waitForTimeout(3000); await page.screenshot({ path: `${out}/1-trip.png` });
  await until(() => window.__campus.app.away === 'bloomfield' && !window.__campus.app.travelling, null, 300);
  await page.screenshot({ path: `${out}/2-arrival.png` });
  if (flag === '--high') await page.evaluate(() => { const q = document.getElementById('quality'); q.value = 'high'; q.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.evaluate(() => { const t = document.getElementById('sun-time'); t.value = '1320'; t.dispatchEvent(new Event('input', { bubbles: true })); t.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForTimeout(3000); await page.screenshot({ path: `${out}/3-night.png` });
  // settled: nothing new asked for in 1 s
  const settle = () => page.evaluate(() => new Promise(done => { let n = -1, same = 0, i = 0; const t = setInterval(() => { const m = performance.getEntriesByType('resource').length; same = m === n ? same + 1 : 0; n = m; if (same >= 4 || ++i > 40) { clearInterval(t); requestAnimationFrame(() => requestAnimationFrame(done)); } }, 250); }));
  await page.evaluate(() => performance.setResourceTimingBufferSize(100000));
  for (const p of poses) {
    const at = await page.evaluate(async p => {
      const c = window.__campus, app = c.app;
      c.camera.position.set(...p.camera); c.controls.target.set(...p.target); c.camera.lookAt(...p.target);
      await app.setMode('walk', { at: { x: p.camera[0], y: p.camera[1] - 1.65, z: p.camera[2] } });
      app.setView('third'); await app.wear(p.walk.as); app.invalidate();
      const P = app.player.position, t = app.time.date;
      return { pos: [P.x, P.y, P.z].map(v => +v.toFixed(1)), quality: document.getElementById('quality').value, hour: t.getHours?.(), dpr: app.renderer.getPixelRatio() };
    }, p);
    await settle();
    await page.screenshot({ path: `${out}/${p.name}.png` });
    log(`${p.name} ${JSON.stringify(at)}`);
  }
} finally { await browser.close(); site?.close(); }
