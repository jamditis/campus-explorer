// Open the viewer on the live site (or a served build) with every tile of one place in the scene. Read-only.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

export const BASE = process.env.SITE || 'https://redhawk.world/';
export async function openPlace(place, { width = 390, height = 844, scale = 1, touch = false } = {}) {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/opt/google/chrome/chrome', chromiumSandbox: true, args: ['--use-angle=vulkan', '--ignore-gpu-blocklist'] });
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale, hasTouch: touch, isMobile: touch, serviceWorkers: 'block' });
  // The viewer merges plain parts into pages and drops their own copies (viewer/parts.js). The check draws each mesh by itself, so here no mesh is a part.
  await context.route('**/viewer/parts.js*', async route => {
    const res = await route.fetch(), from = 'return !!o.isMesh && !o.isInstancedMesh', js = await res.text();
    if (!js.includes(from)) throw new Error('viewer/parts.js changed: the check cannot keep its meshes whole');
    await route.fulfill({ response: res, body: js.replace(from, 'return false && !o.isInstancedMesh') });
  });
  // OVERRIDE=<checkout>: the site's models with this checkout's own version of the viewer files it changed (OVERRIDE_FILES, comma separated)
  const used = new Set();
  for (const f of (process.env.OVERRIDE_FILES || '').split(',').filter(Boolean)) await context.route(url => url.pathname === `/${f}`, route => { used.add(f); route.fulfill({ body: readFileSync(`${process.env.OVERRIDE}/${f}`), contentType: { json: 'application/json', css: 'text/css', html: 'text/html', webp: 'image/webp', glb: 'model/gltf-binary', bin: 'application/octet-stream' }[f.split('.').pop()] ?? 'text/javascript' }); });
  const page = await context.newPage();
  page.setDefaultTimeout(0); // the caller's run owns the limit
  const problems = [];
  page.on('console', m => { if (/Context Lost/.test(m.text())) problems.push(m.text()); });
  page.on('pageerror', e => problems.push(e.message));
  if (process.env.LOG) { page.on('pageerror', e => console.log('pageerror', e.message)); page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log(m.type(), m.text().slice(0, 200)); }); page.on('response', r => { if (r.status() >= 400) console.log(r.status(), r.url()); }); page.on('requestfailed', r => console.log('failed', r.url())); setTimeout(async () => console.log('state at 120 s', await page.evaluate(() => JSON.stringify(window.__campus ? window.__campus.app.state : 'no campus')).catch(e => e.message)), 120000).unref(); }
  const url = new URL(BASE); url.search = process.env.QUERY || '?live=0&capture&quality=medium&all=1';
  await page.goto(url.href);
  await page.waitForFunction(() => window.__campus?.loaded);
  await page.evaluate(async place => {
    const { app } = window.__campus;
    if (place !== 'bloomfield') return;
    await app.toBloomfield();
    const { squares } = await (await fetch('./viewer/bloomfield.json')).json(), names = new Set(squares.map(s => s.file.replace('.glb', '')));
    await new Promise(done => { const tick = () => ([...app.scene.children, ...app.scene.getObjectByName('away')?.children ?? []].filter(o => names.has(o.name)).length === names.size ? done() : setTimeout(tick, 250)); tick(); });
  }, place);
  // no tile still on its way
  await page.waitForFunction(() => { const w = window.__campus.app.world, busy = w.tiles.some(t => t.state === 'loading') || w.levels?.loading; window.__quiet = busy ? performance.now() : window.__quiet ?? performance.now(); return performance.now() - window.__quiet > 2000; }, null, { polling: 250 });
  return { browser, page, problems, used };
}

// A picture of one finding from the spot that saw it best, as a visitor sees it, with a ring round the place.
export async function picture(page, f, path) {
  await page.evaluate(async () => { const { app } = window.__campus; if (app.state.mode !== 'orbit') await app.setMode('orbit'); app.view.take('film'); });
  await page.evaluate(async f => {
    const { app, THREE, camera, controls } = window.__campus, eye = new THREE.Vector3(f.eye[0], f.eye[1] + 1.65, f.eye[2]), at = new THREE.Vector3(...f.at);
    controls.maxPolarAngle = Math.PI - 0.01; app.setLens(70, { near: 0.2 });
    camera.position.copy(eye); controls.target.copy(at); camera.lookAt(at); app.refreshView();
    const w = app.world, drawn = () => new Promise(done => { const off = app.on('drawn', () => { off(); done(); }); app.invalidate(); });
    for (let i = 0; i < 3; i++) { await drawn(); await new Promise(r => setTimeout(r, 250)); }
    await new Promise(done => { const tick = () => (w.tiles.some(t => t.state === 'loading') || w.levels?.loading ? setTimeout(tick, 250) : done()); tick(); });
    camera.position.copy(eye); camera.lookAt(at); app.refreshView(); await drawn(); await drawn();
    document.getElementById('ring')?.remove();
    const p = at.clone().project(camera), ring = document.createElement('div'); ring.id = 'ring';
    ring.style.cssText = `position:fixed;z-index:99999;width:76px;height:76px;border:3px solid #ff00c8;border-radius:50%;left:${(p.x + 1) / 2 * innerWidth - 41}px;top:${(1 - p.y) / 2 * innerHeight - 41}px;pointer-events:none`;
    document.body.append(ring);
  }, f);
  await page.screenshot({ path: path });
}
