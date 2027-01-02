// Pure. Unstick: nobody is held by the model. viewer/player.js feeds it each walking frame.
//
// Wedged: who pushes for HOLD seconds without getting anywhere is put back on the last open spot they stood on, never through a wall.
//   free (moving, or not pushing) -> pushing (pushing and within STILL metres of where the push began) ->
//   back (HOLD seconds of that: the answer is the newest kept spot at least GAP metres from here) -> free.
// A spot is kept when the walker, grounded, is SPACING metres from every kept one: a place they stood on freely. Who comes back to one makes it the newest.
//
// In doubt: who pushed for ROUND seconds and is still within ROAM metres, or is wedged with no spot to go back to, may be in a pocket: ground that
// one gets onto and not off again. The walker's own steps tell (createWays): they lead FAR metres away, or they end before that.

export const HOLD = 2;       // s of pushing without moving
export const STILL = 0.25;   // m: closer than this to where the push began counts as not moving
export const SPACING = 1;    // m between kept spots
export const GAP = 1.5;      // m: a spot this close to the stuck walker is part of the trap, not a way out
export const LEVEL = 1;      // m: a spot higher or lower than this is another storey (a roof, a deck), no way out for who is only wedged
export const KEEP = 24;      // spots kept, newest last
export const ROUND = 4;      // s of pushing within ROAM metres before the ways out are looked at
export const ROAM = 3;
export const FAR = 6;        // m from the walker: who gets there is not held
const CELL = 0.2, MOST = 1500; // m between the places looked at; a room with more of them is no pocket

/**
 * The unstick state: `update(t, x, y, z, { pushing, grounded })` each walking frame (t in seconds); returns
 * { x, y, z } once when the walker should be put back there, else null. `doubt`: the ways out are to be looked at; `settled()` after that.
 * `reset()` after a teleport.
 */
export function createUnstick() {
  let spots = [], since = null, from = null, doubt = false, round = null, pushed = 0, was = 0;
  const near = (a, x, y, z, far) => Math.hypot(a.x - x, a.z - z) < far && Math.abs(a.y - y) <= LEVEL;
  const settled = () => { doubt = false; round = null; pushed = 0; };
  return {
    update(t, x, y, z, { pushing, grounded }) {
      if (grounded) {
        const known = spots.findIndex(s => near(s, x, y, z, SPACING));
        if (known < 0) { spots.push({ x, y, z }); if (spots.length > KEEP) spots.shift(); } else if (known < spots.length - 1) spots.push(...spots.splice(known, 1));
      }
      if (!round || Math.hypot(x - round.x, z - round.z) > ROAM) { round = { x, z }; pushed = 0; doubt = false; } else if (pushing) pushed += t - was;
      was = t; if (pushed >= ROUND) doubt = true;
      if (!pushing || !grounded) { since = null; from = null; return null; }
      if (!from || Math.hypot(x - from.x, z - from.z) > STILL) { since = t; from = { x, z }; return null; }
      if (t - since < HOLD) return null;
      since = null; from = null;
      for (let i = spots.length - 1; i >= 0; i--) {
        const s = spots[i];
        if (Math.abs(s.y - y) <= LEVEL && Math.hypot(s.x - x, s.z - z) >= GAP) { spots = spots.slice(0, i + 1); return { ...s }; }
      }
      doubt = true; return null; // nowhere kept far enough: a fresh walker against a wall, or one in a pocket
    },
    settled,
    /** The newest kept spot that `held(x, y, z)` does not refuse, on this level (`y`) before another; the ones after it are forgotten. Null: none. */
    out(y, held) {
      const free = spots.filter(s => !held(s.x, s.y, s.z)), to = free.findLast(s => Math.abs(s.y - y) <= LEVEL) ?? free.at(-1) ?? null;
      spots = to ? free.slice(0, free.indexOf(to) + 1) : []; return to && { ...to };
    },
    reset() { spots = []; since = null; from = null; settled(); },
    get doubt() { return doubt; },
    get spots() { return spots.length; },
  };
}

/**
 * Where the steps of a walker lead from a start { x, y, z }. `step(from, dx, dz)`: the place { x, y, z } that a walker at `from` comes to, or null.
 * `look(busy)`: takes steps, from the farthest place first, until `busy()` says so after one; returns true when one lies FAR metres off (or there are too many for a pocket), false when
 * there are no more, null while it is not known. `holds(x, y, z)`: whether the place is one of them.
 */
export function createWays({ x: x0, y: y0, z: z0 }, step) {
  const seen = new Set(), open = [], name = (x, y, z) => `${Math.round(x / CELL)},${Math.round(y / 0.5)},${Math.round(z / CELL)}`;
  const off = p => Math.hypot(p.x - x0, p.z - z0);
  const add = ({ x, y, z }) => { const n = name(x, y, z); if (!seen.has(n)) { seen.add(n); open.push({ x, y, z, off: off({ x, z }) }); } };
  add({ x: x0, y: y0, z: z0 });
  let at = null, way = 0; // the place whose steps are taken, and the next of its eight
  return {
    look(busy = () => false) {
      do {
        if (!at) {
          if (!open.length) return false;
          if (seen.size > MOST) return true;
          let far = 0; for (let i = 1; i < open.length; i++) if (open[i].off > open[far].off) far = i;
          [at] = open.splice(far, 1); way = 0; if (at.off >= FAR) return true;
        }
        const to = step(at, Math.cos(way * Math.PI / 4) * CELL, Math.sin(way * Math.PI / 4) * CELL); if (to) add(to);
        if (++way === 8) at = null;
      } while (!busy());
      return null;
    },
    holds(x, y, z) { for (const a of [0, -CELL, CELL]) for (const b of [0, -CELL, CELL]) for (const c of [0, -0.5, 0.5]) if (seen.has(name(x + a, y + c, z + b))) return true; return false; },
    get places() { return seen.size; },
  };
}
