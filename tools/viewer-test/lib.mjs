// Shared helpers for the headless viewer checks: a static file server for the checkout and a
// Chromium launch: on the graphics card of a Linux machine that has one (halo), else in software, so the checks run on a machine with no GPU.
import { createServer } from 'node:http';
import { accessSync, constants, createReadStream, existsSync, readdirSync, statSync, writeFileSync } from 'node:fs';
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
// the built site (tools/web-export/site.sh) when there is one: detail levels, shared files and the manifest are not in git
const SITE = join(ROOT, '_site');
export const SITE_ROOT = existsSync(join(SITE, 'models/main/manifest.json')) ? SITE : ROOT;
export function serve(root = SITE_ROOT) {
  const server = createServer((req, res) => {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
    let file = join(root, path);
    try {
      if (statSync(file).isDirectory()) file = join(file, 'index.html');
      const { size } = statSync(file);
      res.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'content-length': size, 'cache-control': 'no-store' });
      createReadStream(file).pipe(res);
    } catch { res.writeHead(404).end('not found'); }
  });
  return new Promise(done => server.listen(0, '127.0.0.1', () => done({ url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() })));
}

/**
 * A time limit that stands still while this process does: halo can pause all workers (the group of processes is frozen), and a pause is no fault of a run. Each
 * second counts as at most five. Returns a timer for clearTimeout; its `passed` is the time that counted, in ms.
 */
export function limit(act, ms) {
  let last = Date.now();
  const timer = setInterval(() => { const now = Date.now(); timer.passed += Math.min(now - last, 5000); last = now; if (timer.passed >= ms) { clearInterval(timer); act(); } }, Math.min(1000, ms));
  timer.passed = 0; return timer;
}

/** Playwright from this project's environment: a normal install, or the folder named by PLAYWRIGHT_PATH (or `path`). */
export async function playwright(path = null) {
  if (!path) for (const name of ['playwright', 'playwright-core']) { try { return await import(name); } catch { /* not installed next to the repo */ } }
  const require = createRequire(join(path ?? process.env.PLAYWRIGHT_PATH ?? '/opt/node-tools/node_modules', 'x.js'));
  try { return require('playwright'); } catch { return require('playwright-core'); }
}

/** The version of the Playwright that `playwright()` gives: the two ends of a line to a browser elsewhere must be of one version. */
function playwrightVersion() {
  for (const from of [import.meta.url, join(process.env.PLAYWRIGHT_PATH ?? '/opt/node-tools/node_modules', 'x.js')]) for (const name of ['playwright', 'playwright-core']) try { return createRequire(from)(`${name}/package.json`).version; } catch { /* not there */ }
  return null;
}

/** The exit code of shots-run.mjs when a page on the GPU lost its WebGL context. */
export const LOST = 76;
/** The frame times that still count after such an end: those in `kept`, from before that browser, but for the poses it timed. These leave `done` too, so that the next browser times both builds of them. */
export function again(times, kept, done) {
  const lost = new Set(times.filter(t => !kept.includes(t)).map(t => t.pose));
  for (const key of Object.keys(done)) if (lost.has(key.slice(key.indexOf('/') + 1))) delete done[key];
  return kept.filter(t => !lost.has(t.pose));
}
/** Whether every build has its picture of a pose: `done` has them by build and pose, as shots-run.mjs `shootBuild` names them. */
export const shot = (builds, done, name) => builds.every(b => done[`${b.label || 'shot'}/${name}`]);
// Older Chromium builds carry known security holes; the fleet keeps nothing older than this one.
const MIN_CHROME = [156, 0, 8078, 73];
const SYSTEM_CHROME = '/opt/google/chrome/chrome';
const older = (v, min) => { for (let i = 0; i < min.length; i++) if ((v[i] ?? 0) !== min[i]) return (v[i] ?? 0) < min[i]; return false; };

/** Whether this Linux has a graphics card that this user may draw on (halo). Never in CI, whose checks are of the software path, so that they are the same everywhere. */
export function renderNode({ dir = '/dev/dri', env = process.env } = {}) {
  if (env.CI) return false;
  try { return readdirSync(dir).filter(f => /^renderD\d+$/.test(f)).some(f => { try { accessSync(join(dir, f), constants.R_OK | constants.W_OK); return true; } catch { return false; } }); } catch { return false; }
}
/** What a tool draws on when nobody says it: that card, or null for software. CAMPUS_GPU names another ANGLE backend, or `software`. */
export const drawsOn = ({ env = process.env, card = renderNode({ env }) } = {}) => (env.CAMPUS_GPU === 'software' ? null : env.CAMPUS_GPU ? { angle: env.CAMPUS_GPU } : card ? { angle: 'vulkan' } : null);

