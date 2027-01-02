// Downloads for the tile streamer (viewer/world.js): one rule for every fetch of a full tile or a lighter level.
// A download that receives no bytes for STALL_MS fails. A failed download is tried again after retryWait(fails).
// No DOM and no three: fetch is passed in by the tests.

/** First wait after a failure; each later wait is twice the last, up to RETRY_MAX_MS. */
export const RETRY_MS = 5000, RETRY_MAX_MS = 300000;
/** A download that receives nothing for this long fails (and is tried again): no request can hang a loop. */
export const STALL_MS = 30000;
/** A spot counts as loaded for waiters (landing, teleport, film) once its tiles failed this many times in a row. */
export const SETTLE_FAILS = 3;

/** Milliseconds to wait before the next try after `fails` failures in a row. */
export function retryWait(fails) {
  return Math.min(RETRY_MAX_MS, RETRY_MS * 2 ** Math.max(0, fails - 1));
}

/** A small file that much else waits for is asked for again after this long without a byte (fetchEither): three times the longest pause in a download that came, on slow 4G (1.3 s). */
export const QUIET_MS = 4000;
/**
 * Fetch `url` and read the whole body. `onBytes(n)` is called for each chunk. Rejects with an AbortError when
 * `signal` aborts, and with a plain Error on an HTTP error or after `stall` ms with no data.
 */
export async function fetchBytes(url, { signal = null, onBytes = () => {}, stall = STALL_MS, fetch: get = globalThis.fetch } = {}) {
  const ctl = new AbortController();
  let timer = 0, stalled = false;
  const arm = () => { clearTimeout(timer); timer = setTimeout(() => { stalled = true; ctl.abort(); }, stall); };
  const stop = () => ctl.abort();
  if (signal?.aborted) ctl.abort(); else signal?.addEventListener('abort', stop, { once: true });
  arm();
  try {
    const res = await get(url, { signal: ctl.signal });
    if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
    if (!res.body) return await res.arrayBuffer();
    const reader = res.body.getReader(), chunks = [];
    for (;;) {
      arm();
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value); onBytes(value.byteLength);
    }
    const all = new Uint8Array(chunks.reduce((n, c) => n + c.byteLength, 0)); let at = 0; // a Blob would do it too, but by way of another process
    for (const c of chunks) { all.set(c, at); at += c.byteLength; }
    return all.buffer;
  } catch (e) {
    if (stalled) throw new Error(`${url}: no data for ${stall / 1000} s`);
    throw e;
  } finally {
    clearTimeout(timer); signal?.removeEventListener('abort', stop);
  }
}

/**
 * As fetchBytes, for a small file that much else waits for: when nothing comes for `quiet` ms it is asked for once more beside the first time, and the first to
 * be whole counts. The second one goes round the browser's cache, where it would wait for the first, and `stall` ms after the last byte of either it is over. Rejects then, and when none is left on its way.
 */
export function fetchEither(url, { signal = null, onBytes = () => {}, quiet = QUIET_MS, stall = STALL_MS, fetch: get = globalThis.fetch } = {}) {
  return new Promise((done, fail) => {
    const stops = []; let timer = 0, last = 0, left = 0;
    const end = () => { clearTimeout(timer); clearTimeout(last); signal?.removeEventListener('abort', end); for (const stop of stops) stop.abort(); };
    const wait = () => {
      clearTimeout(timer); clearTimeout(last); last = setTimeout(() => { end(); fail(new Error(`${url}: no data for ${stall / 1000} s`)); }, stall);
      if (stops.length < 2) timer = setTimeout(() => ask({ cache: 'no-store' }), quiet);
    };
    const ask = more => {
      const stop = new AbortController(); stops.push(stop); left++;
      fetchBytes(url, { stall, signal: stop.signal, onBytes: n => { wait(); onBytes(n); }, fetch: (u, o) => get(u, { ...o, ...more }) })
        .then(all => { end(); done(all); }, e => { if (!--left) { end(); fail(e); } });
    };
    signal?.addEventListener('abort', end, { once: true }); ask({}); wait(); if (signal?.aborted) end();
  });
}
