// One whole trip to each town, without "Skip", as a visitor on foot makes it: the train leaves, runs, stops, and its doors open on a platform.
//   node tools/viewer-test/trip.mjs [--url URL]
// It reads where the doors open and where the visitor looks from the log of the trip (`app.tripLog`) and holds them to trip-rule.mjs. It looks at no
// picture, so nothing of the page is drawn (`drawNothing`).
import { comes, drawNothing, open, serve, taps, viewTools } from './lib.mjs';
import { tripFaults } from './trip-rule.mjs';
import { PLATFORMS } from '../../viewer/platforms.js';

const args = process.argv.slice(2), at = args.indexOf('--url'), server = at < 0 ? await serve() : null, base = at < 0 ? server.url : args[at + 1];
const WAIT_S = 60, TRIP_S = 180; // seconds in which the page answers (lib.mjs `comes`)
const places = Object.fromEntries(Object.entries(PLATFORMS).map(([town, p]) => [town, p.at]));
const { browser, page, problems } = await open(`${base}?lite=0&quality=low&trainclock=2026-12-20T12:00`, { minutes: 10 }); // on the trains' clock: no train passes
const app = (fn, arg) => page.evaluate(fn, arg), wait = (what, ok, arg, s = WAIT_S) => comes(page, s, what, ok, arg);
const press = async id => { if (!await page.isVisible('#menu:not([hidden])')) await wait('the button of the menu takes no click', taps, '#menu-call'); await wait(`no ${id} in the menu`, taps, `#do-${id}`); };
let failed = false;
try {
  await page.waitForFunction(() => window.__campus?.app.state.ready && document.getElementById('load').hidden, null, { polling: 500 });
  await app(viewTools); await app(drawNothing);
  await press('walk'); await wait('nobody walks', () => { const { state, player } = window.__campus.app; return state.mode === 'walk' && player.placed && !player.busy; });
  for (const to of ['bloomfield', 'montclair']) {
    const from = await app(() => window.__campus.app.tripLog.length); await press(to);
    await wait(`the trip to ${to} does not end`, ([to, from]) => { const { app: a } = window.__campus; return a.tripLog.length > from && !a.travelling && (a.away ?? 'montclair') === to && !a.covered; }, [to, from], TRIP_S);
    const { log, routes, mode, off } = await app(from => {
      const { app: a } = window.__campus, p = a.player.position;
      return { log: a.tripLog.slice(from), routes: Object.values(a.trains.tracks.routes).map(r => ({ points: [...r.points] })), mode: a.state.mode, off: p.y - a.world.groundAt(p.x, p.z, p.y + 1) };
    }, from);
    for (const { ms, phase, place, doors, eye, look } of log) console.log(`     ${(ms / 1000).toFixed(1).padStart(6)} s ${phase ?? 'over'} ${place ?? ''}${doors ? ` eye ${eye.map(n => n.toFixed(1)).join(' ')} look ${look.map(n => n.toFixed(2)).join(' ')}` : ''}`);
    const faults = tripFaults({ log, to, places, routes });
    if (mode !== 'walk') faults.push(`the visitor does not walk at the end (${mode})`); else if (!(Math.abs(off) < 0.5)) faults.push(`the visitor stands ${off.toFixed(1)} m over the ground at the end`);
    faults.push(...problems.splice(0).map(p => `the page reported: ${p}`));
    if (faults.length) { failed = true; console.error(`FAIL the trip to ${to}:\n     ${faults.join('\n     ')}`); } else console.log(`ok   the trip to ${to}: the doors open at the platform`);
  }
} catch (e) { failed = true; console.error(`FAIL ${e.stack}`); } finally { await browser.close(); server?.close(); }
process.exit(failed ? 1 : 0);
