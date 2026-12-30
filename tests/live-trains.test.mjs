import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import worker, { LiveTrains } from '../tools/live-trains/worker.js';
import { readFeed } from '../tools/live-trains/njtransit.js';
import { SCHEDULE } from '../tools/live-trains/schedule.js';

const sample = name => new Uint8Array(readFileSync(new URL(`live-trains/${name}.pb`, import.meta.url)));
const MORNING = Date.parse('2026-12-28T13:05:25Z'), S = 1000, MIN = 60 * S;
const LOGIN = { NJT_USERNAME: 'the-user', NJT_PASSWORD: 'the-password' };
const SITE = 'https://jamditis.github.io';

/** The Worker with its object, a clock that stands at `t`, and NJ Transit as `reply(method, form)`. */
function relay(tt, { env = LOGIN, reply = njt() } = {}) {
  tt.mock.timers.enable({ apis: ['Date'], now: MORNING });
  const r = { asked: [], out: [], stored: new Map(), reply };
  for (const k of ['log', 'info', 'warn', 'error', 'debug']) tt.mock.method(console, k, (...a) => r.out.push(a.map(String).join(' ')));
  tt.mock.method(globalThis, 'fetch', async (url, init) => {
    const method = String(url).split('/').at(-1);
    assert.equal(String(url), `https://raildata.njtransit.com/api/GTFSRT/${method}`);
    assert.deepEqual([init.method, init.redirect], ['POST', 'manual']);
    r.asked.push(method);
    return r.reply(method, Object.fromEntries(init.body));
  });
  const storage = { get: async k => structuredClone(r.stored.get(k)), put: async (k, v) => void r.stored.set(k, structuredClone(v)) };
  let object;
  r.restart = () => { object = new LiveTrains({ storage }, env); };
  r.restart();
  const LIVE = { idFromName: n => n, get: () => ({ fetch: () => object.fetch() }) };
  r.visit = async (path = '/msu.json', init = {}, more = {}) => {
    const res = await worker.fetch(new Request(`https://relay.test${path}`, init), { ...env, ...more, LIVE });
    const body = await res.text();
    r.out.push(body, JSON.stringify([...res.headers]));
    return { status: res.status, headers: res.headers, body, json: () => JSON.parse(body) };
  };
  r.wait = ms => tt.mock.timers.tick(ms);
  r.count = method => r.asked.filter(m => m === method).length;
  /** The first visit gets the token, the one 30 seconds later the trains. */
  r.start = async () => { await r.visit(); r.wait(30 * S); return r.visit(); };
  return r;
}
/** NJ Transit in order. `n.token` is the one it takes now. */
function njt() {
  let made = 0;
  const reply = (method, form) => {
    if (method === 'getToken') {
      assert.deepEqual(form, { username: 'the-user', password: 'the-password' });
      return Response.json({ Authenticated: 'True', UserToken: reply.token = `secret-token-${++made}` });
    }
    return form.token === reply.token ? new Response(sample('morning')) : Response.json({ errorMessage: 'Invalid token.' }, { status: 500 });
  };
  return reply;
}

