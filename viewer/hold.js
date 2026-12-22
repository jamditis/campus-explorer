// Downloads the first view does without. On the lite profile they wait until the visitor stands on the campus or the
// opening view needs them (viewer/ui.js, scene:ready), so a slow phone's wire carries the start square first.
// No DOM and no three.

/**
 * `run(fn)` calls `fn` now, or when the hold opens if it is closed. `open()` runs what waits, in the order it came. What
 * was asked for with `first`, before or while that goes on, goes ahead, and the rest follows once every promise it returned
 * has settled: the ground in view has the wrong colour until its maps are in.
 * `close()` holds again (the campus is loaded a second time).
 */
export function createHold(closed = false) {
  let waiting = closed ? [] : null, ahead = null; // ahead: how much of what goes first is still running (`left`)
  const release = () => { const w = waiting; waiting = ahead = null; for (const x of w) x.fn(); };
  const lead = (fn) => {
    const mine = ahead, settled = () => { if (--mine.left === 0 && ahead === mine) release(); };
    mine.left++; Promise.resolve(fn()).then(settled, settled);
  };
  return {
    run(fn, first = false) { if (!waiting) fn(); else if (ahead && first) lead(fn); else waiting.push({ fn, first }); },
    close() { waiting ??= []; ahead = null; },
    open() {
      if (!waiting || ahead) return;
      const go = waiting.filter(x => x.first); if (!go.length) { release(); return; }
      waiting = waiting.filter(x => !x.first); ahead = { left: 0 };
      for (const x of go) lead(x.fn);
    },
    get closed() { return waiting !== null; },
  };
}
