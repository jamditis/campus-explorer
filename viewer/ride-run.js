// The clock of a train ride (ride-loop.js): one picture for each frame of the screen from play() to end(). No DOM, so that it
// runs in a worker (ride-worker.js) and on the page (ride-host.js).
export function createRun(loop, { frame = f => requestAnimationFrame(f), now = () => performance.now() } = {}) {
  const none = () => ({ frames: 0, longest: 0, over50: 0, over100: 0, when: [] }); let from = 0, on = false, last = 0, ride = 0, long = none(); // when: [ms into the ride, ms long] of those over 50 ms, the first 20
  function next(mine) {
    if (!on || mine !== ride) return; // a picture that an earlier ride asked for
    const t = now(); if (last) { const d = t - last; long.frames++; long.longest = Math.max(long.longest, Math.round(d)); if (d > 50 && ++long.over50 <= 20) long.when.push([Math.round(t - from), Math.round(d)]); if (d > 100) long.over100++; }
    last = t; loop.draw(t - from); frame(() => next(mine));
  }
  return {
    /** `leave`: from open doors, which close on what lies behind the canvas. */
    play({ leave = false } = {}) { if (on) return; on = true; if (leave) loop.depart(); from = now(); last = 0; next(++ride); },
    resize({ width, height, dpr }) { loop.resize(width, height, dpr); },
    relight(how) { loop.relight(how); },
    brake() { loop.brake(); },
    arrive: () => loop.arrive(),
    /** The pictures since play(): how many, the longest time between two (ms), and how many took longer than 50 and 100 ms. */
    stats: () => ({ ...long, ...loop.info?.() }),
    /** Until the next play(): nothing is drawn. */
    rest() { on = false; long = none(); loop.rest(); },
    end() { on = false; loop.dispose(); },
  };
}
