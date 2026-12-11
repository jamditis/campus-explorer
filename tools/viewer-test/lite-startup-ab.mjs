import {readFile} from 'node:fs/promises';
import {launch, serve} from './lib.mjs';
import {resolve} from 'node:path';
const [root, baseline, candidate] = process.argv.slice(2);
if (!root || !baseline || !candidate) throw Error('Usage: startup-ab.mjs SITE BASELINE_WORLD_JS CANDIDATE_WORLD_JS');
const source = { baseline: await readFile(baseline), candidate: await readFile(candidate) };
if (source.baseline.equals(source.candidate)) throw Error('Variants are identical');
const focus = '#v=1&m=orbit&c=38.3,147.5,-192.0&t=26.8,151.3,-198.1&d=2026-09-22T10:20';
const site = await serve(resolve(root));
async function run(variant, suffix, trial) {
  const started = Date.now();
  const bucket = { variant, suffix, trial, phase: 'navigation', assets: [], errors: [], routeHits: 0 };
  let browser;
  try {
    browser = await launch();
    const context = await browser.newContext({ viewport: { width: 800, height: 500 } });
    const page = await context.newPage();
    page.setDefaultTimeout(150000);
    await page.addInitScript(() => {
      window.__ceAB = { lost: [], restored: [] };
      document.addEventListener('webglcontextlost', () => window.__ceAB.lost.push(performance.now()), true);
      document.addEventListener('webglcontextrestored', () => window.__ceAB.restored.push(performance.now()), true);
    });
    await page.route('**/viewer/world.js*', async route => {
      bucket.routeHits++;
      await route.fulfill({status: 200, contentType: 'application/javascript', body: source[variant]});
    });
    page.on('pageerror', e => bucket.errors.push(e.message));
    page.on('crash', () => bucket.errors.push('renderer process crashed'));
    page.on('response', r => { if (r.status() >= 400) bucket.assets.push([r.status(),r.url()]); });
    page.on('requestfailed', r => { const e=r.failure()?.errorText; if(e!=='net::ERR_ABORTED') bucket.assets.push([e,r.url()]); });
    await page.goto(site.url+suffix, {waitUntil: 'domcontentloaded'});
    bucket.phase = 'first view';
    await page.waitForFunction(() => {
      const a=window.__campus?.app;
      return a?.world.viewState().ready || Boolean(window.__ceAB.lost.length);
    }, null, { timeout: 150000, polling: 200 });
    if (await page.evaluate(() => window.__ceAB.lost.length)) throw Error('WebGL context lost before the first view');
    await page.waitForSelector('#load', { state: 'hidden', timeout: 150000 });
    const first = await page.evaluate(() => {
      const { app: a, camera }=window.__campus;
      const r=a.renderer, g=r.getContext(), p=new Uint8Array(4);
      g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,p);
      return {ms: Math.round(performance.now()), profile: a.world.profile, triangles:r.info.render.triangles, lost:g.isContextLost(), pos: camera.position.toArray()};
    });
    bucket.first = first;
    if(first.profile!=='lite'||first.lost||!first.triangles||bucket.routeHits!==1) throw Error('Expected the selected Lite variant to draw geometry');
    bucket.phase = 'orbit';
    const box=await page.locator('#canvas').boundingBox();
    if(!box) throw Error('Canvas not visible');
    const x=box.x+box.width/2, y=box.y+box.height/2;
    await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+72,y+18,{steps:3});await page.mouse.up();
    await page.waitForFunction(pos=>{
      const {app:a,camera}=window.__campus;
      return !a.renderer.getContext().isContextLost()&&camera.position.toArray().some((q,i)=>Math.abs(q-pos[i])>.05);
    }, first.pos, {timeout:30000});
    bucket.events=await page.evaluate(()=>window.__ceAB);
    bucket.phase = 'complete';
  } catch(e) { bucket.failure = String(e); }
  finally {
    await browser?.close();
    bucket.elapsedMs=Date.now()-started;
    console.log(JSON.stringify(bucket));
  }
}
try {
  for (const suffix of (process.env.CAMPUS_AB_ROUTE === 'focus' ? [focus] : process.env.CAMPUS_AB_ROUTE === 'plain' ? [''] : ['',focus])) {
    await run('baseline',suffix,1); await run('candidate',suffix,1);
    await run('candidate',suffix,2); await run('baseline',suffix,2);
  }
} finally { site.close(); }

