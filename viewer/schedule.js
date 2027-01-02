// Tile load order. Pure: no DOM.
// Tile centres are [x, z] in three.js viewer metres (x east, -z grid north); each tile is a
// TILE_SIZE square around its centre.

import { ROUGH } from './square-math.js';

/** Edge length of a tile square, metres. */
export const TILE_SIZE = 160;

const HALF = TILE_SIZE / 2;
// Ahead-of-viewer weighting for the tie-break key: 0.7x straight ahead, 1.3x straight behind.
const AHEAD_WEIGHT = 0.3;

export function hasCentre(tile) {
  const c = tile && tile.center;
  return Array.isArray(c) && c.length >= 2 && Number.isFinite(c[0]) && Number.isFinite(c[1]);
}

/** The far-field skirt (`skirt.glb`, or its light version `lite/skirt.glb`). */
export function isSkirt(tile) {
  const file = tile && typeof tile.file === 'string' ? tile.file : '';
  return file === 'skirt.glb' || file.endsWith('/skirt.glb');
}

function contains(tile, x, z) {
  return Math.abs(x - tile.center[0]) <= HALF && Math.abs(z - tile.center[1]) <= HALF;
}

function unitDir(dir) {
  if (!dir || !Number.isFinite(dir.x) || !Number.isFinite(dir.z)) return null;
  const len = Math.hypot(dir.x, dir.z);
  return len > 0 ? { x: dir.x / len, z: dir.z / len } : null;
}

/** Centres of the squares a tile covers: its manifest `squares` if present, else its own square. */
function squaresOf(tile) {
  return Array.isArray(tile.squares) && tile.squares.length ? tile.squares : [tile.center];
}

/** Interior and exterior detail tiles, and a square's shrub leaves (`late`), follow the base tiles of their squares. */
function followsGround(tile) {
  return tile.interior || tile.overlay || tile.late;
}

/** The squares ([x, z] centres, each once) of the centred ground tiles for which `isIn(tile)` is false. */
export function missingSquares(tiles, isIn) {
  const out = new Map();
  for (const t of tiles) if (hasCentre(t) && !followsGround(t) && !isIn(t)) for (const c of squaresOf(t)) out.set(`${c[0]},${c[1]}`, c);
  return [...out.values()];
}

/**
 * Whether a walker at (x, z) stands without `tile`: the site build found nothing of it to see from its `clear` circle
 * [x, z, radius], round the walk's start (tools/web-export/start_cut.mjs).
 */
export function clearOf(tile, x, z) {
  return !!tile.clear && Math.hypot(x - tile.clear[0], z - tile.clear[1]) <= tile.clear[2];
}

export const UNDERFOOT = 45; // metres round a walker in which the ground and the walls are built before the first step (player.js teleport)
/**
 * Whether a walker at (x, z) waits for `tile`, one of those that list this square: it is a tile of the square itself, or its
 * meshes come near. `box`: [x0, z0, x1, z1] round them (manifest.py); without one the list of squares decides.
 */
export function underfoot(tile, x, z) {
  return !tile.box || contains(tile, x, z) || boxAway(tile.box, x, z) <= UNDERFOOT;
}
/**
 * Whether the first picture of a walker at (x, z) who looks toward `face` can show `tile`: some of its box lies within `half` (radians)
 * to either side of that line, or within 30 m of the walker, who can turn round at once. Without a box or a face it counts as shown.
 */
export function inFront(tile, { x, z, face }, half) {
  const b = tile.box; if (!b || !face || half > 1.4 || boxAway(b, x, z) <= 30) return true;
  const way = Math.atan2(face.z - z, face.x - x), off = (px, pz) => { const a = Math.atan2(pz - z, px - x) - way; return Math.abs(Math.atan2(Math.sin(a), Math.cos(a))); };
  for (let i = 0; i <= 8; i++) { const u = b[0] + (b[2] - b[0]) * i / 8, v = b[1] + (b[3] - b[1]) * i / 8; if (Math.min(off(u, b[1]), off(u, b[3]), off(b[0], v), off(b[2], v)) <= half) return true; }
  return false;
}
/** Metres over the ground from (x, z) to a box [x0, z0, x1, z1]; 0 inside it. */
export const boxAway = (b, x, z) => Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - z, 0, z - b[3]));

/**
 * The centred tiles a view shows, interiors left out: those with a square for which `sees(minX, minZ, maxX, maxZ)`
 * is true (world.js passes the camera frustum). What the first view needs before the loading overlay lifts.
 */
