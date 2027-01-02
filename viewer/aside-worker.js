// The worker's side of aside.js.
import { JOBS } from './aside-jobs.js';

/** The memory under all numbers in `out`, each once: it goes to the page as it is, without a copy. */
const memory = (out, all = new Set()) => { if (ArrayBuffer.isView(out)) all.add(out.buffer); else if (out && typeof out === 'object') for (const v of Object.values(out)) memory(v, all); return all; };

self.onmessage = async ({ data: { id, job, args } }) => {
  try {
    const long = !Object.hasOwn(JOBS, job), { STEPS, whole } = long ? await import('./aside-steps.js') : {}; if (long && !Object.hasOwn(STEPS, job)) throw new Error(`no job ${job}`);
    const out = long ? whole(STEPS[job](args)) : await JOBS[job](args), moved = [...memory(out)]; self.postMessage({ id, out }, moved.length || !(globalThis.ImageBitmap && out instanceof ImageBitmap) ? moved : [out]); // plain numbers and lists go as a copy
  } catch (e) { const { image } = args; self.postMessage({ id, error: String(e), image }, image ? [image] : []); }
};
self.postMessage({ ready: true });
