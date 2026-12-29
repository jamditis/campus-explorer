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
