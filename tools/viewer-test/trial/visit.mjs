// node visit.mjs VERSION BASE OUT SIZE [SCENES]: one visit, scene after scene, with a picture at each step and the state beside it. SIZE: wide or phone. BASE: the folder of a built site, or an address. VERSION base: the page with the panel of January 1, 2027; any other name: the page with the menu
import { launch, serve } from '../lib.mjs'; import { mkdirSync, appendFileSync, existsSync, writeFileSync } from 'node:fs'; import { execFileSync } from 'node:child_process';
const [version, where, out, size, only] = process.argv.slice(2), phone = size === 'phone', old = version === 'base';
mkdirSync(out, { recursive: true }); const site = existsSync(where) ? await serve(where) : null, base = site?.url ?? where;
const say = (...a) => { const l = [`${version}/${size}`, ...a].join(' '); console.log(l); appendFileSync(`${out}/log.txt`, l + '\n'); };
const NIGHT = '2027-01-01T21:00', DAY = '2027-01-01T13:30', CAMPUS = [-203, null, 92, -150, 95];
const browser = await launch();
let page, ctx, scene, bad;
const near = s => s.replace(/https?:\/\/127[^/]*\//g, '/').slice(0, 220);
async function fresh(url, { clock = null, wait = true } = {}) {
  await ctx?.close(); ctx = await browser.newContext({ ...(phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } }), serviceWorkers: 'block' });
  page = await ctx.newPage(); page.setDefaultTimeout(60000); bad = [];
  page.on('pageerror', e => { bad.push(e.message); say(scene, 'PAGE ERROR', near(e.message)); }); page.on('console', m => m.type() === 'error' && say(scene, 'console error', near(m.text()))); page.on('response', r => r.status() >= 400 && say(scene, 'HTTP', r.status(), near(r.url())));
  await page.route('https://*.workers.dev/**', r => r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{}' }));
  if (clock) await page.addInitScript(at => { const D = Date, gone = Date.parse(at) - D.now(); globalThis.Date = class extends D { constructor(...a) { super(...(a.length ? a : [D.now() + gone])); } static now() { return D.now() + gone; } }; }, clock);
  await page.goto(base + url, { waitUntil: 'commit' });
  if (wait) { await page.waitForFunction(() => { const a = window.__campus?.app; return a?.state?.ready && !a.covered && !a.travelling; }, null, { polling: 250, timeout: 150000 }); await page.waitForTimeout(1500); }
}
const state = () => page.evaluate(() => { const c = window.__campus, a = c?.app, see = id => { const e = document.getElementById(id); return e?.checkVisibility?.({ opacityProperty: true }) ? e.textContent.replace(/\s+/g, ' ').trim().slice(0, 90) : null; }; return { mode: a?.state?.mode, place: a ? a.away ?? 'montclair' : null, covered: a?.covered, trip: a?.travelling, load: see('load-text'), toast: see('toast'), at: a && [a.camera.position.x, a.camera.position.y, a.camera.position.z].map(v => +v.toFixed(1)) }; }).catch(e => ({ error: e.message.slice(0, 80) }));
let n = 0; async function pic(name) { const f = `${scene}-${String(++n).padStart(2, '0')}-${name}.jpg`; await page.screenshot({ path: `${out}/${f}`, type: 'jpeg', quality: 88, timeout: 60000 }).catch(e => say(scene, 'NO PICTURE', e.message.split('\n')[0])); say(f, JSON.stringify(await state())); }
/** Pictures at these seconds from now, and one when the page is at rest (`until`). */
async function row(name, secs, until) { const t0 = Date.now(); for (const s of secs) { const left = s * 1000 - (Date.now() - t0); if (left > 0) await page.waitForTimeout(left); await pic(`${name}-${s}s`); if (until && await page.evaluate(until).catch(() => false)) break; }
  if (until) { const ok = await page.waitForFunction(until, null, { polling: 250, timeout: 120000 }).then(() => true, () => false); say(scene, name, ok ? `there after ${((Date.now() - t0) / 1000).toFixed(1)} s` : 'NOT THERE after 120 s more'); await page.waitForTimeout(2500); await pic(`${name}-end`); } }
