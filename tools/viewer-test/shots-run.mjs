// The browser half of tools/viewer-test/shots.mjs. Do not run it by hand: shots.mjs starts it in its own process
// group, sends it the job over IPC, writes the pictures it sends back and kills the group on a timeout or a signal.
// It starts one Chrome, shoots every build and pose in turn with that one browser, and closes it in `finally`.
// With --gpu from WSL it runs under Windows node.exe, where there is no IPC channel: the job comes as one JSON line on
// stdin and every message goes back as one JSON line on stdout. With --gpu on Linux it runs here over IPC as usual.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { execFileSync, spawn } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { constants, setPriority } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { LOST, launch, optionsFor, still, viewTools } from './lib.mjs';

// Starts Playwright's command line so that every port it opens is on this machine's loopback: its tunnel to the script's local servers (exposeNetwork) names no address, and would listen to the whole network
const LOOPBACK = "const { Server } = require('net'), listen = Server.prototype.listen, here = '127.0.0.1'; Server.prototype.listen = function (at, ...rest) { if (typeof at === 'string' && !/^[0-9]+$/.test(at)) return listen.call(this, at, ...rest); if (at && typeof at === 'object') return listen.call(this, at.path ? at : { ...at, host: here }, ...rest); return listen.call(this, { port: Number(typeof at === 'function' ? 0 : at ?? 0), host: here }, ...[at, ...rest].filter(a => typeof a === 'function')); }; require(process.argv[1]);";
const ipc = Boolean(process.send);
let ending = false; // a page lost its WebGL context (lostContext): what the rest of the run still says is about a browser that is gone
const send = (msg, last = false) => ending && !last ? new Promise(() => {}) : new Promise(done => (ipc ? process.send(msg, done) : process.stdout.write(`${JSON.stringify(msg)}\n`, done)));
const log = text => send({ log: text });
// what this process is doing now; shots.mjs ends the run when it stays the same for --stall minutes
const step = (text, more = {}) => {
  const now = `${text} ${more.key ?? ''}`;
  if (stalls && now !== stalls.now) { clearTimeout(stalls.timer); stalls.now = now; stalls.timer = setTimeout(() => askCard(stalls.browser, now), stalls.ms * 0.8 + (more.wait ?? 0)); }
  return send({ step: text, ...more });
};
let stalls = null; // on a GPU: { browser, ms: the time limit of one step, now, timer }
/** Shortly before a step reaches its limit: whether the graphics card still draws for this browser. A page that only never becomes still is no fault of the card. */
async function askCard(browser, now) {
  await send({ card: now, answers: false });
  try {
    const page = await browser.newPage();
    const drew = await page.evaluate(() => {
      const g = new OffscreenCanvas(1, 1).getContext('webgl2'), pixel = new Uint8Array(4);
      g.clearColor(0, 1, 0, 1); g.clear(g.COLOR_BUFFER_BIT); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, pixel);
      return pixel[1] === 255;
    });
    if (drew) await send({ card: now, answers: true });
    await page.close();
  } catch { /* no answer */ }
}

// The parent is gone (killed, or it crashed): stop, so this browser does not outlive the run.
if (ipc) process.on('disconnect', () => process.exit(1));
const lines = ipc ? null : createInterface({ input: process.stdin });
if (lines) lines.on('close', () => process.exit(1));

/** Chrome's process: Playwright runs in this process and starts Chrome as its child, in a process group of its own. */
function chromePid() {
  if (process.platform === 'win32') return null; // shots.mjs stops the Windows tree with taskkill instead
  if (!existsSync('/proc')) { // macOS: no /proc, so ask ps for this process's children
    for (const row of execFileSync('ps', ['-A', '-o', 'pid=,ppid=,comm='], { encoding: 'utf8' }).split('\n')) {
      const [pid, ppid, ...comm] = row.trim().split(/\s+/);
      if (Number(ppid) === process.pid && /chrom/i.test(comm.join(' '))) return Number(pid);
    }
    return null;
  }
  for (const pid of readdirSync('/proc').filter(d => /^\d+$/.test(d))) {
    try {
      const stat = readFileSync(`/proc/${pid}/stat`, 'utf8'), fields = stat.slice(stat.lastIndexOf(')') + 2).split(' ');
      if (Number(fields[1]) === process.pid && /chrom/i.test(stat.slice(stat.indexOf('(') + 1, stat.lastIndexOf(')')))) return Number(pid);
    } catch { /* gone, or another user's */ }
  }
  return null;
}

/** Default date for a pose's "HH:MM" time: the viewer's default day, in Montclair's daylight time. */
const DAY = '2026-09-22', ZONE = '-04:00';
const timeOf = pose => (/^\d\d:\d\d$/.test(pose.time ?? '') ? `${DAY}T${pose.time}:00${ZONE}` : pose.time ?? null);