/**
 * Start headless Chrome with the sandbox on. `gpu` null: WebGL in software; left out: as `drawsOn` says.
 * Uses CHROME_PATH, else the system Chrome, else Playwright's own browser. Refuses a build older than MIN_CHROME,
 * and refuses to start as root, where Chrome only runs without its sandbox.
 * `gpu` ({ browser, playwright }: Windows paths, from shots.mjs --gpu): that Chrome or Edge on the machine's GPU
 * through Direct3D 11 instead, or with `angle: 'd3d11on12'` through Direct3D 11 on 12. `gpu` { angle: 'vulkan' } (on Linux with a render node): this
 * Chrome on the machine's GPU through Vulkan.
 * From halo and the other Linux machines of the fleet the browser comes from Legion or a4000 when one has a free place (far.mjs); the script and its local servers stay here.
 * `here`: this machine, whatever is free elsewhere, for a script that measures time or needs the browser's files. CAMPUS_HERE=1 says the same for a whole run.
 */
export async function launch(asked, { here = false } = {}) {
  const held = process.env.SHOTS_SLOT, inRun = Boolean(held && existsSync(held)), gpu = asked === undefined ? drawsOn() : asked;
  const { chromium } = await playwright(gpu?.playwright);
  if (!here && process.platform === 'linux') {
    const { farBrowser, mayGo } = await import('./far.mjs').catch(() => ({ mayGo: () => false })), version = playwrightVersion(); // shots.mjs carries only some files of the tool elsewhere
    if (version && mayGo({ gpu: asked, windows: existsSync('/proc/sys/fs/binfmt_misc/WSLInterop'), held: inRun })) {
      const browser = await farBrowser({ chromium, version, who: (await import('./slot.mjs')).workerOf() });
      if (browser) { if (inRun) try { writeFileSync(process.env.SHOTS_RELEASE, ''); } catch { /* the command is over */ } return browser; } // the place here goes to the next one
    }
  }
  // every browser on a shared Linux machine has a place in its line (slot.mjs): that of the run that starts it, else one of its own
  const placed = process.platform !== 'linux' || process.env.CI || inRun;
  const back = placed ? null : await (await import('./slot.mjs')).slotForBrowser();
  let browser; try { browser = await chromium.launch(optionsFor(gpu)); } catch (e) { back?.(); throw e; }
  if (back) browser.on('disconnected', back);
  try { checkChrome(browser.version()); } catch (e) { await browser.close(); throw e; }
  return browser;
}
/** The launch options for what `gpu` says, left out: as `drawsOn` says. For a tool that starts its browser itself, with a profile on disk. */
export const optionsFor = (gpu = drawsOn()) => (gpu ? gpuOptions(gpu) : chromeOptions());
/** Playwright launch options for that Chrome in software (also for a persistent profile: `chromium.launchPersistentContext`). */
export function chromeOptions() {
  if (process.getuid?.() === 0) throw new Error('Chrome needs its sandbox, which does not run as root: run as an ordinary user (tools/viewer-test/shots.mjs does this with --user)');
  const executablePath = process.env.CHROME_PATH || (existsSync(SYSTEM_CHROME) ? SYSTEM_CHROME : undefined);
  return { executablePath, chromiumSandbox: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'],
    ...(process.platform === 'linux' && { env: { ...process.env, DBUS_SESSION_BUS_ADDRESS: 'disabled:' } }) }; // without the session bus Chrome stays in the scope of its run (slot.mjs `joinWorkers`), where else it makes one of its own
}
/**
 * Launch options for a Windows Chrome or Edge on the GPU (Direct3D 11 through ANGLE), or with `angle: 'vulkan'` the
 * local Linux Chrome on the GPU (Vulkan through ANGLE), sandbox on. Chrome 159 on halo's Radeon 8060S reports
 * `ANGLE (AMD, Vulkan ... (RADV STRIX_HALO) ...)` with these flags; adding the VulkanFromANGLE feature leaves pages
 * with no WebGL context.
 */
