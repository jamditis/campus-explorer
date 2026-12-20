// Downloads the first view does without. On the lite profile they wait until the visitor stands on the campus or the
// opening view needs them (viewer/ui.js, scene:ready), so a slow phone's wire carries the start square first.
// No DOM and no three.

/**
 * `run(fn)` calls `fn` now, or when the hold opens if it is closed. `open()` runs what waits, in the order it came. What
 * was asked for with `first` goes ahead, and the rest, with all that is asked for meanwhile, follows once the promises
 * it returned have settled: the ground in view has the wrong colour until its maps are in.
 * `close()` holds again (the campus is loaded a second time).
 */
export function createHold(closed = false) {
  let waiting = closed ? [] : null, ahead = null; // ahead: what goes first is running, the rest still waits
  return {
    run(fn, first = false) { if (waiting && !(ahead && first)) waiting.push({ fn, first }); else fn(); },
    close() { waiting ??= []; ahead = null; },
    open() {
      if (!waiting || ahead) return;
      const release = () => { const w = waiting; waiting = ahead = null; for (const x of w) x.fn(); };
      const lead = waiting.filter(x => x.first); if (!lead.length) { release(); return; }
      waiting = waiting.filter(x => !x.first);
      const mine = ahead = Promise.allSettled(lead.map(x => x.fn()));
      mine.then(() => { if (ahead === mine) release(); });
    },
    get closed() { return waiting !== null; },
  };
}