const tap = async sel => { const l = page.locator(sel).first(); if (!await l.isVisible()) { say(scene, 'NOT THERE', sel); await pic('not-there'); return false; } await (phone ? l.tap({ timeout: 15000 }) : l.click({ timeout: 15000 })).catch(async e => { say(scene, 'CANNOT PRESS', sel, e.message.split('\n')[0]); await pic('cannot-press'); }); return true; };
const openMenu = async () => { if (old) { if (await page.locator('#panel').isHidden()) await tap('#panel-toggle'); } else if (await page.locator('#menu-main').isHidden() || await page.evaluate(() => document.getElementById('menu').inert)) await tap('#menu-call'); await page.waitForTimeout(900); };
const control = { bloomfield: old ? '#campus-bloomfield' : '#do-bloomfield', montclair: old ? '#campus-montclair' : '#do-montclair', fly: old ? '#fly' : '#do-fly', walk: old ? '#walk' : '#do-walk', orbit: old ? '#orbit' : '#do-orbit' };
const stand = (x, y, z, tx, tz, look = 0) => page.evaluate(async ([x, y, z, tx, tz, look]) => { const { app } = window.__campus; await app.setMode('walk', { at: { x, y, z } }); await new Promise(d => setTimeout(d, 300)); app.player.faceToward(tx, tz); app.player.pitch = look; app.player.refresh?.(); }, [x, y, z, tx, tz, look]);
const settled = () => { const a = window.__campus?.app; return !!a && !a.covered && !a.travelling && !a.gliding; }, inTown = () => { const a = window.__campus.app; return a.away === 'bloomfield' && !a.travelling && !a.covered; }, onCampus = () => { const a = window.__campus.app; return !a.away && !a.travelling && !a.covered; }, on = () => window.__campus?.app?.state?.mode === 'walk' && !window.__campus.app.travelling && !window.__campus.app.covered;
const campus = time => `?welcome=0#v=1&m=walk&c=-203.0,140.0,92.0&t=-150.0,140.0,95.0&d=${time}&w=clear`, town = time => `?welcome=0#v=1&p=bloomfield&m=orbit&c=2.0,90.0,7345.0&t=-10.0,45.0,7245.0&d=${time}&w=clear`;

/** What the page draws from now until `stop()`, as out/NAME.mp4 with the true times. */
async function film(name) {
  const cdp = await ctx.newCDPSession(page), got = [], dir = `${out}/${name}-frames`; mkdirSync(dir, { recursive: true });
  cdp.on('Page.screencastFrame', f => { got.push([f.metadata.timestamp, `${String(got.length).padStart(5, '0')}.jpg`]); writeFileSync(`${dir}/${got.at(-1)[1]}`, Buffer.from(f.data, 'base64')); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 80, maxWidth: phone ? 390 : 1280, maxHeight: phone ? 844 : 720 });
  return async () => { await cdp.send('Page.stopScreencast').catch(() => {}); if (got.length < 2) return say(name, 'NO FILM');
    const gaps = got.slice(1).map((g, i) => g[0] - got[i][0]); writeFileSync(`${dir}/list.txt`, got.map((g, i) => `file '${g[1]}'\nduration ${(gaps[i] ?? 0.5).toFixed(3)}`).join('\n'));
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', `${dir}/list.txt`, '-vf', 'fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', `${out}/${name}.mp4`]);
    const long = gaps.map((g, i) => [+(got[i][0] - got[0][0]).toFixed(1), +g.toFixed(2)]).sort((a, b) => b[1] - a[1]).slice(0, 5); say(name, `${got.length} pictures in ${(got.at(-1)[0] - got[0][0]).toFixed(1)} s; longest stands [at s, for s]`, JSON.stringify(long)); };
}
/** One film of `go` until the page is at rest, and a picture there. */
async function filmed(name, go, until, after = 4000) { const end = await film(`${scene}-${name}`), t0 = Date.now(); await go(); await page.waitForTimeout(600); const ok = await page.waitForFunction(until, null, { polling: 250, timeout: 110000 }).then(() => true, () => false); say(scene, name, ok ? `there after ${((Date.now() - t0) / 1000).toFixed(1)} s` : 'NOT THERE after 110 s'); await page.waitForTimeout(after); await end(); await pic(`${name}-end`); }