/**
 * In the page: put the camera at the pose, then wait until the view is settled (lib.mjs viewTools: the one wait).
 * A pose's `ground` height is read once the tile there is in. Returns the camera and target used.
 */
async function poseAndSettle({ pose, time, quietMs }) {
  const c = window.__campus, app = c.app, v = window.__view;
  await v.until(() => c.loaded);
  if (v.lens) { app.setLens(null); v.lens = false; }
  let p = pose.stop ? null : [...pose.camera, ...pose.target];
  if (pose.stop) { // as the tour shows that place, once its ground is in
    await v.until(() => c.tools.tour); const place = app.places.find(q => q.name === pose.stop); if (!place) throw new Error(`no place named ${pose.stop}`);
    const list = ({ position, target }) => [...position.toArray(), ...target.toArray()];
    c.goto(...list(app.placePose(place, 'southwest'))); await v.settle(quietMs); p = list(await c.tools.tour.viewOf(place));
  }
  if (app.player.held) { app.player.step = app.player.held; app.player.held = null; }
  if (pose.ground) { const g = await v.groundAt(...pose.ground); p[1] += g; p[4] += g; }
  if (time) app.setTime(new Date(time)); else app.resetTime();
  // "weather", with "after" for a sky that has just cleared: the clock is held, so the picture is the same every time
  if (app.weather) { app.weather.set(pose.weather ?? 'clear', { seconds: 0, after: pose.after ?? null }); app.weather.hold(pose.weather || pose.after ? pose.clock ?? 8 : null); await v.until(() => app.weather.ready); }
  c.goto(...p);
  if (pose.mode === 'fly' || pose.mode === 'walk') {
    // set the pose directly, as a share link does (viewer/ui.js applyView): orbit's angle clamp would move an upward look
    c.camera.position.set(p[0], p[1], p[2]); c.controls.target.set(p[3], p[4], p[5]); c.camera.lookAt(p[3], p[4], p[5]); app.invalidate();
    if (pose.mode === 'fly') await app.setMode('fly');
    else await app.setMode('walk', { at: { x: p[0], y: p[1] - 1.65, z: p[2] } });
    if (pose.mode === 'walk') app.setView(pose.view ?? 'first');
    if (pose.lens) { app.setLens(pose.lens, { near: 0.1 }); v.lens = true; app.invalidate(); }
  }
  await v.settle(quietMs);
  if (pose.walk) {
    // so many seconds on foot in steps of 1/60 s, whatever a frame takes to draw; then the walker is held in mid stride for the picture
    const { as = null, move = [0, 0], run = false, seconds = 0, jump = false, glide = null, turn = 0, tilt = 0, after = 0 } = pose.walk, w = app.player, rest = { moveX: 0, moveZ: 0, lookX: 0, lookY: 0, rise: 0, zoom: 0, run: false, jump: false };
    await app.wear?.(as); // without `as`, the one that is chosen: its file must be in before the steps
    for (let i = 0, n = Math.round(seconds * 60); i < n; i++) { app.emit('frame', { dt: 1 / 60, time: performance.now() }); w.step(1 / 60, { ...rest, moveX: move[0], moveZ: move[1], run, jump: (jump && i === 0) || (glide !== null && i === Math.round(glide * 60)) }); }
    w.step(1 / 60, { ...rest, moveX: seconds ? move[0] : 0, moveZ: seconds ? move[1] : 0, run, lookX: turn, lookY: tilt }); for (let i = 0; i < Math.round(after * 60); i++) w.step(1 / 60, rest);
    w.held = w.step; w.step = () => {}; await v.settle(quietMs);
  }
  return p;
}

/**
 * In the page, at a settled pose: the cost of one still frame, `frames` times after `warmup` unmeasured ones, or as
 * many as fit in `seconds` (at least 5: software rendering takes seconds a frame). Each
 * frame is the viewer's own per-frame work (look.update, look.render at full resolution) followed by a one-pixel
 * readPixels, which waits until the GPU has finished it, so a sample is CPU and GPU time for one frame. Frames are
 * drawn back to back, not on the display's clock (headless Chrome paces requestAnimationFrame at 60 Hz).
 * `blank`: everything in the scene but its lights hidden while timing (shown and drawn again after), so the result is what a frame
 * costs with nothing to draw: the passes, the clears, the readPixels wait and this loop. `least`: the fewest frames.
 */
