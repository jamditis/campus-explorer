// Pure. The squares of a town: which of them are in, which comes next, and the lines that bring them. No three, no DOM.
import { awayFrom } from './bloomfield-math.js';
import { retryWait, SETTLE_FAILS } from './fetching.js';

export const ROUND = 230; // metres from the visitor: with data saver on only these squares come, and those that someone waits for

/**
 * The squares of `list` (bloomfield.json), `covers(square, x, z)` whether a spot is on one of them, and the state of each: 'queued', 'loading', 'ready', or 'queued' again after a failure, until retryWait is over. isReady, isLoaded and
 * prioritize answer for a spot as the campus does (world.js): a square that failed SETTLE_FAILS times in a row counts as loaded for one who waits, and is still asked for. A spot outside every square has nothing to wait for. A `wide` one, the far country, covers no spot and is near everywhere.
 */
export function createSquares(list, covers, now = () => performance.now()) {
  const all = new Map(list.map(s => [s, { state: 'queued', fails: 0, due: -Infinity, asked: 0 }])); let asks = 0, wake = () => {}; // asked: the number of the last ask by name, 0 without one
  const over = (x, z) => list.filter(s => !s.wide && covers(s, x, z)).map(s => all.get(s)), ready = s => s.state === 'ready';
  return {
    isReady: (x, z) => over(x, z).every(ready), isLoaded: (x, z) => over(x, z).every(s => ready(s) || s.fails >= SETTLE_FAILS),
    prioritize(x, z) { this.inTurn([[x, z]]); },
    /** The same for many spots [x, z], the first of them first. They are all asked for before the first line takes one, so the last ones do not fill the lines. */
    inTurn(spots) { let any = false; for (const [x, z] of [...spots].reverse()) { const out = over(x, z).filter(s => !ready(s)); if (!out.length) continue; any = true; asks++; for (const s of out) s.asked = asks; } if (any) wake(); },
    /** `f` runs at each ask by name. */
    onAsk(f) { wake = f; },
    /** The next square to bring for a visitor at `eye`, which is 'loading' from now on: first one that someone waits for, the last ask before the others, then the nearest within `reach` metres. Null when none is due. */
    next(eye, reach = Infinity) {
      let best = null, first = 0, near = reach; const t = now();
      for (const [square, s] of all) {
        if (s.state !== 'queued' || s.due > t || s.asked < first) continue; const d = square.wide ? 0 : awayFrom(square, eye.x, eye.z);
        if (s.asked > first || d < near || (s.asked && !best)) { best = square; first = s.asked; near = d; }
      }
      if (best) all.get(best).state = 'loading'; return best;
    },
    came(square) { Object.assign(all.get(square), { state: 'ready', fails: 0 }); },
    failed(square) { const s = all.get(square); s.state = 'queued'; s.fails++; s.due = now() + retryWait(s.fails); },
    /** Whether each square is in, or has failed so often that nobody waits for it any more. */
    get settled() { return [...all.values()].every(s => ready(s) || s.fails >= SETTLE_FAILS); },
    get left() { return [...all].filter(([, s]) => !ready(s)).map(([square]) => square); },
  };
}

const GONE = new Error('the town is not wanted any more');
/**
 * Brings the `squares` of a place that is shown: `load`, `unpack`, `dress` and `add` one after the other for each, `lines` side by side, but the last two go through
 * `apart(job)`, which runs one job at a time, a picture between two: `dress(root, turn)` does each piece of its work in a `turn(job)`; one that is dressed and not wanted any more is dropped (`drop`). Before each step it waits for
 * `held()` (a promise, or null), so that nothing is done behind a film, and it ends when they are not `wanted()` any more. `eye()` and `reach()`: for squares.next. `rested()` runs when no square is on its way any more.
 * Returns the function that fills the lines: it is to be called when the visitor has moved, when a wait may be over and after a film.
 */
export function bringSquares(squares, { lines, held, wanted, eye, reach = () => Infinity, load, unpack, dress, add, drop, apart, rested = () => {} }) {
  let busy = 0; const go = async () => { while (held()) await held(); return wanted(); };
  async function bring(f) {
    let dressed = null; // a root that is dressed and does not stand yet: nobody else lets go of it
    try {
      if (!await go()) return; const data = await load(f);
      if (!await go()) return; const root = await unpack(data, f);
      const turn = job => apart(async () => { if (!await go()) throw GONE; return job(); }); // one piece of the work, for one picture
      dressed = root; if (!await go()) throw GONE; // `dress` begins with work outside a turn
      await dress(root, turn); await turn(() => { dressed = null; add(root, f); squares.came(f); });
    } catch (e) { if (e !== GONE) { console.warn(e); squares.failed(f); } } finally { if (dressed) drop(dressed); }
  }
  function fill() {
    while (busy < lines && !held() && wanted()) {
      const f = squares.next(eye(), reach()); if (!f) return;
      busy++; bring(f).then(() => { busy--; fill(); if (!busy) rested(); });
    }
  }
  return fill;
}
