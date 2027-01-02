// The clock of a train ride (ride-loop.js): one picture for each frame of the screen from play() to end(). No DOM, so that it
// runs in a worker (ride-worker.js) and on the page (ride-host.js).
export function createRun(loop, { frame = f => requestAnimationFrame(f), now = () => performance.now() } = {}) {
  let from = 0, on = false, last = 0; const long = { frames: 0, longest: 0, over50: 0, over100: 0 };
  function next() {
    if (!on) return;
    const t = now(); if (last) { const d = t - last; long.frames++; long.longest = Math.max(long.longest, Math.round(d)); if (d > 50) long.over50++; if (d > 100) long.over100++; }
    last = t; loop.draw(t - from); frame(next);
  }
  return {
    /** `leave`: from open doors, which close on what lies behind the canvas. */
    play({ leave = false } = {}) { if (on) return; on = true; if (leave) loop.depart(); from = now(); last = 0; next(); },
    resize({ width, height, dpr }) { loop.resize(width, height, dpr); },
    relight(how) { loop.relight(how); },
    brake() { loop.brake(); },
    arrive: () => loop.arrive(),
    /** The pictures since play(): how many, the longest time between two (ms), and how many took longer than 50 and 100 ms. */
    stats: () => ({ ...long, ...loop.info?.() }),
    end() { on = false; loop.dispose(); },
  };
}
