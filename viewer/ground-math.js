// Walkable ground: the one rule every ground-height lookup in the viewer goes through (world.groundAt). The walker's
// own collision (player.js tryStep and the fall) stays on world.raycast: it stands on whatever it touches.
// No imports, so node --test can run it without three.

/** A surface steeper than this (normal y below it, about 63 degrees) is a wall or a bank, not ground. The walker's own limit. */
export const FLAT = 0.45;
/** A walker climbs at most this much between two nearby ground reads (curbs, steps, a steep path over 2 m). */
export const CLIMB = 1.5;
const TREE = /^(Tree_|T_)/;

/**
 * Can a person stand on this hit? `ny`: the world normal's y, facing the ray. `name`: the mesh name.
 * `cat`: the material category (look.js). Trees never: their bark and branches are colliders (you walk
 * around the trunk), but a ray down through a crown hits branches metres over the path.
 */
export function walkable({ ny, name = '', cat = '' }) {
  return ny >= FLAT && cat !== 'bark' && !TREE.test(name);
}

/**
 * Height of the first walkable surface straight down from `top`, or null. `cast(top)` returns the first
 * surface below that height as { y, ny, name, cat } or null. Surfaces that are not walkable are passed
 * through: the next cast starts just under them. At most `tries` casts.
 */
export function scanDown(cast, top, tries = 8) {
  for (let i = 0; i < tries; i++) {
    const h = cast(top);
    if (!h) return null;
    if (walkable(h)) return h.y;
    top = h.y - 0.05;
  }
  return null;
}
