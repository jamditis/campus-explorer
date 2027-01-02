// The first browser check after a release, in 5 minutes: both towns open on a phone and on a computer, and what a visitor does first works, without an error.
//   node tools/viewer-test/gate.mjs [--url URL]
// The computer begins in Montclair and travels to Bloomfield, the phone the other way round, both at the same time. Each place is drawn once on each;
// between, nothing is drawn (`drawNothing`), as a picture takes seconds in software. The other steps are in smoke.mjs.
import assert from 'node:assert/strict';
import { phoneBoxes } from './boxes.mjs';
import { comes, drawNothing, open, serve, shows, taps, viewTools } from './lib.mjs';

const args = process.argv.slice(2), at = args.indexOf('--url'), server = at < 0 ? await serve() : null, base = at < 0 ? server.url : args[at + 1];
const SUNDAY = '2026-12-20T12:00'; // on the trains' clock: no train passes
const WAIT_S = 60; // seconds in which the page answers (lib.mjs `comes`)
const views = {
  montclair: '#v=1&m=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0&w=clear',
  bloomfield: '#v=1&p=bloomfield&m=orbit&c=-34.7,90.4,6988.3&t=-60.5,48.4,7038.0&w=clear',
};

async function visit(name, { from, to, lite, size, card = null }) {
  const { browser, page, problems } = await open(`${base}?lite=${lite}&quality=low&trainclock=${SUNDAY}${views[from]}`, { ...size, minutes: 4 });
  const app = (fn, arg) => page.evaluate(fn, arg), wait = (what, ok, arg) => comes(page, WAIT_S, `${name}: ${what}`, ok, arg);
  const step = async (what, fn) => {
    const t = Date.now(); try { await fn(); } catch (e) { e.message = `${name}, ${what}: ${e.message}`; throw e; }
    assert.deepEqual(problems, [], `${name}, ${what}: the page reported problems`); console.log(`ok   ${name}: ${what} (${((Date.now() - t) / 1000).toFixed(1)} s)`);
  };
  const press = async id => { if (!await page.isVisible('#menu:not([hidden])')) await wait('the button of the menu takes no click', taps, '#menu-call'); await wait(`no ${id} in the menu`, taps, `#do-${id}`); };
  const there = place => { const a = window.__campus?.app; return !!a?.state.ready && (a.away ?? 'montclair') === place && !a.travelling && !a.covered && document.getElementById('load').hidden; };
  // a whole picture with the place in it, and the chip has finished it: a shader that does not compile is a console error
  const drawn = () => app(() => new Promise(done => {
    window.__still = false; const { app: a } = window.__campus, off = a.on('drawn', () => {
      off(); const g = a.renderer.getContext(), { triangles } = a.renderer.info.render; g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4));
      window.__still = true; done({ triangles, lost: g.isContextLost() });
    }); a.invalidate();
  }));
  const sees = async place => { const { triangles, lost } = await drawn(); assert.ok(!lost && triangles > 10000, `${place}: ${triangles} triangles in the picture`); };
  try {
    await step(`${from} opens`, async () => {
      await page.waitForFunction(there, from, { polling: 500 }); await app(viewTools); await app(drawNothing); await sees(from);
    });
    await step('the menu opens, and a page of it', async () => {
      await press('way'); await wait('the directions do not show', shows, '#menu-way'); await wait('no way back in the menu', taps, '#menu-back');
    });
    await step('the search flies to a place', async () => {
      const { q, x, z } = from === 'montclair' ? { q: 'kasser', x: -216, z: 30 } : { q: 'six points', ...await app(() => { const p = window.__campus.app.places.find(p => p.name === 'Six Points'); return { x: p.x, z: p.z }; }) };
      await page.click('#search'); await page.fill('#search', q); assert.ok(await app(() => !window.__campus.app.travelling && document.getElementById('ride-film').hidden), 'the search box starts a trip');
      await wait(`${q} is not found`, taps, '#search-results li');
      await wait('the view does not go there', ([x, z]) => { const t = window.__campus.controls.target; return Math.hypot(t.x - x, t.z - z) < 15 || window.__campus.app.state.mode === 'walk'; }, [x, z]);
    });
    const walks = async () => { await press('walk'); await wait('nobody walks', () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; }); };
    const touch = async () => page.touchscreen.tap(...await app(() => { for (let y = 300; y < 600; y += 20) if (document.elementFromPoint(300, y).id === 'canvas') return [300, y]; })); // on the view, beside a name
    const clear = place => step(`nothing that stands on the view in ${place} lies on another thing`, async () => {
      await touch(); await wait('a touch does not bring the touch controls', shows, '.touch-jump');
      const { faults, seen } = await phoneBoxes(page); assert.deepEqual(faults, []); assert.equal(seen.length, 9, `only ${seen} came out`);
    });
    if (size.touch) await step('the stick shows itself to a walker who waits, and goes at a touch', async () => {
      await walks(); await wait('the hint of the stick does not come', shows, '.touch-hint');
      assert.equal(await app(() => { const b = document.querySelector('.touch-hint').getBoundingClientRect(); return document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2).id; }), 'canvas', 'the hint takes touches');
      await touch(); await wait('the hint does not go', () => !document.querySelector('.touch-hint'));
    });
    await step('a walker stands on the ground and moves', async () => {
      await walks();
      const a = await app(() => { document.activeElement?.blur?.(); return window.__campus.app.player.position.toArray(); });
      await page.keyboard.down('KeyW');
      await wait('the walker does not move', ([x, z]) => { const p = window.__campus.app.player.position; return Math.hypot(p.x - x, p.z - z) > 0.5; }, [a[0], a[2]]).finally(() => page.keyboard.up('KeyW'));
      const off = await app(() => { const { world, player: { position: p } } = window.__campus.app; return p.y - world.groundAt(p.x, p.z, p.y + 1); }); assert.ok(Math.abs(off) < 0.5, `${off} m over the ground`);
    });
    await step('the N of the small map turns the view north', async () => {
      await app(() => { const { player } = window.__campus.app; player.yaw += 2; player.refresh(); window.__campus.app.invalidate(); }); await wait('no N to press', taps, '.hud-map-north');
      await wait('the view does not turn', () => Math.cos(window.__campus.app.heading() * Math.PI / 180) > 0.999);
    });
    if (size.touch) await clear(from);
    if (card) await step('a card is found, read and put away', async () => {
      await app(async room => { // before the bench it lies on, looking at it
        const { app: a, THREE } = window.__campus, { rooms } = await (await fetch('./viewer/smallrooms.json')).json(), { card: { at: [x, y, z], up } } = rooms.find(r => r.id === room);
        await a.setMode('walk', { at: new THREE.Vector3(x - up[0] * 1.2, y, z - up[2] * 1.2) }); const p = a.player; p.faceToward(x, z); p.pitch = -Math.atan2(p.position.y + 1.6 - y, Math.hypot(x - p.position.x, z - p.position.z)); a.invalidate();
      }, card);
      await wait('the card offers nothing', taps, '#card-near'); await wait('no card in the hand', () => document.body.classList.contains('holding'));
      await page.keyboard.press('Escape'); await wait('the card stays in the hand', () => !document.body.classList.contains('holding'));
    });
    await step(`the trip to ${to}`, async () => {
      await press(to); page.click('.ride-skip', { timeout: 0 }).catch(() => {}); // "Skip" shows only when the place is ready before the last shot has ended
      await page.waitForFunction(there, to, { polling: 250 }); await sees(to);
    });
    if (size.touch) { await walks(); await clear(to); }
  } finally { await browser.close(); }
}

let failed = false;
for (const { reason } of await Promise.allSettled([
  visit('computer', { from: 'montclair', to: 'bloomfield', lite: 0, size: { width: 1280, height: 800 }, card: 'montclair_plaza_table' }),
  visit('phone', { from: 'bloomfield', to: 'montclair', lite: 1, size: { width: 390, height: 844, touch: true } }),
])) if (reason) { failed = true; console.error(`FAIL ${reason.stack}`); }
server?.close(); process.exit(failed ? 1 : 0);
