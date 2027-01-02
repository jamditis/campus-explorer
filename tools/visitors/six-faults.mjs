// node six.mjs OVER.json OUT: the faults of the six visitors on a computer and a phone: the position line, a second search, the names before Sacred Heart Church
import { readFileSync, mkdirSync } from 'node:fs';
import { launch } from '../viewer-test/lib.mjs';
const [overFile, out] = process.argv.slice(2), over = JSON.parse(readFileSync(overFile, 'utf8')); mkdirSync(out, { recursive: true });
const browser = await launch(), T = Date.now();
async function run(name, opts) {
  const ctx = await browser.newContext({ ...opts, serviceWorkers: 'block' }), say = (...a) => console.log(name, `${((Date.now() - T) / 1000).toFixed(0)}s`, ...a);
  await ctx.addInitScript(() => { Element.prototype.requestPointerLock = undefined; });
  await ctx.route(u => u.hostname === 'redhawk.world', r => { const path = decodeURIComponent(new URL(r.request().url()).pathname).slice(1).replace(/\.[0-9a-f]{12}(\.\w+)$/, '$1') || 'index.html', f = over[path]; if (!f) return r.continue();
    return r.fulfill({ contentType: path.endsWith('.html') ? 'text/html' : path.endsWith('.css') ? 'text/css' : path.endsWith('.json') ? 'application/json' : 'text/javascript', body: Buffer.from(f, 'base64') }); });
  const p = await ctx.newPage(); p.setDefaultTimeout(30000); p.on('pageerror', e => say('PAGE ERROR', e.message)); p.on('response', r => { if (r.status() >= 400) say(r.status(), r.url().slice(0, 120)); });
  const pic = async t => { await p.screenshot({ path: `${out}/${name}-${t}.jpg`, type: 'jpeg', quality: 85 }); };
  const piled = () => p.evaluate(() => { const b = [...document.querySelectorAll('.lbl.lbl-shown')].map(e => [e.querySelector('.lbl-text').textContent, e.querySelector('.lbl-text').getBoundingClientRect(), getComputedStyle(e).opacity, e.offsetHeight]), o = []; b.forEach(([a, r, oa, ha], i) => b.slice(i + 1).forEach(([c, q, oc, hc]) => { if (r.left < q.right && q.left < r.right && r.top < q.bottom && q.top < r.bottom) o.push(`${a} (${oa}, ${ha}) / ${c} (${oc}, ${hc})`); })); return { shown: b.length, piled: o }; });
  try {
    await p.goto('https://redhawk.world/#v=1&p=bloomfield&m=walk&c=-14.4,43.4,7121.3&t=-34.1,43.4,7118.0&l=1'); await p.waitForFunction(() => window.__campus?.app.state.mode === 'walk' && window.__campus.app.player.placed, null, { timeout: 90000 }); await p.waitForTimeout(6000);
    const touch = opts.hasTouch, w = opts.viewport.width;
    if (touch) { const cdp = await ctx.newCDPSession(p); await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: w - 20, y: 400 }] }); for (let i = 1; i <= 30; i++) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: w - 20 - i * 11, y: 400 }] }); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); }
    else { await p.mouse.move(30, 400); await p.mouse.down(); await p.mouse.move(1260, 400, { steps: 14 }); await p.mouse.up(); }
    for (const t of [100, 400, 900, 2500, 6000]) { await p.waitForTimeout(t === 100 ? 100 : t / 2); say('names', JSON.stringify(await piled())); if (t === 900 || t === 6000) await pic(`names-${t}`); }
    await pic('first');
    const box = p.locator('#search'); const reach = async () => { if (!await box.isVisible()) { if (await p.locator('#menu-call').count()) await p.locator('#menu-call').click(); else await p.touchscreen.tap(33, 33); await p.waitForTimeout(600); } }; await reach();
    const go = async words => { const r = await box.boundingBox(); if (touch) await p.touchscreen.tap(r.x + 60, r.y + r.height / 2); else await p.mouse.click(r.x + 60, r.y + r.height / 2); await p.waitForTimeout(300); await p.keyboard.type(words); await p.waitForTimeout(1500); };
    await go('sacred heart'); await p.keyboard.press('Enter'); await p.waitForTimeout(2500); say('after first', await box.inputValue()); await pic('search-1');
    await reach();
    await go('library'); say('second search', await box.inputValue()); await pic('search-2'); await p.keyboard.press('Escape');
    await p.evaluate(() => { document.activeElement?.blur?.(); }); await p.keyboard.press('i'); await p.waitForTimeout(700);
    say('position', JSON.stringify(await p.evaluate(() => { const r = document.querySelector('.hud-readout'); if (!r) return 'none'; const c = r.closest('section,.card,dialog,#info,#panel') ?? r.parentElement, b = c.getBoundingClientRect(); return { text: r.textContent, box: c.id, right: b.right, spans: [...r.children].map(s => Math.round(s.getBoundingClientRect().right)) }; }))); await pic('about');
  } catch (e) { say('STOPPED', e.message.split('\n')[0]); await pic('stopped').catch(() => {}); }
  await ctx.close();
}
await Promise.all([run('desk', { viewport: { width: 1280, height: 800 } }), run('phone', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })]); await browser.close(); process.exit(0);
