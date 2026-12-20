// Downloads the first view does without. On the lite profile they wait until the visitor stands on the campus or the
// opening view needs them (viewer/ui.js, scene:ready), so a slow phone's wire carries the start square first.
// No DOM and no three.

/**
 * `run(fn)` calls `fn` now, or when the hold opens if it is closed. `open()` runs what waits, in the order it came. What
 * was asked for with `first` goes ahead, and the rest follows once the promises it returned have settled: the ground in
 * view has the wrong colour until its maps are in;
 * `close()` holds again (the campus is loaded a second time).
 */
export function createHold(closed = false) {
  let waiting = closed ? [] : null;
  return {
    run(fn, first = false) { if (waiting) waiting.push({ fn, first }); else fn(); },
    close() { waiting ??= []; },
    open() { 
      const w = waiting ?? []; waiting = null;
      const ahead = w.filter(x => x.first).map(x => x.fn()), rest = () => { for (const x of w) if (!x.first) x.fn(); };
      if (ahead.length) Promise.allSettled(ahead).then(rest); else rest();
    },
    get closed() { return waiting !== null; },
  };
}