export function tilesInView(tiles, sees) {
  return tiles.filter(t => hasCentre(t) && !t.interior
    && squaresOf(t).some(c => sees(c[0] - HALF, c[1] - HALF, c[0] + HALF, c[1] + HALF)));
}

/**
 * The tiles of `seen` for which `shown(tile)` is false, each as { file, state, fails, got, bytes, square, urgent }:
 * `square` is { off, in, fails } of its square, the pixels that it is drawn off, its levels in memory and how often one of
 * them failed, or null; `urgent` is `isUrgent(tile)`. What still holds the first view, for a failure message (#620).
 */
export function waitingTiles(seen, shown, isUrgent = () => false) {
  return seen.filter(t => !shown(t)).map(t => ({
    file: t.file, state: t.state, fails: t.fails ?? 0, got: t.got ?? 0, bytes: t.bytes, urgent: isUrgent(t),
    square: t.square ? { off: t.square.rough, in: t.square.files.filter(f => f.root).map(f => f.k), fails: Math.max(...t.square.files.map(f => f.fails ?? 0)) } : null,
  }));
}

/**
 * Whether a tile in view no longer holds the first view (world.viewState). Its square is drawn at most ROUGH pixels off (`square.rough`:
 * where a cell is in view), or the tile or a level of the square has failed `settle` times in a row (a waiter goes ahead over a
 * hole then). A tile of no square is in, or has failed so often. A square's shrub leaves (`late`, tools/web-export/leaves.mjs) never
 * hold it: they load after everything else, and on a slow page that file alone took over 30 s (#620), so the opening
 * picture lifts first and the hedges fill in after.
 */
export function shownInView(t, settle) {
  if (t.late || (t.fails ?? 0) >= settle) return true;
  return t.square ? t.square.rough <= ROUGH || t.square.files.some(f => (f.fails ?? 0) >= settle) : t.state === 'ready';
}

/**
 * Distance in metres on the ground plane (x, z in viewer metres) from a point to the nearest of
 * a tile's squares; 0 when the point is inside or on the edge of one. Infinity for a tile with no centre.
 */
export function squareDistance(tile, x, z) {
  if (!hasCentre(tile)) return Infinity;
  let best = Infinity;
  for (const c of squaresOf(tile)) {
    const dx = Math.max(Math.abs(x - c[0]) - HALF, 0);
    const dz = Math.max(Math.abs(z - c[1]) - HALF, 0);
    best = Math.min(best, Math.hypot(dx, dz));
  }
  return best;
}

/**
 * Load order for tiles. focus = { x, z } in viewer metres; dir = unit view direction
 * { x, z } on the ground plane, or null. No-centre tiles first in manifest order, then the
 * tile containing the focus, then nearest square first with tiles ahead winning ties.
 * Returns a new array; equal keys keep manifest order.
 */
export function orderTiles(tiles, focus, dir = null) {
  if (!Array.isArray(tiles)) return [];
  const fx = focus && Number.isFinite(focus.x) ? focus.x : 0;
  const fz = focus && Number.isFinite(focus.z) ? focus.z : 0;
  const d = unitDir(dir);
  const plain = [];
  const keyed = [];
  tiles.forEach((tile, index) => {
    if (!hasCentre(tile)) {
      plain.push(tile);
      return;
    }
    const tx = tile.center[0] - fx;
    const tz = tile.center[1] - fz;
    const centreDist = Math.hypot(tx, tz);
    let tie = centreDist;
    if (d && centreDist > 0) {
      const cos = (tx * d.x + tz * d.z) / centreDist;
      tie = centreDist * (1 - AHEAD_WEIGHT * cos);
    }
    keyed.push({
      tile,
      index,
      inside: contains(tile, fx, fz) ? 0 : 1,
      // Round to 1 cm so float noise does not hide genuine ties from the tie-break.
      dist: Math.round(squareDistance(tile, fx, fz) * 100),
      tie,
    });
  });
  keyed.sort((a, b) => a.inside - b.inside || a.dist - b.dist || a.tie - b.tie || a.index - b.index);
  return plain.concat(keyed.map((k) => k.tile));
}

/**
 * The `count` nearest centred base tiles to focus = { x, z } (viewer metres), in load order,
 * each followed by any interior and exterior detail tiles that reach its square. An exterior detail tile whose own
 * square has no base tile is the ground there (the US 46 interchange, past the campus's tiles), so it counts as a
 * base tile itself: as a rider only, a phone would never load it, and nobody could walk on it.
 */
