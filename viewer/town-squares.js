// Pure. The squares of a town: which of them are in, which comes next, and the lines that bring them. No three, no DOM.
import { retryWait, SETTLE_FAILS } from './fetching.js';

export const ROUND = 230; // metres from the visitor: with data saver on only these squares come, and those that someone waits for

export const WALLS = 240, LET = 280, TRIES = 2; // metres from the visitor, on a phone: nearer than the first a square has its points in the page, for walls and ground; farther than the second they leave it

/**
 * The squares of `list` (bloomfield.json), `off(square, x, z)` the metres from a spot to one of them, and the state of each: 'queued', 'loading', 'ready'; or 'queued' again after a failure, until retryWait is over.
 * A square that stands can lend its points (`lend`): it is 'out', drawn as before, and nobody can walk or measure there until they are back. isReady, isLoaded and prioritize answer for a spot as the campus does
 * (world.js): a square that never came and failed SETTLE_FAILS times in a row counts as loaded for one who waits, and is still asked for. A spot outside every square has nothing to wait for. A `wide` one, the far country, covers no spot and is near everywhere.
 */
export function createSquares(list, off, now = () => performance.now()) {
  const all = new Map(list.map(s => [s, { state: 'queued', stands: false, fails: 0, due: -Infinity, asked: 0, want: 0 }])), waits = new Set(); let asks = 0, want = 0, over = false, wake = () => {}; // asked: the number of the last ask by name, 0 without one; want: that of the last errand (a walk, a measured point) that needs it: its squares do not lend until the next one begins
  const within = (x, z, r) => list.filter(s => !s.wide && off(s, x, z) <= r), under = (x, z) => within(x, z, 0).map(s => all.get(s)), ready = s => s.state === 'ready', given = s => !s.stands && s.fails >= SETTLE_FAILS, tell = () => { for (const look of [...waits]) look(); };
  return {
    isReady: (x, z) => under(x, z).every(ready), isLoaded: (x, z) => under(x, z).every(s => ready(s) || given(s)),
    prioritize(x, z) { this.inTurn([[x, z]]); },
    /** The same for many spots [x, z], the first of them first. They are all asked for before the first line takes one, so the last ones do not fill the lines. */
    inTurn(spots) { let any = false; for (const [x, z] of [...spots].reverse()) { const out = under(x, z).filter(s => !ready(s)); if (!out.length) continue; any = true; asks++; for (const s of out) Object.assign(s, { asked: asks, want }); } if (any) wake(); },
    /**
     * The square under a spot, and those within `r` metres that are out, the nearest first, each tried at once: a promise of true when they are ready (or given up, where only plain ground stands), of false when the one under
     * the spot does not come: it fails while the device is `offline()`, or TRIES times where it is out. One beside the spot that does not come, or never came, holds nobody up. Null when the town is left (`end`).
     * `more`: the same errand as the last. `repeat`: nobody pressed for it, and one that failed is left to its wait (retryWait).
     */
    bring(x, z, r = 0, { offline = () => false, more = false, repeat = false } = {}) {
      if (!more) want++; for (const s of within(x, z, r)) all.get(s).want = want;
      const out = within(x, z, r).sort((a, b) => off(b, x, z) - off(a, x, z)).filter(q => off(q, x, z) === 0 || all.get(q).stands).map(s => all.get(s)).filter(s => !ready(s)), own = under(x, z);
      for (const s of out) { s.asked = ++asks; if (repeat && s.stands) continue; s.due = -Infinity; if (s.stands) s.fails = 0; } // a press begins to count anew, or its second try would wait longer after each
      const was = new Map(out.map(s => [s, s.fails])), lost = s => { const n = s.fails - was.get(s); return !ready(s) && (n > 0 && offline() || s.stands && (n >= TRIES || repeat && s.fails > 0 && s.due > now())); };
      return new Promise(done => {
        const look = () => { if (over) { waits.delete(look); done(null); return; } const no = own.some(s => was.has(s) && lost(s)); if (no || out.every(s => ready(s) || given(s) || lost(s))) { waits.delete(look); done(!no); } };
        look.needs = new Set(within(x, z, r).map(s => all.get(s))); waits.add(look); look(); if (waits.has(look)) wake();
      });
    },
    /** The visitor has left the town: nobody waits for it any longer. */
    end() { over = true; tell(); },
    /** `f` runs at each ask by name. */
    onAsk(f) { wake = f; },
    /** The next square to bring for a visitor at `eye`, which is 'loading' from now on: first one that someone waits for, the last ask before the others, then the nearest within `reach` metres; one that is out, within WALLS. Null when none is due. */
    next(eye, reach = Infinity) {
      let best = null, first = 0, near = Infinity; const t = now();
      for (const [square, s] of all) {
        if ((s.state !== 'queued' && s.state !== 'out') || s.due > t || s.asked < first) continue; const d = square.wide ? 0 : off(square, eye.x, eye.z);
        if (!s.asked && d >= Math.min(reach, s.stands ? WALLS : Infinity)) continue;
        if (!best || s.asked > first || d < near) { best = square; first = s.asked; near = d; }
      }
      if (best) all.get(best).state = 'loading'; return best;
    },
    came(square) { Object.assign(all.get(square), { state: 'ready', stands: true, fails: 0, asked: 0 }); tell(); },
    failed(square) { const s = all.get(square); s.state = s.stands ? 'out' : 'queued'; s.fails++; s.due = now() + retryWait(s.fails); tell(); },
    stands: square => all.get(square).stands,
    /** Whether a square that is out and failed to come back lies within `r` metres: a walker ends at its edge. */
    lostNear: (x, z, r) => within(x, z, r).some(q => { const s = all.get(q); return s.stands && !ready(s) && s.fails > 0; }),
    /** The network is back: no square waits any longer after its failures. */
    again() { for (const s of all.values()) s.due = -Infinity; },
    lend(square) { Object.assign(all.get(square), { state: 'out', fails: 0, due: -Infinity }); },
    /** The squares whose points nobody near one of the `eyes` needs, nor an errand that still waits for its others. */
    idle: (...eyes) => [...all].filter(([q, s]) => ready(s) && !(want && s.want === want) && ![...waits].some(w => w.needs.has(s)) && !q.wide && eyes.every(eye => off(q, eye.x, eye.z) > LET)).map(([q]) => q),
    /** The graphics context is lost, and with it what only the chip had: the squares that are out, and those that are not `whole(square)` in the page, have to come again. Returns them. */
    fell(whole = () => true) { const gone = [...all].filter(([q, s]) => s.stands && !(ready(s) && whole(q))); for (const [, s] of gone) Object.assign(s, { state: s.state === 'loading' ? 'loading' : 'queued', stands: false, due: -Infinity }); return gone.map(([q]) => q); },
    /** Whether each square stands, or has failed so often that nobody waits for it any more. */
    get settled() { return [...all.values()].every(s => s.stands || s.fails >= SETTLE_FAILS); },
    get left() { return [...all].filter(([, s]) => !s.stands).map(([square]) => square); },
  };
}