async function frameTimes({ frames, warmup, seconds, blank = false, least = 5 }) {
  const c = window.__campus, app = c.app, gl = app.renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const renderer = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  const target = app.state.mode === 'orbit' ? c.controls.target : null, px = new Uint8Array(4), t = [];
  const end = performance.now() + seconds * 1000;
  let breath = performance.now(), triangles = 0, calls = 0;
  const stats = app.renderer.info, autoReset = stats.autoReset;
  // blank: the scene's children (tile roots, sky, markers) hidden, not each mesh, so look.js's cull, which sets the
  // meshes' own visibility, cannot bring one back; hidden again after every update in case something shows a child
  const hidden = blank ? app.scene.children.filter(o => !o.isLight && o.visible) : [];
  const hide = () => { for (const o of hidden) o.visible = false; };
  const one = async () => {
    // the frame's triangles over every render pass (the high profile's effect passes draw after the scene and
    // would otherwise reset the count to their own fullscreen triangle)
    stats.autoReset = false; stats.reset();
    const t0 = performance.now();
    app.look.update(target, false); hide(); app.look.render(false);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const ms = performance.now() - t0;
    triangles = stats.render.triangles; calls = stats.render.calls; stats.autoReset = autoReset;
    // let the page breathe every 250 ms (not timed); not after every frame, where the GPU would idle and clock down
    if (performance.now() - breath > 250) { await new Promise(r => setTimeout(r)); breath = performance.now(); }
    return ms;
  };
  for (let i = 0; i < warmup && performance.now() < end; i++) await one();
  while (t.length < frames && (t.length < least || performance.now() < end)) t.push(await one());
  // the scene back, drawn once, so the pose's picture is not the last blank frame
  if (blank) { for (const o of hidden) o.visible = true; app.look.update(target, false); app.look.render(false); }
  return { renderer, times: t, triangles, calls };
}

/** In a page before it starts: `__hold(true)` stops what the page draws by itself, until `__hold(false)`. */
function holdFrames() {
  const ask = window.requestAnimationFrame.bind(window); let held = null;
  window.requestAnimationFrame = f => (held ? (held.push(f), 0) : ask(f));
  window.__hold = on => { if (on) { held ??= []; return; } const all = held ?? []; held = null; for (const f of all) ask(f); };
}

const TURNS = 4; // each build's frames are timed in so many turns
/**
 * Time a pose that is settled on each of `pages` ({ page, build }): one build, or two in turns, A B B A A B B A, so that whatever else the machine
 * does meets both alike. Sends one result a build; `turns_ms` holds the median of each turn: their spread says how far to trust the median.
 */
async function timePose(pages, job, pose) {
  const { frames = 300, warmup = 30, seconds = 60, blank = false } = pose.frametime === true ? {} : pose.frametime;
  const turn = { frames: Math.ceil(frames / TURNS), warmup: Math.ceil(warmup / TURNS), seconds: seconds / TURNS, blank, least: 2 }, got = pages.map(() => []);
  const hold = on => Promise.all(pages.map(({ page }) => page.evaluate(on => window.__hold(on), on)));
  await hold(true); // else the page that waits draws on the same card
  for (let n = 0; n < TURNS; n++) for (const i of n % 2 ? pages.map((_, i) => i).reverse() : pages.keys()) {
    await step(`${pages[i].build.label} ${pose.name}: timing frames, turn ${n + 1} of ${TURNS}`.trim());
    for (const [k, p] of pages.entries()) await p.slow?.(k === i); // only the one that is timed is slow
    got[i].push(await pages[i].page.evaluate(frameTimes, turn));
  }
  await hold(false); for (const p of pages) await p.slow?.(true);
  for (const [i, { build }] of pages.entries()) {
    const sorted = list => [...list].sort((a, b) => a - b), r2 = v => Math.round(v * 100) / 100, at = (t, q) => r2(t[Math.min(t.length - 1, Math.ceil(q * t.length) - 1)]);
    const t = sorted(got[i].flatMap(g => g.times)), turns = got[i].map(g => at(sorted(g.times), 0.5)), { renderer, triangles, calls } = got[i][0];
    const ft = { renderer, frames: t.length, median_ms: at(t, 0.5), turns_ms: turns, p95_ms: at(t, 0.95), min_ms: r2(t[0]), max_ms: r2(t[t.length - 1]), mean_ms: r2(t.reduce((a, b) => a + b, 0) / t.length), triangles, calls };
    await send({ frametime: { pose: pose.name, build: build.label || null, lite: pose.lite ?? null, quality: pose.quality ?? job.quality, blank, ...ft } });
    await log(`${build.label} ${pose.name} frame time: median ${ft.median_ms} ms, turns ${Math.min(...turns)} to ${Math.max(...turns)} ms, p95 ${ft.p95_ms} ms over ${ft.frames} frames (${ft.renderer})`.trim());
  }
}
/** With --compare, before any picture: both builds open beside each other, and each pose with `frametime` timed in turns. A strip is timed as it is shot. */
const inTurns = (job, pose) => job.compare && pose.frametime && !pose.strip;
async function timeBuilds(browser, job) {
  for (const [n, group] of job.builds[0].groups.entries()) {
    const poses = group.poses.filter(p => inTurns(job, p) && !job.timed.includes(p.name) && !job.builds.every(b => job.done.includes(`${b.label}/${p.name}`))); // `timed`: in an earlier turn, or before --resume
    if (!poses.length) continue;
    for (let attempt = 1, left = poses; left.length; attempt++) {
      const open = [];
      try {
        for (const build of job.builds) open.push(Object.assign(await openGroup(browser, job, build, build.groups[n], Date.now()).catch(e => { throw Object.assign(e, { build }); }), { build }));
        for (const pose of [...left]) {
          const time = timeOf(pose);
          for (const { page, build } of open) { await step(`${build.label} ${pose.name}: settling the view to time it`); await page.evaluate(poseAndSettle, { pose, time, quietMs: job.quietMs }); }
          await timePose(open, job, pose);
          left = left.slice(1); attempt = 1; // the next pose has a relaunch of its own
        }
      } catch (e) { // a renderer that died gets one fresh pair of pages, as in shootBuild; `problems`: of a page that did not open
        if (e.problems?.length) await send({ problems: e.problems.map(p => `${e.build?.label || 'page'}: ${p}`), fatal: e.build?.fatal });
        if (attempt > 1 || !(e.crashed || /Target crashed/.test(e.message) || open.some(g => g.crashed))) throw e;
        relaunches++; await log(`renderer relaunch ${relaunches}: timing ${left[0].name}: ${CRASH_HINT}; timing it again on fresh pages`);
      } finally {
        for (const { build, problems, context } of open) {
          if (problems.length) await send({ problems: problems.map(p => `${build.label || 'page'}: ${p}`), fatal: build.fatal });
          await context.close().catch(() => {});
        }
      }
    }
  }
}

