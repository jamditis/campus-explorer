// The live delays of NJ Transit's trains, from the relay in tools/live-trains (its form: `readLive` in service.js).
// It asks only while the page is seen and a train is near in time: every 30 s, as often as the relay itself asks NJ
// Transit. When it does not answer, the trains go on by the schedule, and it asks less and less often.
export const RELAY = 'https://campus-explorer-live-trains.jamditis.workers.dev/msu.json'; // the deployed relay; empty: nothing is asked

const EVERY = 30000, IDLE = 60000, WAIT = 10000, SLOWEST = 10 * 60000; // ms

/**
 * Ask `url` for the delays: `wanted()` says whether a train is near enough in time, `take(json)` gets each answer.
 * Returns { stop }. The request carries no cookie and no address of the page the visitor came from.
 */
export function followTrains({ url = RELAY, wanted, take, get = fetch }) {
  if (!url) return { stop() {} };
  let timer = 0, failed = 0, stopped = false, asking = false; // one request and one timer at a time
  async function ask() {
    let next = IDLE; asking = true;
    if (!document.hidden && wanted()) {
      try {
        const r = await get(url, { credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(WAIT) });
        if (!r.ok) throw new Error(`${r.status}`);
        const json = await r.json();
        if (stopped) return;
        failed = 0; next = EVERY; take(json);
      } catch { failed++; next = Math.min(SLOWEST, EVERY * 2 ** failed); }
    }
    asking = false;
    if (!stopped) timer = setTimeout(ask, next);
  }
  // a page seen again asks at once, unless an answer is awaited or the relay is failing: then its wait goes on
  const seen = () => { if (document.hidden || asking || failed || stopped) return; clearTimeout(timer); timer = setTimeout(ask, 300); };
  document.addEventListener('visibilitychange', seen);
  ask();
  return { stop() { stopped = true; clearTimeout(timer); document.removeEventListener('visibilitychange', seen); } };
}
