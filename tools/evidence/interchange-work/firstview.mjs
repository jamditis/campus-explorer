// first-view download of the phone profile: bytes of every response until the first view is ready
import { pathToFileURL } from 'node:url';
const { chromium } = await import(pathToFileURL(process.env.HOME + '/hlo-workers/ce/node-tools/node_modules/playwright-core/index.mjs'));
const b = await chromium.launch({ executablePath: '/opt/google/chrome/chrome', args: ['--use-gl=angle', '--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist'] });
const c = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, serviceWorkers: 'block' });
const p = await c.newPage(); let bytes = 0, n = 0; const big = {};
p.on('response', async r => { const l = +(r.headers()['content-length'] ?? 0); bytes += l; n++; big[new URL(r.url()).pathname] = l; });
await p.goto(process.argv[2] + '?lite=1'); 
await p.waitForFunction(() => window.__campus?.ready, null, { polling: 50, timeout: 60000 }); const atReady = new Set(Object.keys(big));
await p.waitForFunction(() => window.__campus?.ready && window.__campus.app.world.viewState().ready, null, { polling: 100, timeout: 60000 });
const info = await p.evaluate(() => { const { renderer: r, look } = window.__campus.app; r.info.autoReset = false; r.info.reset(); look.render(false); return { tris: r.info.render.triangles, calls: r.info.render.calls, v: window.__campus.app.world.viewState() }; });
const { statSync } = await import('node:fs'); const sz = k => { try { return statSync(process.argv[3] + (k === '/' ? '/index.html' : k)).size; } catch { return 0; } }; const sum = l => [...l].reduce((a, k) => a + sz(k), 0);
console.log(JSON.stringify({ ready: [atReady.size, sum(atReady)], view: [Object.keys(big).length, sum(Object.keys(big))], ...info, inter: Object.keys(big).filter(k => k.includes('interchange')) })); await b.close();
