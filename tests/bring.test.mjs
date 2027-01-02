// What one failed download costs: viewer/fetching.js asks again, and each load of the viewer says who does.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { bring, bringOr, due, fetchJson, retryWait, TRIES } from '../viewer/fetching.js';

console.warn = () => {};
const lost = status => Object.assign(new Error('lost'), { status }), tick = () => new Promise(r => setImmediate(r));
/** A page with a clock of its own: `pass(ms)`, and `tell(type)` for the events of the window and the document. */
function page(t) {
  t.mock.timers.enable({ apis: ['setTimeout'] }); const on = new EventTarget(), was = ['addEventListener', 'removeEventListener', 'document'].map(k => [k, globalThis[k]]);
  globalThis.addEventListener = (...a) => on.addEventListener(...a); globalThis.removeEventListener = (...a) => on.removeEventListener(...a);
  const doc = globalThis.document = Object.assign(new EventTarget(), { visibilityState: 'visible' }); t.after(() => { for (const [k, v] of was) if (v === undefined) delete globalThis[k]; else globalThis[k] = v; });
  return { doc, async pass(ms) { t.mock.timers.tick(ms); await tick(); }, async tell(type) { (type === 'online' ? on : doc).dispatchEvent(new Event(type)); await tick(); } };
}

test('what failed comes by itself, later each time, and a module by another address', async t => {
  const p = page(t), asked = []; let got = null, failed = 0;
  bring(async n => { asked.push(n); if (n < 2) throw lost(); return 'it'; }, { failed: () => failed++ }).then(v => { got = v; }); await tick();
  assert.deepEqual(asked, [0]); await p.pass(retryWait(1) - 1); assert.deepEqual(asked, [0]); await p.pass(1); assert.deepEqual(asked, [0, 1]);
  await p.pass(retryWait(1)); assert.deepEqual(asked, [0, 1]); await p.pass(retryWait(2)); assert.deepEqual(asked, [0, 1, 2]); assert.equal(got, 'it'); assert.equal(failed, 2);
});

test('it comes at once when the browser is online again or the visitor is back at the tab', async t => {
  const p = page(t); for (const sign of ['online', 'visibilitychange']) { let n = 0; bring(async () => { if (!n++) throw lost(); }); await tick(); assert.equal(n, 1); p.doc.visibilityState = 'hidden'; await p.tell('visibilitychange'); assert.equal(n, 1); p.doc.visibilityState = 'visible'; await p.tell(sign); assert.equal(n, 2, sign); }
});

test('a file that is not there, and what failed many times, waits for such a sign alone', async t => {
  const p = page(t); let n = 0; bring(async () => { n++; throw lost(404); }); await tick(); await p.pass(1e8); assert.equal(n, 1); await p.tell('online'); assert.equal(n, 2);
  let on = false; due(lost(), TRIES).then(() => { on = true; }); await tick(); await p.pass(1e8); assert.equal(on, false); await p.tell('online'); assert.equal(on, true);
});

test('the page goes on after the first failure, takes what comes later, and asks no more when it is not wanted', async t => {
  const p = page(t), put = []; let n = 0, on = false, wanted = true; bringOr(async () => { if (!n++) throw lost(); return n; }, v => put.push(v)).then(() => { on = true; }); await tick();
  assert.equal(on, true); assert.deepEqual(put, []); await p.pass(retryWait(1)); assert.deepEqual(put, [2]);
  n = 0; bringOr(async () => { n++; throw lost(); }, v => put.push(v), { wanted: () => wanted }); await tick(); wanted = false; await p.pass(1e8); assert.equal(n, 1); assert.equal(put.length, 1);
});

test('the JSON of an error page is an error', async () => {
  const say = (body, status) => ({ fetch: async () => new Response(body, { status }) }); assert.deepEqual(await fetchJson('x', say('{"a":1}', 200)), { a: 1 }); await assert.rejects(fetchJson('x', say('{"a":1}', 503)), e => e.status === 503);
});

