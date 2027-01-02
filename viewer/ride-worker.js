// Draws the train (ride-loop.js) on a thread of its own, so that no work of the page can stop a picture of it. ride-host.js
// starts it. It answers 'ready', 'arrived' (the doors are open), 'stats', or 'failed' with the words of the fault.
import * as THREE from '../vendor/three.module.js';
import { createRideLoop } from './ride-loop.js';
import { createRun } from './ride-run.js';

let run = null;
self.onmessage = async ({ data: { type, ...how } }) => {
  try {
    if (type === 'start') { run = createRun(await createRideLoop({ THREE, ...how })); self.postMessage({ type: 'ready' }); return; }
    if (type === 'arrive') { await run?.arrive(); self.postMessage({ type: 'arrived' }); return; }
    if (type === 'stats') { self.postMessage({ type: 'stats', stats: run?.stats() ?? null }); return; }
    if (type === 'end') { run?.end(); self.close(); return; }
    run?.[type]?.(how);
  } catch (e) { self.postMessage({ type: 'failed', text: String(e?.message ?? e) }); }
};
