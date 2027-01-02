// One visitor's phone: reads JSON lines {n, cmd, args} on stdin, moves a finger on a 390x844 page, answers with a JSON line and the picture.
import { createInterface } from 'node:readline';
import { launch } from '../../viewer-test/lib.mjs';
const gpu = process.env.VISIT_GPU ? JSON.parse(process.env.VISIT_GPU) : process.argv[2] ? JSON.parse(Buffer.from(process.argv[2], 'base64').toString()) : undefined;
const out = m => new Promise(d => process.stdout.write(`${JSON.stringify(m)}\n`, d));
const browser = await launch(gpu);
const desk = process.env.VISIT_DESK === '1', over = process.env.VISIT_OVER ? JSON.parse((await import('node:fs')).readFileSync(process.env.VISIT_OVER, 'utf8')) : null;
const ctx = await browser.newContext(desk ? { viewport: { width: 1280, height: 800 }, serviceWorkers: over ? 'block' : 'allow' } : { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, serviceWorkers: over ? 'block' : 'allow' });
if (over) await ctx.route(u => u.hostname === 'redhawk.world', r => { // a branch over the live page: its files by their plain name or by the name with a hash
  const path = decodeURIComponent(new URL(r.request().url()).pathname).slice(1).replace(/\.[0-9a-f]{12}(\.\w+)$/, '$1') || 'index.html', f = over[path]; if (!f) return r.continue();
  return r.fulfill({ contentType: path.endsWith('.html') ? 'text/html' : path.endsWith('.css') ? 'text/css' : path.endsWith('.json') ? 'application/json' : 'text/javascript', body: Buffer.from(f, 'base64') });
});
if (desk) await ctx.addInitScript(() => { Element.prototype.requestPointerLock = undefined; }); // a drag turns the view, and the pointer stays free for the buttons
const p = await ctx.newPage(), cdp = await ctx.newCDPSession(p), errors = []; p.on('pageerror', e => errors.push(e.message)); p.setDefaultTimeout(30000);
const wait = ms => p.waitForTimeout(ms);
// a film strip: what the screen showed since the last gesture, a picture every 0.4 s for 20 s after a press, then one every 3 s
const film = process.env.VISIT_FILM === '1'; let frames = [], since = Date.now(), lastT = -1e9;
if (film) {
  cdp.on('Page.screencastFrame', ({ data, sessionId }) => { cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {}); const t = Date.now() - since; if (t - lastT >= (t < 20000 ? 390 : 3000)) { lastT = t; frames.push({ t, data }); } });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 70, ...(desk ? { maxWidth: 960, maxHeight: 600 } : { maxWidth: 390, maxHeight: 844 }) });
}
const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
const move = async (from, to, steps, ms) => { await touch('touchStart', from); for (let i = 1; i <= steps; i++) { await touch('touchMove', from.map(([x, y], k) => [x + (to[k][0] - x) * i / steps, y + (to[k][1] - y) * i / steps])); await wait(16); } await wait(ms); await touch('touchEnd', []); };
const state = () => p.evaluate(() => {
  const a = window.__campus?.app, q = a?.player?.position, seen = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 4;
  return { quality: document.getElementById('quality')?.value, toggled: [...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(e => e.id || e.textContent.trim().slice(0, 20)), sky: a?.sky && { at: a.sky.date ?? a.sky.time, weather: a.sky.weather }, mode: a?.state?.mode, place: a?.away ?? 'montclair', at: q && [q.x, q.y, q.z].map(v => Math.round(v)), dialogs: [...document.querySelectorAll('dialog[open]')].map(d => d.id), focus: document.activeElement?.id || document.activeElement?.tagName, typed: [...document.querySelectorAll('input')].filter(e => e.value && e.type !== 'range' && e.type !== 'checkbox').map(e => `${e.id}=${e.value}`), url: location.search + location.hash, menu: document.getElementById('menu-call')?.getAttribute('aria-expanded'), toast: document.getElementById('toast')?.textContent,
    buttons: [...document.querySelectorAll('button,a,input')].filter(seen).filter(e => { const r = e.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; }).map(e => e.id || e.textContent.trim().slice(0, 30)).slice(0, 40) };
}).catch(e => ({ state: e.message.slice(0, 80) }));
let middle = null;
const does = {
  open: async ([link = '']) => { await p.goto(`https://redhawk.world/${link}`, { waitUntil: 'domcontentloaded' }); await wait(2500); },
  look: async () => {},
  tap: async ([x, y]) => { const hit = await p.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y), b = e?.closest('button,a,input,summary,[role=option]'); return b ? `control ${b.id || b.textContent.trim().slice(0, 40)}` : `no control: ${e?.tagName}#${e?.id}`; }, [x, y]); await (desk ? p.mouse.click(x, y) : p.touchscreen.tap(x, y)); await wait(1500); return hit; },
  drag: async ([a, b, c, d]) => { if (desk) { await p.mouse.move(a, b); await p.mouse.down(); await p.mouse.move(c, d, { steps: 14 }); await p.mouse.up(); } else await move([[a, b]], [[c, d]], 14, 60); await wait(700); },
  hold: async ([a, b, c, d, s = 2]) => { await move([[a, b]], [[c, d]], 8, Math.min(s, 10) * 1000); await wait(500); },
  pinch: async ([w]) => { const near = [[170, 420], [220, 420]], far = [[70, 420], [320, 420]]; await move(...(w === 'out' ? [near, far] : [far, near]), 14, 60); await wait(900); },
  type: async a => { await p.keyboard.type(a.join(' ')); await wait(1200); },
  key: async ([k, times = 1]) => { for (let i = 0; i < Math.min(times, 48); i++) await p.keyboard.press(String(k)); await wait(900); },
  walk: async ([s = 2, ...keys]) => { const ks = keys.length ? keys : ['w']; for (const k of ks) await p.keyboard.down(k); await wait(Math.min(s, 12) * 1000); for (const k of ks) await p.keyboard.up(k); await wait(700); },
  quality: async ([v]) => { await p.selectOption('#quality', String(v)); await wait(3000); },
  enter: async () => { await p.keyboard.press('Enter'); await wait(1500); },
  back: async () => { await p.goBack().catch(() => {}); await wait(1500); },
  wait: async ([s = 2]) => { const half = Math.min(s, 20) * 500; await wait(half); if (half >= 1500) middle = await p.screenshot({ type: 'jpeg', quality: 78, scale: 'css' }).catch(() => null); await wait(half); },
};
await out({ ready: browser.version() });
for await (const line of createInterface({ input: process.stdin })) {
  if (!line.trim()) continue; const { n, cmd, args = [] } = JSON.parse(line); let hit, problem; middle = null; if (!['wait', 'look'].includes(cmd)) { frames = []; since = Date.now(); lastT = -1e9; } // a wait goes on with the strip of the press before it: nothing is lost while the visitor thinks
  if (cmd === 'end') break;
  try { hit = await does[cmd](args); } catch (e) { problem = e.message.split('\n')[0]; }
  // the address follows the walker a moment later: the link must be of this picture
  await p.waitForFunction(() => { const a = window.__campus?.app, q = a?.player?.position, c = /[#&]c=([^&]+)/.exec(location.hash)?.[1].split(',').map(Number); return a?.state?.mode !== 'walk' || !q || !c || Math.hypot(c[0] - q.x, c[2] - q.z) < 0.6; }, null, { timeout: 4000, polling: 100 }).catch(() => {});
  const shot = await p.screenshot({ type: 'jpeg', quality: 85, scale: process.env.VISIT_BIG ? 'device' : 'css' }).catch(e => { problem ??= e.message.split('\n')[0]; return null; });
  await out({ n, hit, problem, state: await state(), errors: errors.splice(0), shot: shot?.toString('base64'), middle: film ? undefined : middle?.toString('base64'), frames: film ? frames.splice(0) : undefined });
}
await browser.close(); process.exit(0);