/**
 * In the page: walking directions for a route strip. Sets the route to the place or room named `to` (from where the
 * walker stands) if it is not the current one, puts the walker at `mark` along it, facing along the route, then waits
 * as poseAndSettle does. `mark`: metres from the start, or start, enter (the entrance), ride (the first stair or lift
 * landing; ride2 the second) or end, each with an optional +n or -n metres (after a ride, + counts from the landing
 * on the next floor). Returns { label, s } or { error }.
 */
async function onRoute({ to, stepFree, mark, quietMs }) {
  const app = window.__campus.app;
  const { polyline, pointAt, isHop } = await import(new URL('viewer/nav-math.js', location.href).href);
  if (app.route.current?.place.name !== to) {
    const place = [...app.places, ...app.roomPlaces].find(p => p.name === to);
    if (!place || !(await app.route.go(place, { stepFree }))) return { error: `no route to ${to}` };
  }
  const r = app.route.current.route, line = polyline(r.points), events = r.indoor?.events ?? [];
  const rides = events.filter(e => e.kind !== 'enter'), enter = events.find(e => e.kind === 'enter');
  const m = /^(start|enter|ride2?|end)?([+-]\d+(?:\.\d+)?)?$/.exec(String(mark));
  if (!m) return { error: `bad mark ${mark}` };
  const off = Number(m[2] ?? 0), ride = m[1]?.startsWith('ride') ? rides[m[1] === 'ride2' ? 1 : 0] : null;
  if (m[1]?.startsWith('ride') && !ride) return { error: `no ${m[1]} on the route to ${to}` };
  if (m[1] === 'enter' && !enter) return { error: `the route to ${to} does not go in` };
  const base = { start: 0, end: line.length, enter: enter && line.at[enter.index] }[m[1] ?? 'start'] ?? (off > 0 ? line.at[ride.to] : line.at[ride.index]);
  const s = Math.max(0, Math.min(line.length, base + off));
  // the floor at s: the segment's own height indoors (both its ends on one floor), none outdoors
  let i = 1; while (i < line.pts.length - 1 && line.at[i] < s) i++;
  const y = line.pts[i][2] === line.pts[i - 1][2] ? line.pts[i][2] ?? null : null;
  // face 5 m on along the route on this floor (at the end of a floor's run: the way it came)
  let lim = line.length;
  for (let k = i - 1; k < line.pts.length - 1; k++) if (isHop(line.pts, k)) { lim = line.at[k]; break; }
  const [x, z] = pointAt(line, s), on = Math.min(s + 5, lim) - s > 0.5;
  const [ax, az] = on ? pointAt(line, Math.min(s + 5, lim)) : [2 * x - pointAt(line, s - 5)[0], 2 * z - pointAt(line, s - 5)[1]];
  await app.player.teleport(x, z, y);
  app.player.yaw = Math.atan2(-(ax - x), -(az - z)); app.player.pitch = -0.12; app.player.refresh();
  await window.__view.settle(quietMs);
  return { label: `${mark} (${Math.round(s)} m)`, s };
}

