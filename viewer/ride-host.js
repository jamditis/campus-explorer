// The train that a visitor sees while a place loads (ride-loop.js), from the page's side: a canvas over the loading screen that a
// worker draws on, so that the page's own work does not stop it. Where the browser has no such canvas the page draws it itself.
import { createRun } from './ride-run.js';

const STEADY = 10, STEADY_MS = 50, STEADY_LIMIT = 3000; // the pictures of the page in a row that come in time before the doors open on it, and how long that is waited for at most
const SHARP = 1.5; // pixels of the picture for one of the page, at most: it moves, and a phone pays for each

/** Resolves when the view under the train is drawn without stops. */
export const steady = app => new Promise(done => {
  const from = performance.now(); let last = from, good = 0;
  const look = () => { const t = performance.now(); good = t - last < STEADY_MS ? good + 1 : 0; last = t; if (good >= STEADY || t - from > STEADY_LIMIT) done(); else { app.invalidate(); requestAnimationFrame(look); } };
  requestAnimationFrame(look);
});

/** `app`: for the light of its sun and sky; null while it is not in yet: then the light is that of the loading screen. */
export function createRide(app, { box }) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, canvas = document.createElement('canvas');
  canvas.className = 'ride'; canvas.setAttribute('aria-hidden', 'true'); box.append(canvas);
  const size = () => ({ width: innerWidth, height: innerHeight, dpr: Math.min(SHARP, devicePixelRatio) }), light = { dark: app ? app.sun.elevation < 0 : 'dark' in document.documentElement.dataset, trees: document.documentElement.dataset.trees ?? 'summer', cloud: app?.weather?.state.s.cover ?? 0 };
  const waits = new Map(), answer = type => new Promise(done => { waits.set(type, done); }); // type of an answer -> who waits for it
  let send = null, run = null, over = false, lost = false; // lost: the worker had a fault, and nobody waits for it
  const fault = () => { lost = true; for (const go of waits.values()) go(null); };

  async function inWorker() {
    const worker = new Worker(new URL('./ride-worker.js', import.meta.url), { type: 'module' }), own = canvas.transferControlToOffscreen();
    return new Promise((done, fail) => {
      worker.onmessage = ({ data }) => { if (data.type === 'failed') { fail(new Error(data.text)); fault(); } else if (data.type === 'ready') done(); else waits.get(data.type)?.(data.stats); };
      worker.onerror = e => { fail(new Error(e.message || 'the worker did not start')); fault(); };
      send = (type, how) => worker.postMessage({ type, ...how });
      worker.postMessage({ type: 'start', canvas: own, light, calm, ...size() }, [own]);
    });
  }
  async function onPage() { const [THREE, { createRideLoop }] = await Promise.all([import('three'), import('./ride-loop.js')]); run = createRun(await createRideLoop({ THREE, canvas, light, calm, ...size() })); }
  /** Resolves to true when it can play, to false when it cannot: then the loading screen stays. */
  let stop; const ended = new Promise(r => { stop = () => r(false); });
  const ready = Promise.race([ended, (canvas.transferControlToOffscreen && typeof Worker === 'function' ? inWorker() : onPage()).then(() => true, e => { console.warn('the train does not play:', e); return false; })]);
  const resize = () => { const s = size(); send?.('resize', s); run?.resize(s); };
  ready.then(ok => { if (ok && !over) { resize(); addEventListener('resize', resize); } });
  return {
    ready, calm, dark: light.dark, playing: false,
    /** The train comes over the loading screen. */
    play() { if (over || this.playing) return; this.playing = true; send?.('play'); run?.play(); canvas.classList.add('on'); },
    /** The cloud cover of the place, 0 to 1. */
    relight(cloud) { send?.('relight', { cloud }); run?.relight({ cloud }); },
    /** It brakes, with plain light in its windows, until arrive(). */
    brake() { send?.('brake'); run?.brake(); },
    /** It brakes and its doors open on what lies behind the canvas. */
    async arrive() { if (lost) return; if (send) { const open = answer('arrived'); send('arrive'); await open; } else await run?.arrive(); },
    async stats() { if (run || !send || lost) return run?.stats() ?? null; const s = answer('stats'); send('stats'); return s; },
    end() { if (over) return; over = true; stop(); removeEventListener('resize', resize); send?.('end'); run?.end(); canvas.remove(); },
  };
}
