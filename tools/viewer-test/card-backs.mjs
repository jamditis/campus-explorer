// The backs of all cards (viewer/cards.json) at phone sizes, in the page's own view of a card (viewer/card-view.js) and without the 3D world: the whole text is in its
// frame, and one that is longer than that (a reader with large type) scrolls with the arrows and with a finger. smoke.mjs runs it on the built site.
//   node tools/viewer-test/card-backs.mjs [ROOT]     a folder with the viewer in it (default: the checkout)
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { launch, serve, still } from './lib.mjs';

const SIZES = [[390, 844], [360, 640]], LARGE = 24; // LARGE: px, a reader's own text size
const HTML = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="./style.css">
<script type="importmap">{"imports":{"three":"./vendor/three.module.js","three/addons/":"./vendor/addons/"}}</script></head><body><div id="viewer"><canvas></canvas></div></body></html>`;

/** Resolves with the number of cards, or throws. `base`: the address of the site, with its last slash. */
export async function cardBacks(browser, base) {
  let count = 0;
  for (const [width, height] of SIZES) {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: true, isMobile: true, serviceWorkers: 'block' }), page = await context.newPage(), faults = [];
    page.on('pageerror', e => faults.push(e.message));
    try {
      await page.route('**/card-backs.html*', r => r.fulfill({ contentType: 'text/html', body: HTML })); await page.goto(still(`${base}card-backs.html`));
      const show = (id, text = null) => page.evaluate(async ([id, text]) => { // a back as it lies in the hand: the hand itself (card-held.js) is not here
        document.documentElement.style.fontSize = text ? `${text}px` : ''; window.view.open({ card: window.all.find(c => c.id === id), day: '2026-12-28', pictures: {} }); window.view.turned();
        for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        const f = document.querySelector('.ticket-frame'); return { over: f.scrollHeight - f.clientHeight, type: parseFloat(getComputedStyle(f).fontSize) };
      }, [id, text]);
      const ids = await page.evaluate(async () => {
        const from = f => import(new URL(f, location).href), [{ createCardView }, { createCardType }, { parseCards }] = await Promise.all(['./viewer/card-view.js', './viewer/card-type.js', './viewer/cards-math.js'].map(from)), none = () => {};
        const view = createCardView({ canvas: document.querySelector('canvas'), on: none }, { open(o) { o.written.style.visibility = 'visible'; }, turn: none, place: none, lean: none, close: ({ then }) => then() });
        window.view = Object.assign(view, { turned: () => document.querySelector('.card-tools button').click() }); window.all = parseCards(await (await fetch('./viewer/cards.json')).json()).flatMap(s => s.cards);
        await new Promise((put, no) => { setTimeout(no, 60000, new Error('the type of the cards did not load')); createCardType({ held: () => false, put }).load(); }); await document.fonts.ready; return window.all.map(c => c.id);
      });
      count = ids.length; const long = [];
      for (const id of ids) { const { over, type } = await show(id); if (over > 1) long.push(`${id} by ${over} px at ${type} px type`); }
      assert.deepEqual(long, [], `cards whose back is longer than its frame at ${width} x ${height}`);
      const { over } = await show(ids[0], LARGE); assert.ok(over > 40, `with type of ${LARGE} px the back is longer than its frame (${over} px)`);
      const box = await page.locator('.card-place').boundingBox(), x = box.x + box.width / 2, y = box.y + box.height / 2, top = () => page.evaluate(() => document.querySelector('.ticket-frame').scrollTop);
      await page.evaluate(() => document.activeElement.blur()); await page.keyboard.press('ArrowDown'); assert.ok(await top() > 0, `ArrowDown does not scroll a long back at ${width} x ${height}`);
      await page.keyboard.press('Home'); assert.equal(await top(), 0, 'Home goes to its beginning');
      const cdp = await context.newCDPSession(page), finger = (type, at) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: at === undefined ? [] : [{ x, y: at }] });
      await finger('touchStart', y); for (let i = 1; i <= 12; i++) { await finger('touchMove', y - i * 10); await page.evaluate(() => new Promise(requestAnimationFrame)); } await finger('touchEnd');
      await page.waitForFunction(() => document.querySelector('.ticket-frame').scrollTop > 0, null, { timeout: 20000 }).catch(() => assert.fail(`a finger does not scroll a long back at ${width} x ${height}`));
      assert.deepEqual(faults, []);
    } finally { await context.close(); }
  }
  return count;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const server = await serve(process.argv[2] ? resolve(process.argv[2]) : resolve(import.meta.dirname, '../..')), browser = await launch();
  try { console.log(`${await cardBacks(browser, server.url)} card backs fit and scroll`); } finally { await browser.close(); server.close(); }
}