/**
 * In the page: one moment of a film shot (lib.mjs `__view.film`), settled as poseAndSettle does, its weather held at
 * `clock` seconds. `k`: the share of the shot; null gives the view back what the film changed.
 */
async function onFilm({ film, k, light, weather, turn, after, date, clock = 12, quietMs }) {
  const v = window.__view, { weather: w } = window.__campus.app;
  await v.until(() => window.__campus.loaded);
  w.hold(null);
  if (k === null) return v.film(null);
  await v.film(film, k, { light, weather, turn, after, date });
  await v.until(() => w.ready);
  if (weather || after) w.hold(clock);
  await v.settle(quietMs);
}

/** Draw PNGs (base64) in a grid with a label over each, in a blank page of the same browser. Returns base64 PNG. */
async function sheet(browser, images, columns) {
  const page = await browser.newPage();
  try {
    const url = await page.evaluate(async ({ images, columns }) => {
      const bitmaps = await Promise.all(images.map(async i => createImageBitmap(await (await fetch(`data:image/png;base64,${i.png}`)).blob())));
      const w = Math.max(...bitmaps.map(b => b.width)), h = Math.max(...bitmaps.map(b => b.height)), bar = 30, gap = 8;
      const cols = Math.min(columns, images.length), rows = Math.ceil(images.length / cols);
      const canvas = document.createElement('canvas');
      canvas.width = cols * w + (cols - 1) * gap; canvas.height = rows * (h + bar) + (rows - 1) * gap;
      const g = canvas.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, canvas.width, canvas.height);
      g.font = '18px sans-serif'; g.fillStyle = '#000';
      bitmaps.forEach((b, i) => {
        const x = (i % cols) * (w + gap), y = Math.floor(i / cols) * (h + bar + gap);
        g.fillText(images[i].label, x + 8, y + 21); g.drawImage(b, x, y + bar);
      });
      return canvas.toDataURL('image/png');
    }, { images, columns });
    return url.slice(url.indexOf(',') + 1);
  } finally { await page.close(); }
}

/** In the page: to Bloomfield (viewer/bloomfield.js), and wait until every square of it is in the scene. */
async function goAway(place) {
  const { app } = window.__campus;
  if (place !== 'bloomfield') throw new Error(`no way to ${place}`);
  await app.toBloomfield();
  if (app.away !== place) throw new Error(`${place} did not load`);
  const { squares } = await (await fetch('./viewer/bloomfield.json')).json(), names = new Set(squares.map(s => s.file.replace('.glb', '')));
  await window.__view.until(() => [...app.scene.children, ...app.scene.getObjectByName('away')?.children ?? []].filter(o => names.has(o.name)).length === names.size);
}

