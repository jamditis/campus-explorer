import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchBytes, fetchEither, retryWait, RETRY_MS, RETRY_MAX_MS } from '../viewer/fetching.js';

test('the wait doubles after each failure, up to the cap', () => {
  assert.equal(retryWait(1), RETRY_MS);
  assert.equal(retryWait(2), RETRY_MS * 2);
  assert.equal(retryWait(3), RETRY_MS * 4);
  assert.equal(retryWait(40), RETRY_MAX_MS);
});

// a fetch that sends `chunks` and then, with `hang`, never ends the body; it honours the abort signal like fetch does
function fakeFetch({ status = 200, chunks = [], hang = false, headersHang = false } = {}) {
  return (url, { signal }) => new Promise((resolve, reject) => {
    const abort = () => reject(Object.assign(new Error('aborted'), { name: 'AbortError' }));
    if (signal.aborted) return abort();
    signal.addEventListener('abort', abort, { once: true });
    if (headersHang) return;
    const body = new ReadableStream({
      start(c) {
        for (const x of chunks) c.enqueue(new Uint8Array(x));
        if (!hang) c.close();
        signal.addEventListener('abort', () => c.error(Object.assign(new Error('aborted'), { name: 'AbortError' })), { once: true });
      },
    });
    resolve({ ok: status < 400, status, body });
  });
}

test('the whole body arrives, with a call per chunk', async () => {
  const seen = [];
  const buf = await fetchBytes('a.glb', { fetch: fakeFetch({ chunks: [3, 2] }), onBytes: n => seen.push(n) });
  assert.equal(buf.byteLength, 5);
  assert.deepEqual(seen, [3, 2]);
});

test('an HTTP error fails as a plain error, so it is tried again', async () => {
  await assert.rejects(fetchBytes('a.glb', { fetch: fakeFetch({ status: 503 }) }), e => e.name === 'Error' && /HTTP 503/.test(e.message));
});

test('a body that stops sending fails after the stall time', async () => {
  const p = fetchBytes('a.glb', { fetch: fakeFetch({ chunks: [4], hang: true }), stall: 30 });
  await assert.rejects(p, e => e.name === 'Error' && /no data/.test(e.message));
});

test('a server that never answers fails after the stall time', async () => {
  await assert.rejects(fetchBytes('a.glb', { fetch: fakeFetch({ headersHang: true }), stall: 30 }), /no data/);
});

test('the caller aborting gives an AbortError, not a failure to retry', async () => {
  const ctl = new AbortController();
  const p = fetchBytes('a.glb', { fetch: fakeFetch({ hang: true }), signal: ctl.signal, stall: 5000 });
  setTimeout(() => ctl.abort(), 10);
  await assert.rejects(p, e => e.name === 'AbortError');
});

test('fetchEither: a file that goes quiet is asked for once more beside the first time, past the cache, and the first to be whole counts', async () => {
  for (const winner of [0, 1]) {
    const asks = [], feed = [], get = (url, { cache, signal }) => { asks.push(cache); const ask = asks.length - 1; return Promise.resolve(new Response(new ReadableStream({ start(q) { feed[ask] = q; signal.addEventListener('abort', () => { feed[ask] = null; q.error(signal.reason); }); } }))); };
    const seen = [], p = fetchEither('town.glb', { fetch: get, quiet: 30, onBytes: n => seen.push(n) }), until = async f => { while (!f()) await new Promise(r => setTimeout(r, 2)); };
    await until(() => feed[0]); feed[0].enqueue(new Uint8Array(3)); await until(() => asks.length === 2); assert.deepEqual(asks, [undefined, 'no-store']); await until(() => feed[1]); assert.ok(feed[0], 'the first goes on');
    await new Promise(r => setTimeout(r, 90)); assert.equal(asks.length, 2, 'twice, not more');
    feed[winner].enqueue(new Uint8Array(5)); feed[winner].close(); assert.equal((await p).byteLength, winner ? 5 : 8); assert.equal(feed[1 - winner], null, 'the other one ends'); assert.deepEqual(seen, [3, 5]);
  }
});

test('fetchEither: one that comes is asked for once; a failure or an end before the second ask fails at once, and one beside the other does not', async () => {
  let asks = 0; const count = f => (...a) => { asks++; return f(...a); };
  assert.equal((await fetchEither('a', { fetch: count(fakeFetch({ chunks: [3, 2] })), quiet: 20 })).byteLength, 5); await new Promise(r => setTimeout(r, 50)); assert.equal(asks, 1);
  asks = 0; await assert.rejects(fetchEither('a', { fetch: count(fakeFetch({ status: 503 })), quiet: 20 }), /HTTP 503/); await new Promise(r => setTimeout(r, 50)); assert.equal(asks, 1);
  const ctl = new AbortController(), p = fetchEither('a', { fetch: fakeFetch({ hang: true }), signal: ctl.signal, quiet: 20 }); setTimeout(() => ctl.abort(), 50); await assert.rejects(p, e => e.name === 'AbortError');
  const dead = fakeFetch({ status: 503 }), hangs = fakeFetch({ chunks: [4], hang: true }); let n = 0; await assert.rejects(fetchEither('a', { fetch: (...a) => (n++ ? dead : hangs)(...a), quiet: 20, stall: 80 }), /no data/, 'the first had its time');
});

test('fetchEither: it is over a fixed time after the last byte of either, also when the second answer begins late', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] }); const rest = async () => { for (let i = 0; i < 5; i++) await new Promise(r => setImmediate(r)); };
  for (const byte of [false, true]) {
    const asks = [], p = fetchEither('a', { fetch: (u, { signal }) => new Promise((answer, no) => { asks.push(body => answer(new Response(new ReadableStream({ start(q) { body?.(q); signal.addEventListener('abort', () => q.error(signal.reason)); } })))); signal.addEventListener('abort', () => no(signal.reason)); }), quiet: 4000, stall: 30000 });
    let said = null; p.catch(e => { said = e.message; }); const pass = async ms => { t.mock.timers.tick(ms); await rest(); };
    await pass(4000); assert.equal(asks.length, 2); await pass(25000); asks[1](q => byte && q.enqueue(new Uint8Array(3))); await rest(); await pass(900); assert.equal(said, null);
    await pass(200); assert.equal(said, byte ? null : 'a: no data for 30 s', 'headers are no data'); if (byte) { await pass(28000); assert.equal(said, null); await pass(1000); assert.equal(said, 'a: no data for 30 s'); }
  }
});
