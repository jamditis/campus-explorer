// Work beside the page: a job of aside-jobs.js or aside-steps.js is done in a worker, so that no picture waits for it. Where a browser starts no such worker, the page does it.
import { JOBS } from './aside-jobs.js';

/** A worker that starts with its first job: ask(job, args, instead). `instead()` does the job on the page. */
function helper() {
  const waits = new Map(); let up = null, worker = null, last = 0;
  /** Whether the worker runs: it says so itself, once its modules are in. Nothing is sent before, so nothing is lost with one that never starts. */
  const start = () => up ??= new Promise(resolve => {
    try {
      worker = new Worker(new URL('./aside-worker.js', import.meta.url), { type: 'module' });
      worker.onerror = e => { e.preventDefault?.(); resolve(false); for (const w of waits.values()) w.no(new Error('the worker stopped')); waits.clear(); up = Promise.resolve(false); };
      worker.onmessage = ({ data: { ready, id, out, error, image } }) => {
        if (ready) { resolve(true); return; }
        const w = waits.get(id); waits.delete(id); if (error) w?.no(Object.assign(new Error(error), { image })); else w?.yes(out);
      };
    } catch { resolve(false); }
  });
  return async (job, args, instead) => {
    if (!await start()) return instead();
    return new Promise((yes, no) => { const id = ++last; waits.set(id, { yes, no }); worker.postMessage({ id, job, args }, args.image ? [args.image] : []); });
  };
}
const quick = helper(), long = helper();

/** What JOBS[`job`] makes of `args`. `args.image`, an ImageBitmap, goes along and does not come back, but with an error (`e.image`). */
export const aside = (job, args) => quick(job, args, () => JOBS[job](args));
/** What STEPS[`job`] (aside-steps.js) makes of `args`. `run(work)` is how the page does the generator where there is no worker: a little at a time. */
export const asideLong = (job, args, run) => long(job, args, async () => run((await import('./aside-steps.js')).STEPS[job](args)));