export function gpuOptions({ browser, angle }) {
  if (angle === 'vulkan') return { ...chromeOptions(), args: ['--use-angle=vulkan', '--ignore-gpu-blocklist'] };
  return { executablePath: browser, chromiumSandbox: true, args: [`--use-angle=${angle ?? 'd3d11'}`, '--ignore-gpu-blocklist', '--enable-gpu'] };
}
/** Throws for a Chrome build older than MIN_CHROME. */
export function checkChrome(version) {
  if (older(version.split('.').map(Number), MIN_CHROME)) throw new Error(`Chrome ${version} is older than ${MIN_CHROME.join('.')}: install a current Chrome and set CHROME_PATH`);
}

/**
 * `url` with the campus held still in time: ?live=0 opens it in the default afternoon under a clear sky and asks nobody
 * for the weather (docs/VIEWER.md "The campus as it is now"), so that a check gives the same answer at every hour. Every
 * page a tool opens goes through this, but one that `open` gives a clock of its own.
 */
export const still = url => { const u = new URL(url); if (!u.searchParams.has('live')) u.searchParams.set('live', '0'); u.searchParams.set('shaders', '1'); return u.href; };

/**
 * Open the viewer in headless Chromium. Collects console errors, page errors and failed requests in `problems`.
 * `now`: open it live, as a visitor does, at this instant and with these `reports` for the National Weather Service's
 * (GeoJSON features): the page's clock runs on from there, and the request is answered here. `asked` counts them. `gpu`: as `launch` takes it.
 */
