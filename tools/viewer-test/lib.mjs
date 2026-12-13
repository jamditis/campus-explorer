// Shared helpers for the headless viewer checks: a static file server for the checkout and a
// Chromium launch that renders WebGL in software, so the checks run on a machine with no GPU.
import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createRequire } from 'node:module';
import { extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(fileURLToPath(new URL('../..', import.meta.url)));
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp',
  '.png': 'image/png', '.svg': 'image/svg+xml',
};

/** Serve `root` on a free local port. Resolves { url, close }. */
// the built site (tools/web-export/site.sh) when there is one: far versions, shared files and the manifest are not in git
const SITE = join(ROOT, '_site');
export const SITE_ROOT = existsSync(join(SITE, 'models/main/manifest.json')) ? SITE : ROOT;
export function serve(root = SITE_ROOT, { observe = null, liveCache = false } = {}) {
  const server = createServer((req, res) => {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
    let file = join(root, path);
    let representedBytes=0, began=performance.now();
    const tagged=req.headers['x-campus-probe-source'] ?? null;
    const requestCache=req.headers['cache-control'] ?? null;
    const requestTag=req.headers['if-none-match'] ?? null;
    if (observe) res.once('finish', () => observe({ path, tagged, requestCache, requestTag, elapsed: Math.round(performance.now()-began), status: res.statusCode,
      bytes: res.statusCode===200 && req.method==='GET' ? representedBytes : 0 }));
    try {
      if (statSync(file).isDirectory()) file = join(file, 'index.html');
      const { size, mtimeMs } = statSync(file);
      const model=path.startsWith('/models/');
      const tag='"'+size.toString(16)+'-'+Math.floor(mtimeMs).toString(16)+'"';
      const cache=liveCache && model ? 'max-age=600' : 'no-store';
      if(liveCache && model && requestTag===tag) {
        res.writeHead(304, { etag:tag, 'cache-control':cache });
        res.end(); return;
      }
      representedBytes=size;
      res.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'content-length': size, 'cache-control': cache, ...(liveCache && model ? { etag:tag } : {}) });
      createReadStream(file).pipe(res);
    } catch { res.writeHead(404).end('not found'); }
  });
  return new Promise(done => server.listen(0, '127.0.0.1', () => done({ url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() })));
}

/** Playwright from this project's environment: a normal install, or the folder named by PLAYWRIGHT_PATH (or `path`). */
export async function playwright(path = null) {
  if (!path) for (const name of ['playwright', 'playwright-core']) { try { return await import(name); } catch { /* not installed next to the repo */ } }
  const require = createRequire(join(path ?? process.env.PLAYWRIGHT_PATH ?? '/opt/node-tools/node_modules', 'x.js'));
  try { return require('playwright'); } catch { return require('playwright-core'); }
}

// Older Chromium builds carry known security holes; the fleet keeps nothing older than this one.
const MIN_CHROME = [156, 0, 8078, 73];
const SYSTEM_CHROME = '/opt/google/chrome/chrome';
const older = (v, min) => { for (let i = 0; i < min.length; i++) if ((v[i] ?? 0) !== min[i]) return (v[i] ?? 0) < min[i]; return false; };

/**
 * Start headless Chrome with the sandbox on, rendering WebGL in software so it runs on a machine with no GPU.
 * Uses CHROME_PATH, else the system Chrome, else Playwright's own browser. Refuses a build older than MIN_CHROME,
 * and refuses to start as root, where Chrome only runs without its sandbox.
 * `gpu` ({ browser, playwright }: Windows paths, from shots.mjs --gpu): that Chrome or Edge on the machine's GPU
 * through Direct3D 11 instead.
 */
