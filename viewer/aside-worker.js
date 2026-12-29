// The worker's side of aside.js.
import { JOBS } from './aside-jobs.js';

const inOneGo = async (job, args) => { const { STEPS, whole } = await import('./aside-steps.js'); return whole(STEPS[job](args)); };

/** The memory under all numbers in `out`, each once: it goes to the page as it is, without a copy. */
const memory = (out, all = new Set()) => { if (ArrayBuffer.isView(out)) all.add(out.buffer); else if (out && typeof out === 'object') for (const v of Object.values(out)) memory(v, all); return all; };

self.onmessage = async ({ data: { id, job, args } }) => {
  try { const out = await (JOBS[job] ? JOBS[job](args) : inOneGo(job, args)), moved = [...memory(out)]; self.postMessage({ id, out }, moved.length ? moved : [out]); }
  catch (e) { const { image } = args; self.postMessage({ id, error: String(e), image }, image ? [image] : []); }
};
self.postMessage({ ready: true });