/** Open a group's page and wait until what it asks for is in (the tiles near the view, or every tile with `all`). Returns { context, page, problems, crashed }. */
async function openGroup(browser, job, build, group, t0) {
  const context = await browser.newContext({ viewport: { width: job.width, height: job.height }, deviceScaleFactor: job.scale });
  await context.addInitScript(holdFrames);
  await context.addInitScript(() => { try { localStorage.setItem('campus-stick', '1'); } catch { /* no storage on this page */ } }); // no hint of the stick in a picture: it comes and goes by the clock
  const page = await context.newPage();
  let slow = async () => {};
  if (job.slow > 1 || job.line) { // for the page itself: its workers keep their speed
    const cdp = await context.newCDPSession(page), [mbit, ms = 0] = job.line ?? [], bytes = mbit * 1e6 / 8;
    slow = on => cdp.send('Emulation.setCPUThrottlingRate', { rate: on ? job.slow : 1 });
    await slow(true);
    if (job.line) { await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: ms, downloadThroughput: bytes, uploadThroughput: bytes }); }
  }
  page.setDefaultTimeout(0); // shots.mjs owns the time limit and kills the whole run
  const g = { context, page, slow, problems: [], crashed: false };
  page.on('crash', () => { g.crashed = true; });
  page.on('console', m => {
    if (m.type() === 'error') g.problems.push(`console: ${m.text()}`);
    else if (/^THREE\.WebGLRenderer: Context (Lost|Restored)/.test(m.text())) {
      log(`${build.label}${group.query}: ${m.text()}`); if (job.gpu && / Lost/.test(m.text())) lostContext(browser, job.gpu, `${build.label}${group.query}`.trim());
    }
  });
  page.on('pageerror', e => g.problems.push(`page error: ${e.message}`));
  page.on('requestfailed', r => { if (r.failure()?.errorText !== 'net::ERR_ABORTED') g.problems.push(`request failed: ${r.url()}`); });
  page.on('response', r => { if (r.status() >= 400) g.problems.push(`HTTP ${r.status()}: ${r.url()}`); });
  try { await loadGroup(g, build, group, t0, job); } catch (e) {
    await context.close().catch(() => {});
    throw Object.assign(e, { crashed: g.crashed || /Target crashed/.test(e.message), problems: g.problems });
  }
  return g;
}
async function loadGroup({ page, problems }, build, group, t0, job) {
  let told = 0;
  const secs = () => ((Date.now() - t0) / 1000).toFixed(0);
  const label = `${build.label}${group.query}`;
  await step(`${label}: opening the page`);
  await page.goto(still(group.url));
  // every tile in; a progress line a minute until then, since software WebGL can take many minutes
  for (let n = 1; ; n++) {
    try { await page.waitForFunction(() => window.__campus?.loaded, null, { polling: 500, timeout: 10000 }); break; } catch (e) { if (e.name !== 'TimeoutError') throw e; }
    // a failed manifest or a start-up error stops the load: say so within 10 s, not at the time limit
    if (problems.length > told) { await log(`problems so far:\n${problems.slice(told).join('\n')}`); told = problems.length; }
    const p = await page.evaluate(() => window.__campus?.app.world.progress ?? {});
    await step(`${label}: loading tiles, ${p.tiles ?? 0} of ${p.count ?? '?'} in, ${Math.round((p.loaded ?? 0) / 1e6)} MB`, { key: p.loaded });
    if (n % 6) continue;
    await log(`${build.label}${group.query}: ${p.tiles ?? 0} of ${p.count ?? '?'} tiles after ${secs()} s`);
  }
  await log(`${build.label}${group.query}: every tile in after ${secs()} s`);
  // the WebGL renderer, so shots.mjs --gpu can refuse a page that fell back to software
  const renderer = await page.evaluate(() => {
    const gl = window.__campus.app.renderer.getContext(), info = gl.getExtension('WEBGL_debug_renderer_info');
    return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  });
  await send({ renderer, page: `${build.label}${group.query}` });
  await page.evaluate(viewTools);
  if (group.away) { await step(`${label}: going to ${group.away}`); await page.evaluate(goAway, group.away); await log(`${label}: ${group.away} in after ${secs()} s`); }
  // only the 3D view, and the film's layer in #overlay (it holds and dissolves frames between shots)
  if (!job.ui) await page.addStyleTag({ content: 'body>:not(#viewer):not(#overlay),#overlay>:not(.cine){display:none!important}' });
}

/**
 * One pose on an open page: one picture, or the frames of a strip. Each picture goes to shots.mjs as it is taken
 * (`<name>.png`, `<name>-NN.png`; with --compare `<name>.<build>.png`, `<name>.<build>-NN.png`), so a run that is
 * stopped keeps what it shot. Returns [{ file, label, png }].
 */
async function shootPose(page, job, build, pose, secs) {
  const stem = job.compare ? `${pose.name}.${build.label}` : pose.name;
  const take = async (file, label) => { const png = (await page.screenshot()).toString('base64'); await send({ file, png }); return { file, label, png }; };
  const time = timeOf(pose);
  const name = `${build.label} ${pose.name}`.trim();
  const timed = () => timePose([{ page, build }], job, pose);
  if (pose.strip?.film) {
    // a film strip: one frame at each share of the shot (`at`), in the light and weather of a programme's row; no camera
    const { film, at: marks = [0, 0.5, 1], ...row } = pose.strip, list = [];
    for (const [i, k] of marks.entries()) {
      await step(`${name}: ${film} at ${k}`);
      await page.evaluate(onFilm, { film, k, ...row, quietMs: job.quietMs });
      if (pose.frametime && !i) await timed();
      list.push(await take(marks.length > 1 ? `${stem}-${String(i).padStart(2, '0')}.png` : `${stem}.png`, `${build.label} ${film} ${Math.round(k * 100)} %`.trim()));
    }
    await page.evaluate(onFilm, { k: null });
    await log(`${build.label} ${pose.name}: ${film}, ${marks.length} frames, at ${secs()} s`);
    return list;
  }
  await step(`${name}: settling the view`);
  const p = await page.evaluate(poseAndSettle, { pose, time, quietMs: job.quietMs });
  const at = p.map(n => +n.toFixed(1)).join(' ');
  if (pose.frametime && !inTurns(job, pose)) await timed();
  await step(`${name}: taking the picture`);
  if (!pose.strip) {
    const shot = [await take(`${stem}.png`, `${build.label || pose.name}`)];
    await log(`${build.label} ${pose.name} at ${secs()} s: ${at}`);
    return shot;
  }
  if (pose.strip.route) {
    // a route strip: one frame at each mark along the walking directions
    const { route: to, stepFree = false, at: marks = ['start', 'end'] } = pose.strip, list = [];
    for (const mark of marks) {
      await step(`${name}: route mark ${mark}`);
      const f = await page.evaluate(onRoute, { to, stepFree, mark, quietMs: job.quietMs });
      if (f.error) throw new Error(`${pose.name}: ${f.error}`);
      list.push({ label: `${build.label} ${f.label}`.trim(), png: (await page.screenshot()).toString('base64') });
    }
    await log(`${build.label} ${pose.name}: route to ${to}, ${marks.length} frames, at ${secs()} s`);
    return list;
  }
  const { press = null, click = [], hold = null, every = 5, frames = 6 } = pose.strip;
  for (const c of [click].flat()) { if (typeof c === 'string') await page.click(c); else await page.fill(...Object.entries(c)[0]); }
  if (press) await page.keyboard.press(press);
  if (hold) await page.keyboard.down(hold); // held for the whole strip: a walk into a wall (Playwright key name, `KeyW`)
  // frame i is due `i * every` s after the start, however long a screenshot takes; each label is its real time
  const list = [], start = Date.now();
  for (let i = 0; i < frames; i++) {
    const due = start + i * every * 1000 - Date.now();
    await step(`${name}: strip frame ${i + 1} of ${frames}`, { wait: Math.max(0, due) });
    if (due > 0) await page.waitForTimeout(due);
    const at = ((Date.now() - start) / 1000).toFixed(1);
    // one frame is a plain picture (`<name>.png`), as shots.mjs expects
    list.push(await take(frames > 1 ? `${stem}-${String(i).padStart(2, '0')}.png` : `${stem}.png`, `${build.label} ${at} s`.trim()));
  }
  if (hold) await page.keyboard.up(hold);
  if (press) await page.keyboard.press(press); // the same key stops what it started
  await log(`${build.label} ${pose.name}: ${frames} frames every ${every} s, at ${secs()} s`);
  return list;
}

