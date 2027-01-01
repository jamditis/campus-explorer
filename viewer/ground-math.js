// Walkable ground: the one rule every ground-height lookup in the viewer goes through (world.groundAt). The walker's
// own collision (player.js tryStep and the fall) stays on world.raycast: it stands on whatever it touches.
// No imports, so node --test can run it without three.

/** A surface steeper than this (normal y below it, about 63 degrees) is a wall or a bank, not ground. The walker's own limit. */
export const FLAT = 0.45;
/** A walker climbs at most this much between two nearby ground reads (curbs, steps, a steep path over 2 m). */
export const CLIMB = 1.5;
/** Rise per metre of the steepest walkable surface (normal y FLAT): about 2. */
export const STEEPEST = Math.tan(Math.acos(FLAT));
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
 * What was built and is no land, by the exporter's names: the scripted builds except their ground (the foot of a wall sunk into
 * the land is walkable from above), the far houses and the solid boxes of the props. Every other name counts as land.
 */
export const BUILT = /^(SW_(?!ground_)|far_houses|prop_solids)/;
/**
 * In a town only what is named here is land (tools/town/bloomfield's names): it has no ground under its buildings, so a roof
 * or a wall taken for land would lift the view onto it. Where nothing named here lies, the town's net of heights tells.
 */
export const TOWN_LAND = /^BF_(city_lawn|SW_asphalt|drive_|walk_|sidewalk|far_(lawn|road|green)|herringbone_|lot_|bed_|paving_|paver_|slab_|track_ballast|freeway_|setts_|platform_(asphalt|concrete)|kerb|lane_|court_|yard_turf|lawn_|abutment_grass|forecourt_)/;
/** Metres a point can be under a sheet of land and still count as over it: a second sheet can lie just below. */
export const SUNK = 1;
/** Two sheets of land closer than this have no room between them: one ground. A deck or a bridge stands higher. */
export const LAYER = 3;

/**
 * The land under a point at height `y`, from the heights of the land sheets over one spot, highest first. The highest
 * sheet that the point is over (SUNK under it still counts), else the lowest; sheets that lie close over that
 * one are the same ground. null where there is no land.
 */
export function landIn(heights, y) {
  let i = heights.findIndex(h => h <= y + SUNK);
  if (i < 0) i = heights.length - 1;
  while (i > 0 && heights[i - 1] - heights[i] < LAYER) i--;
  return heights[i] ?? null;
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

/**
 * The ground at a point `run` metres on from a walker at height `y`. `read(fromY)` is world.groundAt at that
 * point. First from CLIMB over `y`, which keeps a roof, a wall top or a canopy out of reach. A walkable slope can
 * rise STEEPEST per metre, more than CLIMB over a long run: when that read finds nothing, or a surface lower than
 * any slope could fall in that run (the ray started under the slope and went through it), read again from over
 * the top of the steepest rise. A surface that read finds higher than any slope or step could rise in the run is
 * a roof or a deck over the point: the ground is under it.
 */
export function groundAhead(read, y, run) {
  const reach = run * STEEPEST, g = read(y + CLIMB);
  if (g !== null && g >= y - reach - CLIMB) return g;
  let h = read(y + CLIMB + reach);
  if (h !== null && h > y + Math.max(reach, CLIMB)) h = read(h - 0.05);
  return h ?? g;
}

/** Every walkable surface straight down from `top`, highest first (ground, deck levels, floors, stair landings). */
export function surfacesDown(cast, top, tries = 24) {
  const out = [];
  for (let i = 0; i < tries; i++) {
    const h = cast(top);
    if (!h) break;
    if (walkable(h)) out.push(h.y);
    top = h.y - 0.05;
  }
  return out;
}

/** A level this far (metres) from the walker's feet is another storey or deck, not the slope between two GPS fixes. */
export const STOREY = 2.5;

/**
 * Height to read the ground ahead from while follow me glides the walker. `feet`: the walker's height. `level`:
 * the level follow me chose by the phone's altitude, or null. Another storey: read from it, so the walker moves
 * onto that floor or deck. The same storey: from the higher of the two, so a slope between fixes is never read
 * from under the ground.
 */
export function glideFrom(feet, level) {
  if (level === null || !Number.isFinite(level)) return feet;
  return Math.abs(level - feet) > STOREY ? level : Math.max(feet, level);
}