const GONE = new Error('the town is not wanted any more');
/**
 * Brings the `squares` of a place that is shown: `load`, `unpack`, `dress` and `add` one after the other for each, `lines` side by side, but the last two go through
 * `apart(job)`, which runs one job at a time, a picture between two: `dress(root, turn)` does each piece of its work in a `turn(job)`; one that is dressed and not wanted any more is dropped (`drop`). Before each step it waits for
 * `held()` (a promise, or null), so that nothing is done behind a film, and it ends when they are not `wanted()` any more. `eye()` and `reach()`: for squares.next. `rested()` runs when no square is on its way any more.
 * `missed(f)`: one that has never stood did not come, and waits for its next try.
 * For a square that stands and is out, `points(root, f)` puts those of the unpacked file back, in place of `dress` and `add`.
 * Returns the function that fills the lines: it is to be called when the visitor has moved, when a wait may be over and after a film.
 */
export function bringSquares(squares, { lines, held, wanted, eye, reach = () => Infinity, load, unpack, dress, add, drop, points, apart, rested = () => {}, missed = () => {} }) {
  let busy = 0; const go = async () => { while (held()) await held(); return wanted(); };
  async function bring(f) {
    let dressed = null; // a root that is dressed and does not stand yet: nobody else lets go of it
    try {
      if (!await go()) return; const data = await load(f);
      if (!await go()) return; const root = await unpack(data, f);
      if (squares.stands(f)) { await apart(async () => { if (!await go()) throw GONE; if (!squares.stands(f)) throw new Error('its picture is lost'); points(root, f); squares.came(f); }); return; }
      const turn = job => apart(async () => { if (!await go()) throw GONE; return job(); }); // one piece of the work, for one picture
      dressed = root; if (!await go()) throw GONE; // `dress` begins with work outside a turn
      await dress(root, turn); await turn(() => { dressed = null; add(root, f); squares.came(f); });
    } catch (e) { if (e !== GONE) { console.warn(e); squares.failed(f); if (!squares.stands(f)) missed(f); } } finally { if (dressed) drop(dressed); }
  }
  function fill() {
    while (busy < lines && !held() && wanted()) {
      const f = squares.next(eye(), reach()); if (!f) return;
      busy++; bring(f).then(() => { busy--; fill(); if (!busy) rested(); });
    }
  }
  return fill;
}