// Each place that downloads, and who asks again after a failure. A new one goes through `bring`; one that a visitor's next action or a timer of its own repeats gets its line here.
const OWN = {
  'app.js ./viewer/avatar.js': 'the next walk or choice of a walker', 'app.js ./viewer/bloomfield.js': 'the next trip',
  'viewer/aside-worker.js ./aside-steps.js': 'the next job', 'viewer/aside.js ./aside-steps.js': 'the next job',
  'viewer/avatar.js walkerFile': 'the next walk or choice of a walker', 'viewer/avatar.js ./screech.js': 'the next walk or choice of a walker',
  'viewer/bitmap.js url': 'the callers of loadInto', 'viewer/bloomfield.js url': 'the next trip, and the squares by their list', 'viewer/bloomfield.js urlOf': 'the squares by their list, near files after 15 s',
  'viewer/card-held.js walkerFile': 'the next card', 'viewer/card-type.js TABLE': 'the next look at the cards',
  'viewer/cinema.js ./film-bloomfield.js': 'the next film', 'viewer/cinema.js ./flier.js': 'the next shot with someone who flies', 'viewer/tour.js ./tour-view.js': 'the next stop',
  'viewer/finder.js ./viewer/': 'the next search', 'viewer/hud.js ./map-draw.js': 'the next drawing, after 10 s', 'viewer/hud.js ./viewer/': 'the next drawing, after 10 s',
  'viewer/props.js ./models/kit/': 'bringOr, for the words', 'viewer/props.js ./viewer/words.json': 'bringOr',
  'viewer/ride-story.js ./viewer/facts.json': 'the next trip', 'viewer/route.js ./viewer/paths': 'the next route', 'viewer/route.js ./viewer/paths-blocked': 'the next route', 'viewer/route.js ./viewer/indoor.json': 'the next route',
  'viewer/sky.js ./viewer/stars.json': 'the next change of the time', 'viewer/smallrooms.js BASE': 'a later step', 'viewer/sound.js ./viewer/sound/': 'the next use', 'viewer/sound.js ./viewer/sound/clips.json': 'the next use',
  'viewer/treecards.js url': 'due, in trees.js', 'trees.js ./viewer/growntrees.js': 'bring, in scenery.js', 'viewer/weather-now.js REPORTS': 'every 10 minutes',
  'viewer/world.js base': 'the queue of the tiles; the manifest: the Retry button',
  'viewer/weather.js ./precip.js': 'the next rain or snow', 'viewer/weather.js ./weather-sound.js': 'the next rain', 'viewer/pictures.js url': 'its own rounds',
  'viewer/ride-host.js ./ride-loop.js': 'without the train the loading screen stays', 'viewer/ride-host.js three': 'the same',
};
test('every download of the viewer is asked for again after a failure', () => {
  const root = new URL('../', import.meta.url), files = ['app.js', 'look.js', 'trees.js', ...readdirSync(new URL('viewer/', root)).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)], seen = new Set(), bare = [];
  for (const f of files) if (f !== 'viewer/fetching.js') for (const line of readFileSync(new URL(f, root), 'utf8').split('\n')) for (const m of line.replace(/\/\/ .*$|^\s*\*.*$|^\s*\/\*\*.*$/g, '').replace(/`\$\{import\.meta\.resolve\('([^']+)'\)\}/g, '`$1').replace(/\bofRelease\((['`][^'`]*['`]|\w+)\)/g, '$1').matchAll(/(?<![.\w])(import|fetch|fetchBytes|fetchJson)\(([^)]*)/g)) {
    const of = m[2].match(/^['"`]([^'"`$?]+)/)?.[1] ?? m[2].match(/^\w+ \? .* : '([^']+)'/)?.[1] ?? m[2].match(/\w+/)?.[0], who = Object.keys(OWN).find(k => k === `${f} ${of}`);
    if (who) seen.add(who); else if (!/\b(bring|bringOr)\(/.test(line) && !(f === 'viewer/ui.js' && /^ {4}load\(/.test(line)) && !((f === 'viewer/areas.js' || f === 'viewer/surprises.js') && /^ {2}\{ name: /.test(line))) bare.push(`${f}: ${m[0]}`);
  }
  assert.deepEqual(bare, [], 'goes through bring (viewer/fetching.js), or has its line in OWN'); assert.deepEqual(Object.keys(OWN).filter(k => !seen.has(k)), [], 'these are gone');
});
