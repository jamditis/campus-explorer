// The worker's side of aside.js.
import { JOBS } from './aside-jobs.js';

self.onmessage = async ({ data: { id, job, args } }) => {
  try { const out = await JOBS[job](args); self.postMessage({ id, out }, [out.buffer ?? out]); }
  catch (e) { const { image } = args; self.postMessage({ id, error: String(e), image }, image ? [image] : []); }
};
self.postMessage({ ready: true });
