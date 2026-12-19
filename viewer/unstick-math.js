// Pure. Unstick: a walker who pushes for HOLD seconds without getting anywhere is put back on the last open spot it
// stood on, never moved through a wall. viewer/player.js feeds it each walking frame.
//
// States: free (moving, or not pushing) -> pushing (pushing and within STILL metres of where the push began) ->
// back (HOLD seconds of that: the answer is the newest kept spot at least GAP metres from here) -> free.
// A spot is kept when the walker, grounded, has moved SPACING metres from the last kept one: a place it stood on
// freely, so going back there cannot cross anything.

export const HOLD = 2;       // s of pushing without moving
export const STILL = 0.25;   // m: closer than this to where the push began counts as not moving
export const SPACING = 1;    // m between kept spots
export const GAP = 1.5;      // m: a spot this close to the stuck walker is part of the trap, not a way out
export const LEVEL = 1;      // m: a spot higher or lower than this is another storey (a roof, a deck), never a way out
export const KEEP = 12;      // spots kept, newest last

/**
 * The unstick state: `update(t, x, y, z, { pushing, grounded })` each walking frame (t in seconds); returns
 * { x, y, z } once when the walker should be put back there, else null. `reset()` after a teleport.
 */
export function createUnstick() {
  let spots = [], since = null, from = null;
  return {
    update(t, x, y, z, { pushing, grounded }) {
      const last = spots[spots.length - 1];
      if (grounded && (!last || Math.hypot(x - last.x, z - last.z) >= SPACING)) {
        spots.push({ x, y, z });
        if (spots.length > KEEP) spots.shift();
      }
      if (!pushing || !grounded) { since = null; from = null; return null; }
      if (!from || Math.hypot(x - from.x, z - from.z) > STILL) { since = t; from = { x, z }; return null; }
      if (t - since < HOLD) return null;
      since = null; from = null;
      for (let i = spots.length - 1; i >= 0; i--) {
        const s = spots[i];
        if (Math.abs(s.y - y) <= LEVEL && Math.hypot(s.x - x, s.z - z) >= GAP) { spots = spots.slice(0, i + 1); return { ...s }; }
      }
      return null; // nowhere kept far enough: stay (a fresh walker against a wall)
    },
    reset() { spots = []; since = null; from = null; },
    get spots() { return spots.length; },
  };
}
