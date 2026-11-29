import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchBytes, retryWait, RETRY_MS, RETRY_MAX_MS } from '../viewer/fetching.js';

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