export async function open(url, { width = 1280, height = 800, touch = false, init = null, minutes = 30, now = null, reports = [], gpu } = {}) {
  const browser = await launch(gpu);
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: touch });
  const page = await context.newPage(); page.setDefaultTimeout(minutes * 60 * 1000); // software WebGL is slow
  const problems = [];
  page.on('console', m => { if (m.type() === 'error') problems.push(`console: ${m.text()}`); });
  page.on('pageerror', e => problems.push(`page error: ${e.message}`));
  page.on('requestfailed', r => { if (r.failure()?.errorText !== 'net::ERR_ABORTED') problems.push(`request failed: ${r.url()}`); });
  page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
  await page.addInitScript(pageClock);
  for (const script of [init].flat().filter(Boolean)) await page.addInitScript(script);
  let asked = 0;
  if (now) {
    await page.addInitScript(at => { const D = Date, gone = Date.parse(at) - D.now(); globalThis.Date = class extends D { constructor(...a) { super(...(a.length ? a : [D.now() + gone])); } static now() { return D.now() + gone; } }; }, now);
    await context.route('https://api.weather.gov/**', r => { asked++; return r.fulfill({ contentType: 'application/geo+json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify({ type: 'FeatureCollection', features: reports }) }); });
  }
  await context.route('https://*.workers.dev/**', r => r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{}' })); // no live trains in a check
  await page.goto(now ? url : still(url));
  return { browser, page, problems, get asked() { return asked; } };
}

/**
 * In every page that `open` opens: a clock of the time in which the page answers. One picture drawn in software can hold the page's thread
 * for half a minute, and nothing on the page can change or be read in that time (#783: a button was called dead that had been
 * pressed before the picture began). So a held thread counts for a second at most, and a slow machine only takes longer.
 * - `__answered()`: that time so far, in ms.
 * - `__within(seconds, ok, arg)`: what `ok(arg)` gives once it is true, or null after that many seconds of this clock.
 */
export function pageClock() {
  let ms = 0, last = performance.now();
  setInterval(() => { const now = performance.now(); ms += Math.min(now - last, 1000); last = now; }, 100);
  window.__answered = () => ms;
  window.__within = async (seconds, ok, arg) => {
    for (const from = ms; ;) {
      const got = await ok(arg);
      if (got) return got;
      if (ms - from > seconds * 1000) return null;
      await new Promise(next => setTimeout(next, 100));
    }
  };
}
/**
 * Wait until `ok(arg)`, a function for the page (or its text), gives something true there, and give that back. `what` says what did not come: a text, or a
 * function that throws. The limit is in seconds in which the page answers (`pageClock`), so it ends a wait in vain and not a slow one.
 */
export async function comes(page, seconds, what, ok, arg = null) {
  const got = await page.evaluate(`window.__within(${seconds}, ${ok}, ${JSON.stringify(arg)})`);
  if (got) return got;
  if (typeof what === 'function') await what();
  throw new Error(`${what} (the page answered for ${seconds} s)`);
}
/** For `comes`: an element shows, or does not. */
export const shows = q => { const e = document.querySelector(q), b = e?.getBoundingClientRect(); return !!b && b.width > 0 && b.height > 0 && getComputedStyle(e).visibility === 'visible'; };
export const hides = q => { const e = document.querySelector(q), b = e?.getBoundingClientRect(); return !b || !(b.width > 0 && b.height > 0) || getComputedStyle(e).visibility !== 'visible'; };
/** For `comes`: clicks an element as soon as it shows with nothing over its middle. */
export const taps = q => {
  const e = document.querySelector(q), b = e?.getBoundingClientRect();
  if (!b?.width || !b.height || !e.contains(document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2))) return false;
  e.click(); return true;
};

/**
 * In a page, as it opens or later: from now on the chip takes all that is sent to it and draws nothing, for steps that look at no picture (every draw
 * command, those of the extensions too: viewer/parts.js draws many parts with one of WEBGL_multi_draw). `window.__still = false` lets it draw again.
 */
export const drawNothing = () => {
  window.__still = true;
  const P = WebGL2RenderingContext.prototype, get = P.getExtension, seen = new WeakSet();
  const still = o => { if (o && !seen.has(o)) { seen.add(o); for (const n in o) if (/^(multi)?draw(Range)?(Elements|Arrays)/i.test(n)) { const draw = o[n]; o[n] = function (...a) { if (!window.__still) return draw.apply(this, a); }; } } return o; };
  still(P); P.getExtension = function (n) { return still(get.call(this, n)); };
  window.__campus?.app.renderer.getContext().getExtension('WEBGL_multi_draw'); // the one that the page holds already
};

/** Wait until the first tiles are in (`ready`) or all that is asked for is (`loaded`: near the view; every tile with `?all` or `?tiles=N`). */
export const waitFor = (page, flag) => page.waitForFunction(f => window.__campus?.[f], flag, { polling: 500 });

/**
 * In the page, once the viewer has started (`page.evaluate(viewTools)`): installs `window.__view`, the one wait every
 * check uses before it shoots or measures.
 * - `groundAt(x, z)`: the ground height there once its tile is in. Only the tiles near the view are kept, so the tile
 *   is asked for first, as the walker's teleport does. Throws where there is nothing to stand on,
 *   and says so when no tile of the page covers the point (`?tiles=N` keeps only the N nearest tiles in its list).
 * - `settle(quietMs)`: the first load over, the WebGL context not lost, the tiles under the view's focus in (the
 *   target in orbit, the camera in fly, the walker in walk: `app.focus`) unless the viewer leaves them to a detail level, as it does from high up, and no tile near the view still to come and
 *   no tile or detail level downloading, and every tree in its last form and season (#938), for `quietMs`; then a redraw and its two frames. A build from before the detail levels (the base of a
 *   comparison, shots.mjs) has far versions in their place.
 * - `until(ok)`: resolves when `ok()` is true, checked every 250 ms.
 * - `film(id, k, { light, weather, turn, after, date })`: the view at share `k` of a film shot of the place shown (its name in
 *   viewer/film-shots.js or film-bloomfield.js, or its data, to try a shot that is not in there yet) with its lens, light, shadow box and
 *   train, held still. `date`: a day (YYYY-MM-DD, the shown one without it); the rest as in a row of film-plan.js planPlay (of two
 *   weathers the second once its change has ended), without it the shot's own light and the first weather it is made for. The caller waits (`settle`) and takes the picture; `film(null)`
 *   gives back the lens, the light, the weather and the trains.
 */
export function viewTools() {
  const c = window.__campus, app = c.app, w = app.world, gl = app.renderer.getContext(), focus = new c.THREE.Vector3();
  const until = ok => new Promise(done => { const tick = () => (ok() ? done() : setTimeout(tick, 250)); tick(); });
  let polar = null, flier = null;
  const comes = () => { if (app.away) return false; const names = w.near?.waiting; return !!names?.length && w.tiles.some(t => t.state === 'queued' && names.includes(t.file)); }; // not one that failed
  // from high up the viewer leaves the square at the focus to its detail level, and it never comes in full
  // (several can lie there, one of them in and another not): then none waits, none loads and none is asked for again after a failure
  const left = () => !app.away && !!w.near && !comes() && !w.tiles.some(t => t.state === 'loading' || (t.state !== 'ready' && t.fails && t.fails < 3));
  const grows = () => (c.trees?.settled === undefined ? c.trees?.stats?.grown?.waiting > 0 : !c.trees.settled); // a build from before `settled` tells only of the growing, not of a season on its way
  const busy = () => { app.focus(focus); return grows() || comes() || gl.isContextLost() || w.levels?.loading || app.townFine?.loading || w.tiles.some(t => t.state === 'loading' || (t.farLoading && !t.far)) || !(w.isLoaded(focus.x, focus.z) || left()); };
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
      await c.trees?.grow?.().catch(() => {}); // what grows the trees near the eye; when it does not load they stay cards
      let since = performance.now();
      await until(() => { if (busy()) since = performance.now(); return performance.now() - since >= quietMs; });
      await new Promise(done => { let n = 0; const off = app.on('drawn', () => { if (++n === 2) { off(); done(); } }); app.invalidate(); });
    },
    async film(id, k = 0, { light = null, weather = null, turn = [1, 6], after = null, date = null } = {}) {
      const { camera, controls } = c, look = app.look;
      if (id === null) {
        app.setLens(null); flier?.hide(); look.setLapse(null); look.setShadowHalf(null); app.trains?.film(null); look.setFloods?.(false); app.weather.set('clear', { seconds: 0 }); app.resetTime(); app.view.release('film');
        if (polar !== null) { controls.maxPolarAngle = polar; polar = null; }
        return;
      }
      const [place, { shotPose, lensFor }, { lightInstant, railFor }, { sunTimes }, { CAMPUS }, { montclairClock }] = await Promise.all(
        [app.away ? `film-${app.away}` : 'film-shots', 'shot-math', 'cinema-math', 'sun', 'geo', 'finds-math'].map(f => import(new URL(`viewer/${f}.js`, location.href).href)));
      // a build from before the records of the places (the base of a comparison) has the campus's list alone
      const { shots, rail: line } = place[(app.away ?? 'montclair').toUpperCase()] ?? { shots: place.SHOTS }, s = typeof id === 'string' ? shots[id] : id; if (!s) throw new Error(`no film shot named ${id}`);
      const day = sunTimes(date ? new Date(`${date}T17:00:00Z`) : app.time.date, CAMPUS.lat, CAMPUS.lon), sun = { sunrise: +day.sunrise, sunset: +day.sunset };
      if (s.train !== undefined) await until(() => app.trains !== undefined); // they load after the campus
      const rail = s.train === undefined ? null : railFor(app.trains?.weekday?.() ?? app.trains?.plan, montclairClock(day.sunset).minute * 60, line);
      if (app.state.mode !== 'orbit') await app.setMode('orbit'); // on foot (a town comes that way) the walker keeps the camera
      await until(() => app.view.modeOf('film')); app.view.take('film'); // as cinema.js: else app.js holds a low camera over the ground
      polar ??= controls.maxPolarAngle; controls.maxPolarAngle = Math.PI - 0.01; // an eye-level shot may look up
      const [first, second] = [].concat(weather ?? s.air?.[0] ?? 'clear'), gone = k * s.seconds - turn[0];
      app.weather.set(first, { seconds: 0, after });
      if (second && gone > 0) { app.weather.set(second, { seconds: turn[1] }); app.weather.step(gone / 40, 40); } // as far on as the film has it by then
      const L = light ?? (s.light === 'train' ? rail.light : s.light), at = q => new Date(lightInstant(L, q, sun));
      look.setLapse(L.length === 3 ? q => app.setTime(at(q), { step: true }) : null); app.setTime(at(k)); // as cinema.js `stage`
      app.trains?.film(rail && rail.at + s.train + k * s.seconds, { held: true });
      const p = shotPose(s, k * s.seconds), fov = lensFor(p.fov, camera.aspect);
      look.setShadowHalf(s.shadow ?? null); look.setFloods?.(!!s.floods); app.setLens(fov, { near: p.near });
      camera.position.set(...p.position); controls.target.set(...p.target); camera.lookAt(controls.target);
      flier?.hide(); if (s.fly) { flier ??= (await import(new URL('viewer/flier.js', location.href).href)).createFlier(app); await flier.bring(); flier.show(s, k * s.seconds); }
      app.refreshView();
    },
  };
}
