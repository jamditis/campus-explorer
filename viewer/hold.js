// Downloads the first view does without. On the lite profile they wait until the visitor stands on the campus or the
// opening view needs them (viewer/ui.js, scene:ready), so a slow phone's wire carries the start square first.
// No DOM and no three.

/**
 * `run(fn)` calls `fn` now, or when the hold opens if it is closed. `open()` runs what waits, in the order it came;
 * `close()` holds again (the campus is loaded a second time).
 */
export function createHold(closed = false) {
  let waiting = closed ? [] : null;
  return {
    run(fn) { if (waiting) waiting.push(fn); else fn(); },
    close() { waiting ??= []; },
    open() { const w = waiting ?? []; waiting = null; for (const fn of w) fn(); },
    get closed() { return waiting !== null; },
  };
}