// A renderer that dies (on Linux most often the out-of-memory killer, for example a worker's memory cgroup) takes its
// page with it. The pose gets one fresh page, which is a fresh renderer; a second death on the same pose fails it.
const CRASH_HINT = 'the renderer process died; on Linux check dmesg for "Memory cgroup out of memory" or "Killed process"';
let relaunches = 0;

/**
 * Shoot every pose of one build. Returns { name: [{ file, label, png }] } (one entry, or one per frame of a strip).
 * A pose an earlier run finished (job.done, --resume) is not shot again: its pictures come from job.have, and a group
 * whose poses are all done is not loaded.
 */
async function shootBuild(browser, job, build) {
  const shots = {};
  for (const group of build.groups) {
    const t0 = Date.now(), secs = () => ((Date.now() - t0) / 1000).toFixed(0);
    const problems = [];
    let g = null; // the open page; opened again after a renderer died
    // the page's problems so far go to shots.mjs before a pose is recorded as done, so a stopped run keeps them
    const flush = async () => { if (g && g.problems.length > (g.sent ?? 0)) { await send({ problems: g.problems.slice(g.sent ?? 0).map(p => `${build.label || 'page'}: ${p}`), fatal: build.fatal }); g.sent = g.problems.length; } };
    try {
      for (const pose of group.poses) {
        const key = `${build.label || 'shot'}/${pose.name}`;
        if (job.done.includes(key)) { shots[pose.name] = job.have[key] ?? []; continue; }
        for (let attempt = 1; ; attempt++) {
          try {
            g ??= await openGroup(browser, job, build, group, t0); // loading is inside: a renderer can die there too
            shots[pose.name] = await shootPose(g.page, job, build, pose, secs);
            // a strip's sheet without --compare, at once: the pose is then finished
            if (!job.compare && shots[pose.name].length > 1) await send({ file: `${pose.name}-strip.png`, png: await sheet(browser, shots[pose.name], 4) });
            await flush();
            await send({ done: key, frames: shots[pose.name].map(({ file, label }) => ({ file, label })) });
            break;
          } catch (e) {
            if (!(g ? g.crashed || /Target crashed/.test(e.message) : e.crashed)) throw e;
            if (g) { problems.push(...g.problems.slice(g.sent ?? 0)); await g.context.close().catch(() => {}); } else problems.push(...e.problems);
            g = null;
            if (attempt > 1) { problems.push(`${pose.name}: ${CRASH_HINT}, again on a fresh page: no picture`); break; }
            relaunches++;
            await log(`renderer relaunch ${relaunches}: ${build.label} ${pose.name} at ${secs()} s: ${CRASH_HINT}; shooting it again on a fresh page`);
          }
        }
      }
    } finally {
      if (g) { problems.push(...g.problems.slice(g.sent ?? 0)); await g.context.close(); }
    }
    if (problems.length) await send({ problems: problems.map(p => `${build.label || 'page'}: ${p}`), fatal: build.fatal });
  }
  return shots;
}