export async function launch(gpu = null) {
  const { chromium } = await playwright(gpu?.playwright);
  const browser = await chromium.launch(gpu ? gpuOptions(gpu) : chromeOptions());
  try { checkChrome(browser.version()); } catch (e) { await browser.close(); throw e; }
  return browser;
}
/** Playwright launch options for that Chrome (also for a persistent profile: `chromium.launchPersistentContext`). */
export function chromeOptions() {
  if (process.getuid?.() === 0) throw new Error('Chrome needs its sandbox, which does not run as root: run as an ordinary user (tools/viewer-test/shots.mjs does this with --user)');
  const executablePath = process.env.CHROME_PATH || (existsSync(SYSTEM_CHROME) ? SYSTEM_CHROME : undefined);
  return { executablePath, chromiumSandbox: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] };
}
/** Launch options for a Windows Chrome or Edge on the GPU (Direct3D 11 through ANGLE), sandbox on. */
export function gpuOptions({ browser }) {
  return { executablePath: browser, chromiumSandbox: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] };
}
/** Throws for a Chrome build older than MIN_CHROME. */
export function checkChrome(version) {
  if (older(version.split('.').map(Number), MIN_CHROME)) throw new Error(`Chrome ${version} is older than ${MIN_CHROME.join('.')}: install a current Chrome and set CHROME_PATH`);
}

/** Open the viewer in headless Chromium. Collects console errors, page errors and failed requests in `problems`. */
export async function open(url, { width = 1280, height = 800, touch = false, init = null, minutes = 30 } = {}) {
  const browser = await launch();
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: touch });
  const page = await context.newPage(); page.setDefaultTimeout(minutes * 60 * 1000); // software WebGL is slow
  const problems = [];
  page.on('console', m => { if (m.type() === 'error') problems.push(`console: ${m.text()}`); });
  page.on('pageerror', e => problems.push(`page error: ${e.message}`));
  page.on('requestfailed', r => { if (r.failure()?.errorText !== 'net::ERR_ABORTED') problems.push(`request failed: ${r.url()}`); });
  page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
  if (init) await page.addInitScript(init);
  await page.goto(url);
  return { browser, page, problems };
}

/** Wait until the first tiles are in (`ready`) or every tile is in (`loaded`). */
export const waitFor = (page, flag) => page.waitForFunction(f => window.__campus?.[f], flag, { polling: 500 });

/**
 * In the page, once the viewer has started (`page.evaluate(viewTools)`): installs `window.__view`, the one wait every
 * check uses before it shoots or measures.
 * - `groundAt(x, z)`: the ground height there once its tile is in. The lite profile keeps only the tiles near the
 *   view, so the tile is asked for first, as the walker's teleport does. Throws where there is nothing to stand on,
 *   and says so when no tile of the page covers the point (`?tiles=N` keeps only the N nearest tiles in its list).
 * - `settle(quietMs)`: every tile in (the first full load), the WebGL context not lost, the tiles under the view's
 *   focus in (the target in orbit, the camera in fly, the walker in walk: `app.focus`), and no tile or far version
 *   downloading for `quietMs`; then a redraw and its two frames.
 * - `until(ok)`: resolves when `ok()` is true, checked every 250 ms.
 */
export function viewTools() {
  const c = window.__campus, app = c.app, w = app.world, gl = app.renderer.getContext(), focus = new c.THREE.Vector3();
  const until = ok => new Promise(done => { const tick = () => (ok() ? done() : setTimeout(tick, 250)); tick(); });
  const busy = () => { app.focus(focus); return gl.isContextLost() || w.tiles.some(t => t.state === 'loading' || (t.farLoading && !t.far)) || !w.isLoaded(focus.x, focus.z); };
  window.__view = {
    until,
    async groundAt(x, z) {
      if (!w.isLoaded(x, z)) { w.prioritize(x, z); await until(() => w.isLoaded(x, z)); }
      const g = c.groundAt(x, z);
      if (g === null) throw new Error(`no ground at ${x} ${z}${w.tileAt(x, z) ? '' : ': no tile of this page covers it'}`);
      return g;
    },
    async settle(quietMs) {
      await until(() => c.loaded);
      let since = performance.now();
      await until(() => { if (busy()) since = performance.now(); return performance.now() - since >= quietMs; });
      await new Promise(done => { let n = 0; const off = app.on('drawn', () => { if (++n === 2) { off(); done(); } }); app.invalidate(); });
    },
  };
}