test('the answer has the fixed format, with the trains of the sample', async t => {
  const r = relay(t), res = await r.start();
  assert.equal(res.status, 200);
  const train = (train, late, cancelled = false) => ({ train, day: '20261228', late, cancelled });
  // Not there: 0208 left 54 minutes ago, 1006 has no live data, 6222 is cancelled tomorrow only, 1074 only passes the station, 6233 is too far ahead, 3863 is on another line.
  assert.deepEqual(res.json(), { asOf: '2026-12-28T13:05:20Z', trains: [
    train('6214', 240), train('6213', 0), train('6210', 1800), train('0212', -60), train('6215', 150), train('6227', 600),
    train('6216', 0, true), train('6219', 0, true), // 6219 skips this stop and all after it
  ] });
});
test('a train that stops at Bloomfield and never at the campus is in the answer, by its own time there', () => {
  const varint = n => { const b = []; do { b.push(n % 128 + (n > 127 ? 128 : 0)); n = Math.floor(n / 128); } while (n); return b; };
  const put = (field, v) => (typeof v === 'number' ? [...varint(field * 8), ...varint(v)] : [...varint(field * 8 + 2), ...varint(v.length), ...v]), text = s => [...Buffer.from(s)];
  const now = Date.parse('2027-01-09T14:00:00Z'), train = '0514'; // a Saturday
  const stop = id => put(2, [...put(4, text(id)), ...put(3, put(1, 240))]), trip = more => put(1, [...put(3, text('20270109')), ...more]);
  const feed = update => new Uint8Array([...put(1, put(3, now / 1000)), ...put(2, [...put(1, text(train)), ...put(3, update)])]), read = update => readFeed(feed(update), now).trains;
  assert.ok(SCHEDULE[train]); assert.deepEqual(read([...trip([]), ...stop('50'), ...stop('19')]), [{ train, day: '20270109', late: 240, cancelled: false }]);
  assert.deepEqual(read(trip(put(4, 3))), [{ train, day: '20270109', late: 0, cancelled: true }]); assert.deepEqual(read([...trip([]), ...stop('50')]), []);
});
test('a train after midnight has the day before', () => {
  assert.deepEqual(readFeed(sample('midnight'), Date.parse('2026-12-29T05:36:05Z')).trains, [
    { train: '6299', day: '20261228', late: 300, cancelled: false }, { train: '6201', day: '20261228', late: 0, cancelled: true }]);
});
test('many visitors at once make one request in two minutes, also when the object starts again; nobody makes none', async t => {
  const r = relay(t); await r.start(); assert.deepEqual(r.asked, ['getToken', 'getTripUpdates']);
  r.wait(2 * MIN); const all = await Promise.all(Array.from({ length: 50 }, () => r.visit()));
  assert.ok(all.every(a => a.status === 200)); assert.equal(r.asked.length, 3);
  for (let i = 0; i < 9; i++) { r.wait(13 * S); if (i === 4) r.restart(); assert.equal((await r.visit()).status, 200); }
  assert.equal(r.asked.length, 3, 'ten visits in 117 seconds, one request');
  r.wait(60 * MIN); assert.equal(r.asked.length, 3, 'an hour without visitors');
});
test('the token is kept, and made again only when NJ Transit refuses it', async t => {
  const r = relay(t); await r.start();
  for (let i = 0; i < 4; i++) { r.wait(2 * MIN); if (i === 2) r.restart(); await r.visit(); }
  assert.deepEqual([r.count('getToken'), r.count('getTripUpdates')], [1, 5]);
  const good = r.reply; r.reply = () => new Response('secret-upstream-text', { status: 500 });
  r.wait(2 * MIN); await r.visit(); r.reply = good; r.wait(2 * MIN); await r.visit(); assert.equal(r.count('getToken'), 1, 'another error is no refusal');
  for (const refusal of [() => Response.json({ errorMessage: 'Invalid token.' }), () => new Response('Null')]) {
    const n = r.asked.length; r.reply = refusal; r.wait(2 * MIN); await r.visit();
    r.reply = good; for (const ms of [2 * MIN, 30 * S]) { r.wait(ms); await r.visit(); }
    assert.deepEqual(r.asked.slice(n), ['getTripUpdates', 'getToken', 'getTripUpdates']);
  }
});
test('two failures in a row stop it until the next hour, and a day has 5 tokens at most', async t => {
  const visits = async (r, minutes) => { for (let i = 0; i < minutes * 2; i++) { r.wait(30 * S); await r.visit(); } };
  const r = relay(t, { reply: () => Response.json({ Authenticated: 'False', UserToken: '' }) });
  await visits(r, 54); assert.equal(r.asked.length, 2, '08:05 to 08:59');
  await visits(r, 60); assert.equal(r.asked.length, 4, '09:00 to 09:59');
  await visits(r, 13 * 60); assert.equal(r.asked.length, 5, 'the rest of the day');
  await visits(r, 2 * 60); assert.ok(r.asked.length > 5 && r.asked.length <= 10, 'New York is past midnight');
});
test('a new token that never works counts as a failure too', async t => {
  const r = relay(t, { reply: m => Response.json(m === 'getToken' ? { Authenticated: 'True', UserToken: 'secret-token' } : { errorMessage: 'Invalid token.' }) });
  for (let i = 0; i < 100; i++) { r.wait(30 * S); await r.visit(); }
  assert.deepEqual(r.asked, ['getToken', 'getTripUpdates', 'getToken', 'getTripUpdates']);
});
test('data from the future is refused', () => {
  assert.throws(() => readFeed(sample('morning'), MORNING - 60 * MIN));
});
test('the last good answer stays for 10 minutes with its old time, then 503', async t => {
  const r = relay(t), first = await r.start(), dated = sample('morning');
  const undated = new Uint8Array([10, 5, 10, 3, ...Buffer.from('2.0'), ...dated.subarray(2 + dated[1])]);
  assert.throws(() => readFeed(undated, MORNING), /no time/);
  for (const bad of [() => { throw new Error('secret-upstream-text'); }, () => new Response('secret-upstream-text', { status: 503 }), () => new Response(sample('morning').subarray(0, 300)), () => new Response(undated), () => new Response('')]) {
    const n = r.asked.length; r.reply = bad; r.stored.get('state').askedAt = 0; r.restart(); r.wait(30 * S);
    assert.equal((await r.visit()).body, first.body); assert.equal(r.asked.length, n + 1);
  }
  r.wait(Date.parse('2026-12-28T13:15:20Z') - Date.now()); assert.equal((await r.visit()).body, first.body);
  r.wait(S); const res = await r.visit();
  assert.equal(res.status, 503); assert.equal(res.headers.get('cache-control'), 'no-store');
});
test('older data does not take the place of newer', async t => {
  const r = relay(t); r.reply = (good => (m, f) => (m === 'getToken' ? good(m, f) : new Response(sample('midnight'))))(r.reply);
  r.wait(Date.parse('2026-12-29T05:36:05Z') - Date.now()); const newer = await r.start(); assert.equal(newer.status, 200);
  r.reply = () => new Response(sample('morning')); r.wait(2 * MIN); const res = await r.visit();
  assert.equal(r.count('getTripUpdates'), 2); assert.equal(res.body, newer.body);
});
test('no error text, token or login in an answer or a log', async t => {
  const r = relay(t); await r.start(); const good = r.reply;
  for (const bad of [() => { throw new Error('secret-upstream-text the-password'); }, (m, f) => new Response(JSON.stringify(f), { status: 500 }), () => new Response('secret-upstream-text')]) {
    r.reply = bad; for (let i = 0; i < 30; i++) { r.wait(30 * S); await r.visit(); }
    r.reply = good; r.wait(60 * MIN); await r.start();
  }
  assert.doesNotMatch(r.out.join('\n'), /secret|the-user|the-password|error[^"]*:.*trip/i);
  assert.ok(r.out.length > 90);
});
test('without a login it asks nothing and says 503', async t => {
  const r = relay(t, { env: {} }); assert.equal((await r.start()).status, 503); assert.deepEqual(r.asked, []);
});
test('CORS for the site only, localhost in development, 404 for the rest', async t => {
  const r = relay(t); await r.start(); const n = r.asked.length;
  const origin = async (Origin, more) => (await r.visit('/msu.json', { headers: { Origin } }, more)).headers.get('access-control-allow-origin');
  const get = await r.visit(); assert.equal(get.headers.get('cache-control'), 'public, max-age=30'); assert.equal(get.headers.get('access-control-allow-origin'), SITE);
  assert.equal(await origin('https://example.org'), SITE); assert.equal(await origin('http://localhost:8000'), SITE); assert.equal(await origin('https://redhawk.world'), 'https://redhawk.world');
  assert.equal(await origin('http://localhost:8000', { DEV: '1' }), 'http://localhost:8000'); assert.equal(await origin('http://localhost.example.org', { DEV: '1' }), SITE);
  const options = await r.visit('/msu.json', { method: 'OPTIONS' }); assert.equal(options.status, 204); assert.equal(options.headers.get('access-control-allow-methods'), 'GET, OPTIONS');
  assert.equal((await r.visit('/msu.json', { method: 'POST', body: 'x' })).status, 405);
  for (const path of ['/', '/msu.json/', '/state']) assert.equal((await r.visit(path)).status, 404);
  assert.equal(r.asked.length, n);
});