/**
 * Wait until a small WebGL page keeps its context for 2 s. Chrome on a Windows GPU loses every context about 0.3 s after
 * it starts. A campus page opened then can lose its context again while it compiles: its shaders fail to link, and after
 * a third loss the context does not come back.
 */
async function gpuSettled(browser) {
  await step('waiting for the GPU to keep a WebGL context');
  for (let n = 1; n <= 5; n++) {
    const page = await browser.newPage();
    const held = await page.evaluate(() => new Promise(done => {
      const c = document.createElement('canvas'), g = c.getContext('webgl2');
      if (!g) { done(false); return; }
      c.addEventListener('webglcontextlost', () => done(false));
      const draw = () => { g.clear(g.COLOR_BUFFER_BIT); requestAnimationFrame(draw); }; draw();
      setTimeout(() => done(true), 2000);
    }));
    await page.close();
    if (held) return;
  }
  await log('no WebGL context lasted 2 s in 5 tries: the pages may lose theirs');
}

/** On the GPU a page that loses its WebGL context ends this browser: it may never get it back, and what it timed is not to be trusted. shots.mjs starts another one. */
async function lostContext(browser, { browser: name = 'Chrome' }, where) {
  if (ending) return; ending = true;
  await send({ log: `LOST CONTEXT: ${where}: the graphics process of ${name} ${browser.version()} ended; what this browser timed does not count` }, true);
  await browser.close().catch(() => {}); process.exit(LOST);
}

async function main(job) {
  let browser = null, code = 0;
  try {
    // Windows: somebody may sit at that machine, and the browser inherits this. Frame times are taken at the usual priority
    if (process.platform === 'win32' && !job.builds?.some(b => b.groups.some(g => g.poses.some(p => p.frametime)))) setPriority(constants.priority.PRIORITY_BELOW_NORMAL);
    if (job.lend) { // shots.mjs --lend: a browser for a script on another machine. Playwright's `run-server` starts it with these options when the script connects, as only that way the browser reaches the script's local servers (exposeNetwork). It listens on this loopback, under a name that nobody else knows
      const path = `/${randomUUID()}`, server = spawn(process.execPath, ['-e', LOOPBACK, join(job.gpu.playwright, 'playwright-core', 'cli.js'), 'run-server', '--host', '127.0.0.1', '--port', String(job.lend), '--path', path, '--max-clients', '1', '--unsafe'], { stdio: ['ignore', 'pipe', 'inherit'] });
      server.stdout.once('data', () => send({ winPid: process.pid, winStart: Math.round(performance.timeOrigin), lend: { path, options: { ...optionsFor(job.gpu), headless: true } } }));
      await new Promise(done => { server.on('error', done); server.on('close', done); }); process.exit(1);
    }
    browser = await launch(job.gpu);
    await send({ chrome: chromePid(), winPid: process.platform === 'win32' ? process.pid : null, winStart: Math.round(performance.timeOrigin), version: browser.version() });
    if (job.gpu && !job.probe) { stalls = { browser, ms: job.stallMs }; await gpuSettled(browser); }
    const results = [];
    if (job.probe && job.gpu?.angle === 'vulkan') { // Linux: Chrome also starts where it cannot use the card, and draws in software
      const page = await browser.newPage(), name = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'), x = g?.getExtension('WEBGL_debug_renderer_info'); return x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; });
      if (!name || /SwiftShader|llvmpipe|lavapipe|software/i.test(name)) { await send({ problems: [`the graphics card does not draw: ${name || 'no WebGL'}`] }); code = 1; }
    }
    if (!job.probe) await timeBuilds(browser, job);
    for (const build of job.probe ? [] : job.builds) results.push(await shootBuild(browser, job, build));
    if (relaunches) await log(`renderer relaunches this run: ${relaunches}`);
    const [after, before] = results;
    for (const name of job.compare ? Object.keys(after) : []) {
      if (job.done.includes(`compare/${name}`)) continue;
      const frames = after[name], old = before[name] ?? [];
      if (!frames?.length) continue; // no after picture: already reported
      if (!old.length) { await send({ problems: [`${name}: no before picture, so no comparison`], fatal: true }); continue; }
      await step(`${name}: drawing the compare sheet`);
      // before on the left (or the top row of a strip), after on the right (or the bottom row)
      await send({ file: `${name}.compare.png`, png: await sheet(browser, [...old, ...frames], frames.length > 1 ? frames.length : 2) });
      await send({ done: `compare/${name}`, frames: [] });
    }
  } catch (e) {
    await send({ problems: [`shots-run: ${e.stack ?? e}`], fatal: true }); code = 1;
  } finally {
    await browser?.close().catch(() => {});
  }
  process.exit(code);
}
if (ipc) process.once('message', main); else lines.once('line', line => main(JSON.parse(line)));
