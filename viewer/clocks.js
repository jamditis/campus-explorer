// The clocks on the campus's towers show the time the campus shows (app.time): the real time, a chosen one, the default
// afternoon or the film's. The build marks each hand: a node named CLOCK_<clock>_hour or CLOCK_<clock>_minute, standing
// at twelve, with extras `clock` (viewer/clocks-math.js). This module finds the hands in every tile that loads and turns
// them when the tile arrives and at each 'sun' event. Nothing runs per frame. A hand is no obstacle (world.js leaves it
// out of collision) and casts no shadow (look.js).
import { handAngles, handFrom, handTurn } from './clocks-math.js';

/** @param app the shared app object (docs/VIEWER.md) */
export function createClocks(app) {
  const hands = new Map(); // node -> { hand, root, base (its world matrix at twelve), parentInv }
  let at = null; // where the hands stand: { hour, minute }

  function pose(o, h) {
    o.matrix.fromArray(handTurn(h.hand, at[h.hand.hand])).premultiply(h.parentInv).multiply(h.base); // local = parent⁻¹ · turn · world at twelve
    o.updateMatrixWorld(true);
  }
  function add(root) {
    root.updateMatrixWorld(true);
    root.traverse(o => {
      const hand = o.name.startsWith('CLOCK_') && handFrom(o.userData.clock); if (!hand) return;
      o.matrixAutoUpdate = false;
      hands.set(o, { hand, root, base: o.matrixWorld.clone(), parentInv: o.parent.matrixWorld.clone().invert() });
    });
    if (!hands.size) return;
    at = handAngles(app.time.date);
    for (const [o, h] of hands) pose(o, h);
  }
  function turn() {
    if (!hands.size) return;
    const to = handAngles(app.time.date);
    if (to.hour === at.hour && to.minute === at.minute) return;
    at = to;
    for (const [o, h] of hands) pose(o, h);
    app.invalidate();
  }
  app.on('tile', ({ tile }) => add(tile.root));
  app.on('sun', turn);
  app.on('scene:start', () => hands.clear());
  return {
    /** The hands under `root`, which is no tile: the ride's Newark (ride.js). */
    add,
    /** How many clocks are in memory. */
    get count() { return new Set([...hands.values()].map(h => h.hand.id)).size; },
    /** Forget the hands of a tile that was dropped from memory (world.js release, with the root itself). */
    forget(root) { for (const [o, h] of hands) if (h.root === root) hands.delete(o); },
  };
}
