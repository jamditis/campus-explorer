// Tile load order. Pure: no imports, no DOM.
// Tile centres are [x, z] in three.js viewer metres (x east, -z grid north); each tile is a
// TILE_SIZE square around its centre.

/** Edge length of a tile square, metres. */
export const TILE_SIZE = 160;

const HALF = TILE_SIZE / 2;
// Ahead-of-viewer weighting for the tie-break key: 0.7x straight ahead, 1.3x straight behind.
const AHEAD_WEIGHT = 0.3;

function hasCentre(tile) {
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

/** Interior and exterior detail tiles follow the base tiles of the squares they reach. */
function followsGround(tile) {
  return tile.interior || tile.overlay;
}

/**
 * The centred tiles a view shows, interiors left out: those with a square for which `sees(minX, minZ, maxX, maxZ)`
 * is true (world.js passes the camera frustum). What the first view needs before the loading overlay lifts.
 */
export function tilesInView(tiles, sees) {
  return tiles.filter(t => hasCentre(t) && !t.interior
    && squaresOf(t).some(c => sees(c[0] - HALF, c[1] - HALF, c[0] + HALF, c[1] + HALF)));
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
 * each followed by any interior and exterior detail tiles that reach its square. Base tiles in `first` (tiles asked
 * for by name) come before the nearest and take their places within `count`.
 */
export function nearestTiles(tiles, focus, count, first = []) {
  if (!Array.isArray(tiles)) return [];
  const n = count === Infinity ? Infinity : Number.isFinite(count) ? Math.max(0, Math.floor(count)) : 0;
  const key = ([x, z]) => `${x},${z}`;
  const riders = new Map();
  for (const t of tiles) {
    if (!hasCentre(t) || !followsGround(t)) continue;
    for (const c of squaresOf(t)) {
      const k = key(c);
      if (!riders.has(k)) riders.set(k, []);
      riders.get(k).push(t);
    }
  }
  const out = [], taken = new Set(), bases = tiles.filter((t) => hasCentre(t) && !followsGround(t)), asked = new Set(first);
  const order = [...bases.filter((t) => asked.has(t)), ...orderTiles(bases.filter((t) => !asked.has(t)), focus)];
  for (const t of order.slice(0, n)) {
    out.push(t);
    for (const r of riders.get(key(t.center)) ?? []) if (!taken.has(r)) { taken.add(r); out.push(r); }
  }
  return out;
}

/**
 * Tiles needed before the view is shown: every no-centre 'skirt.glb', then the `count`
 * nearest centred tiles to focus = { x, z } (viewer metres), the one containing it first,
 * with their detail tiles (nearestTiles).
 */
export function firstBatch(tiles, focus, count) {
  if (!Array.isArray(tiles)) return [];
  const skirts = tiles.filter((t) => !hasCentre(t) && isSkirt(t));
  return skirts.concat(nearestTiles(tiles, focus, count));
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
 * Union of the centred tiles' squares in viewer metres (x east, z south), or null when
 * there are none.
 */
export function boundsOf(tiles) {
  if (!Array.isArray(tiles)) return null;
  let b = null;
  for (const t of tiles) {
    if (!hasCentre(t)) continue;
    const [cx, cz] = t.center;
    if (!b) b = { minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity };
    b.minX = Math.min(b.minX, cx - HALF);
    b.maxX = Math.max(b.maxX, cx + HALF);
    b.minZ = Math.min(b.minZ, cz - HALF);
    b.maxZ = Math.max(b.maxZ, cz + HALF);
  }
  return b;
}