const SCENES = {
  async filmwalk() { await fresh('', { wait: false }); await page.waitForTimeout(2500); await filmed('start-montclair', () => tap('#welcome-walk'), on); await filmed('menu-to-bloomfield', async () => { await openMenu(); await tap(control.bloomfield); }, inTown); await filmed('menu-to-montclair', async () => { await openMenu(); await tap(control.montclair); }, onCampus); },
  async filmtown() { await fresh('', { wait: false }); await page.waitForTimeout(2500); await filmed('start-bloomfield', () => tap('#welcome-bloomfield'), inTown); },
  async filmnight() { await fresh('', { clock: '2027-01-02T04:30:00Z', wait: false }); await page.waitForTimeout(2500); await filmed('start-montclair', () => tap('#welcome-walk'), on); await filmed('menu-to-bloomfield', async () => { await openMenu(); await tap(control.bloomfield); }, inTown); },
  async first() { await fresh('', { wait: false }); await row('load', [0.4, 1.5, 4, 8, 14]); await row('rest', [20]); },
  async firstnight() { await fresh('', { clock: '2027-01-02T04:30:00Z', wait: false }); await row('load', [1, 5, 14]); if (await page.locator('#welcome-day').isVisible()) { await tap('#welcome-day'); await row('byday', [1, 4]); } },
  async startwalk() { await fresh('', { wait: false }); await page.waitForTimeout(3000); await tap('#welcome-walk'); await row('walk', [1, 4, 8, 14], on); },
  async starttown() { await fresh('', { wait: false }); await page.waitForTimeout(3000); await tap('#welcome-bloomfield'); await row('town', [1, 4, 8, 14, 22, 30], inTown); },
  async startfind() { await fresh('', { wait: false }); await page.waitForTimeout(3000); if (old) await tap('#welcome-find'); else await tap('#search'); await row('find', [1, 5]); await page.keyboard.type('life hall', { delay: 90 }); await row('typed', [1.5]); await page.keyboard.press('Enter'); await row('gone', [2, 8, 16], settled); },
  async search() { await fresh(campus(DAY)); for (const q of ['library', 'ccom 2007', 'broad street']) { await tap('#search'); await page.fill('#search', ''); await page.keyboard.type(q, { delay: 80 }); await page.waitForTimeout(1200); await pic(`typed-${q.replace(/ /g, '_')}`); } await page.fill('#search', ''); await page.keyboard.type('library', { delay: 80 }); await page.waitForTimeout(1000); await page.keyboard.press('Enter'); await row('library', [1.5, 5], settled); },
  async tripwalk() { await fresh(campus(DAY)); await stand(...CAMPUS); await openMenu(); await pic('menu'); await tap(control.bloomfield); await row('to-town', [1, 3, 6, 10, 15, 20, 26, 32, 40, 50], inTown);
    await openMenu(); await pic('menu-town'); await tap(control.montclair); await row('to-campus', [1, 3, 6, 10, 15, 20, 26, 32, 40, 50], onCampus); },
  async triproom() { await fresh(campus(NIGHT)); await stand(4.05, 141.8, 6.64, 6.95, 7.42); await page.waitForTimeout(2500); await pic('room'); await openMenu(); await tap(control.bloomfield); await row('to-town', [1, 3, 6, 10, 15, 20, 26, 32, 40, 50], inTown);
    await stand(2, null, 7245, -10, 7330); await page.waitForTimeout(3000); await pic('street'); await openMenu(); await tap(control.montclair); await row('to-campus', [1, 3, 6, 10, 15, 20, 26, 32, 40, 50], onCampus); },
  async trains() { await fresh(campus(DAY)); await openMenu(); if (!old) await tap('#do-trains'); await page.waitForTimeout(1500); await pic('list'); if (await tap('#trains-watch button')) await row('watch', [1, 4, 9, 16, 24]); },
  async quality() { await fresh(campus(DAY)); await stand(...CAMPUS); for (const q of ['low', 'medium', 'high']) { await page.evaluate(q => { const s = document.getElementById('quality'); s.value = q; s.dispatchEvent(new Event('change', { bubbles: true })); }, q); await page.waitForTimeout(5000); await pic(q); }
    await openMenu(); if (old) await page.evaluate(() => { document.getElementById('more').open = true; document.getElementById('quality').scrollIntoView(); }); else await tap('#do-info'); await page.waitForTimeout(900); await pic('control'); },
  async fly() { await fresh(campus(DAY)); await stand(...CAMPUS); await openMenu(); await tap(control.fly); await row('up', [1, 3]); await page.evaluate(() => document.getElementById('canvas').focus()); await page.keyboard.down('Space'); await page.waitForTimeout(1500); await page.keyboard.up('Space'); await pic('risen'); await page.keyboard.down('KeyW'); await page.waitForTimeout(3000); await pic('flying'); await page.keyboard.up('KeyW'); await openMenu(); await tap(control.walk); await row('land', [0.8, 2, 4], on); },
  async foot(time = DAY, tag = 'day') {
    await fresh(campus(time)); const at = async (name, a, ms = 3500) => { await stand(...a).catch(e => say(scene, name, e.message.split('\n')[0])); await page.waitForTimeout(ms); await pic(`${tag}-${name}`); };
    await at('street', CAMPUS, 6000); await at('crossing', [-415, null, 232.5, -447, 224.5], 6000); await at('pbs', [-15.6, 137.53, 3.2, -17.5, 11.15, -0.05], 4500); await at('corridor', [4.05, 141.8, 6.64, 2.5, 13], 3500);
    await page.evaluate(() => { const { app } = window.__campus; app.wear?.('hawk'); app.setView('third'); }).catch(e => say(scene, e.message)); await page.waitForTimeout(3500); await pic(`${tag}-corridor-hawk`); await at('plaza-hawk', CAMPUS, 4000);
    await fresh(town(time)); await at('broad', [2, null, 7245, -10, 7330], 9000); await at('shops', [-60, null, 7330, -95, 7330], 5000); await at('house', [-158, null, 7124, -134, 7141, 0.08], 6000); await at('house-brick', [-146, null, 7152, -130, 7158], 4000);
    await page.evaluate(() => window.__campus.app.setView('first')).catch(() => {}); await at('broad-south', [-6, null, 7362, -6, 7270], 4000); },
  async footnight() { await SCENES.foot(NIGHT, 'night'); },
};
try { for (const s of only ? only.split(',') : Object.keys(SCENES)) { scene = s; n = 0; const t = Date.now(); try { await SCENES[s](); } catch (e) { say(s, 'BROKEN OFF', e.message.split('\n')[0]); await pic('broken').catch(() => {}); } say(s, 'done', Math.round((Date.now() - t) / 1000), 's'); } } finally { await browser.close(); site?.close(); }