export function nearestTiles(tiles, focus, count) {
  if (!Array.isArray(tiles)) return [];
  const n = count === Infinity ? Infinity : Number.isFinite(count) ? Math.max(0, Math.floor(count)) : 0;
  const key = ([x, z]) => `${x},${z}`;
  const riders = new Map(), based = new Set(tiles.filter((t) => hasCentre(t) && !followsGround(t)).map((t) => key(t.center)));
  const ground = (t) => !followsGround(t) || (t.overlay && !based.has(key(t.center)));
  for (const t of tiles) {
    if (!hasCentre(t) || !followsGround(t)) continue;
    for (const c of squaresOf(t)) {
      const k = key(c);
      if (!riders.has(k)) riders.set(k, []);
      riders.get(k).push(t);
    }
  }
  const out = [], taken = new Set();
  for (const t of orderTiles(tiles.filter((t) => hasCentre(t) && ground(t)), focus).slice(0, n)) {
    if (!taken.has(t)) { taken.add(t); out.push(t); }
    for (const r of riders.get(key(t.center)) ?? []) if (!taken.has(r)) { taken.add(r); out.push(r); }
  }
  return out;
}

/**
 * The files whose list of squares goes on more than two squares past their own: no building is that long, so the list is
 * wrong (manifest.py). squareDistance is 0 on every listed square, so a walker who is set down on any of them waits for
 * such a tile (world.isLoaded). CI holds this at none (tools/ci/phone_tiles.mjs).
 */
export function reachesTooFar(tiles) {
  const far = 2.5 * TILE_SIZE;
  return tiles.filter((t) => hasCentre(t) && squaresOf(t).some(([x, z]) => Math.max(Math.abs(x - t.center[0]), Math.abs(z - t.center[1])) > far)).map((t) => t.file);
}

/**
 * Tiles needed before the view is shown: every no-centre 'skirt.glb', then the `count`
 * nearest centred tiles to focus = { x, z } (viewer metres), the one containing it first,
 * with their detail tiles (nearestTiles), of which a walker who starts there waits for some only (underfoot, clearOf): the
 * levels of the squares draw the rest until it comes. `stay`: the batch keeps them all, for nothing loads
 * after it until the visitor asks (data saver), or the visit opens on a shared view, whose camera can stand anywhere.
 */
export function firstBatch(tiles, focus, count, { stay = false } = {}) {
  if (!Array.isArray(tiles)) return [];
  const skirts = tiles.filter((t) => !hasCentre(t) && isSkirt(t));
  const { x, z } = focus ?? {}, waits = (t) => !clearOf(t, x, z) && underfoot(t, x, z);
  return skirts.concat(nearestTiles(tiles, focus, count).filter((t) => !t.late && (stay || waits(t))));
}

/**
 * The centred tile whose square contains the point (x, z in viewer metres), or null.
 * A point on a shared edge goes to the first such tile in manifest order.
 */
export function tileAt(tiles, x, z) {
  if (!Array.isArray(tiles) || !Number.isFinite(x) || !Number.isFinite(z)) return null;
  return tiles.find((t) => hasCentre(t) && contains(t, x, z)) || null;
}

/**
 * Where the campus and its streets end toward the highway, viewer metres (x east, z south). US 46 is modelled on past this,
 * to the edge of the near land, so that no road ends in sight. Tiles out there stream in like any other, but they are not
 * part of the campus that the overview and the flight limit are measured round.
 */
export const FRAME = { x1: 1120, z0: -1600 };
export const inFrame = t => hasCentre(t) && t.center[0] < FRAME.x1 && t.center[1] > FRAME.z0;

/**
 * Union of the squares of the centred tiles inside FRAME in viewer metres (x east, z south), or null when
 * there are none.
 */
export function boundsOf(tiles) {
  if (!Array.isArray(tiles)) return null;
  let b = null;
  for (const t of tiles) {
    if (!inFrame(t)) continue;
    const [cx, cz] = t.center;
    if (!b) b = { minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity };
    b.minX = Math.min(b.minX, cx - HALF);
    b.maxX = Math.max(b.maxX, cx + HALF);
    b.minZ = Math.min(b.minZ, cz - HALF);
    b.maxZ = Math.max(b.maxZ, cz + HALF);
  }
  return b;
}
