// Where a yard tree (ground_far.mjs) may not stand, pure and tested (tests/yard_clear.test.mjs).
// The campus tiles are drawn with their own trees, so a yard tree never stands on them: every triangle of a model tile
// is painted, by kind, into a CELL m grid, and a tree is refused when a kind lies under it. Kinds a crown must not
// hang over (a pitch or court, water, a building or any other structure) are tested over the crown's radius; kinds a
// tree may lean over but not stand in (roads and parking, paths, the campus's own ground) at its trunk. Off the campus,
// the land-cover map (landcover.py) refuses paved ground (roads, parking, commercial and industrial land: grey) at the
// trunk and water over the crown.
export const CELL = 2, TRUNK = 1; // metres
/** In the order a refused tree is counted under; `crown`: tested over the crown, otherwise at the trunk. */
export const KINDS = [
  { name: 'pitch', crown: true, re: /pitch|soccer|football|turf|court|stadium|athletic|track|infield|diamond|tennis|basketball|sport/i },
  { name: 'water', crown: true, re: /water|pond|lake|stream|pool/i },
  { name: 'road', crown: false, re: /road|street|asphalt|parking|_lot|lot_|drive|curb|kerb|crosswalk|stall/i },
  { name: 'path', crown: false, re: /path|walk|paving|paver|concrete|plaza|stair|step|sidewalk|brick_band/i },
  { name: 'ground', crown: false, re: /terrain|ground|lawn|grass|mulch|soil|bed|lidar|dtm|bank|planting|meadow/i },
  { name: 'building', crown: true, re: null }, // anything else a tile carries: walls, roofs, stands, fences, lamps
];
/** Meshes that are not the campus: the far field stand-ins some tiles carry, and trees (their own ground is beside them). */
// `tree` only where no letter comes before it, so a street is still campus
export const NOT_CAMPUS = /farfield|far_field|skirt|(^|[^a-z])tree|leaf|leaves|shrub|bush/i;

/** The kind (index into KINDS) of a tile mesh by its node, mesh and material names, or -1 for one that is not campus. */
export function kindOf(names) {
  const s = names.filter(Boolean).join(' ');
  if (NOT_CAMPUS.test(s)) return -1;
  const k = KINDS.findIndex(c => c.re && c.re.test(s));
  return k >= 0 ? k : KINDS.length - 1;
}

/** A grid over [-half, half] in x and z holding, per cell, a bit for each kind painted there. */
export function makeMask(half) {
  const n = Math.ceil(2 * half / CELL), bits = new Uint8Array(n * n);
  const cell = v => Math.floor((v + half) / CELL);
  /** Paint triangle (x, z) x 3 as kind k: every cell whose centre lies in it, and every cell its edges cross (a point
   * every half cell along each), so a path narrower than a cell is painted all along. */
  function paint(T, k) {
    const b = 1 << k, set = (i, j) => { if (i >= 0 && j >= 0 && i < n && j < n) bits[j * n + i] |= b; };
    for (let v = 0; v < 6; v += 2) {
      const ax = T[v], az = T[v + 1], bx = T[(v + 2) % 6], bz = T[(v + 3) % 6];
      const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / (CELL / 2)));
      for (let s = 0; s <= steps; s++) set(cell(ax + (bx - ax) * s / steps), cell(az + (bz - az) * s / steps));
    }
    const i0 = Math.max(0, cell(Math.min(T[0], T[2], T[4]))), i1 = Math.min(n - 1, cell(Math.max(T[0], T[2], T[4])));
    const j0 = Math.max(0, cell(Math.min(T[1], T[3], T[5]))), j1 = Math.min(n - 1, cell(Math.max(T[1], T[3], T[5])));
    const d = (T[3] - T[5]) * (T[0] - T[4]) + (T[4] - T[2]) * (T[1] - T[5]);
    if (Math.abs(d) < 1e-12) return;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = -half + (i + 0.5) * CELL, z = -half + (j + 0.5) * CELL;
      const l1 = ((T[3] - T[5]) * (x - T[4]) + (T[4] - T[2]) * (z - T[5])) / d, l2 = ((T[5] - T[1]) * (x - T[4]) + (T[0] - T[4]) * (z - T[5])) / d;
      if (l1 >= 0 && l2 >= 0 && l1 + l2 <= 1) bits[j * n + i] |= b;
    }
  }
  /** Bits of the kinds within r metres of (x, z) (cells whose centre is within r plus half a cell). */
  function near(x, z, r) {
    let out = 0;
    const i0 = cell(x - r), i1 = cell(x + r), j0 = cell(z - r), j1 = cell(z + r), reach = r + CELL * 0.71;
    for (let j = Math.max(0, j0); j <= Math.min(n - 1, j1); j++) for (let i = Math.max(0, i0); i <= Math.min(n - 1, i1); i++) {
      if (Math.hypot(-half + (i + 0.5) * CELL - x, -half + (j + 0.5) * CELL - z) <= reach) out |= bits[j * n + i];
    }
    return out;
  }
  return { paint, near };
}

/** Land-cover colour (landcover.py's palette, with its noise and webp loss): 'paved', 'water' or null. */
export function coverKind(r, g, b) {
  if (b > r + 18 && b >= g) return 'water';
  if (Math.max(r, g, b) - Math.min(r, g, b) < 14 && (r + g + b) / 3 < 130) return 'paved';
  return null;
}

/**
 * Why a tree of crown radius r at (x, z) may not stand there, or null: a KINDS name from the campus mask, or
 * 'paved' / 'water' from the land-cover map (`cover(x, z)` gives coverKind there, or null off the map).
 */
export function refuse(mask, cover, x, z, r) {
  const crownBits = mask.near(x, z, r), trunkBits = mask.near(x, z, TRUNK);
  for (let k = 0; k < KINDS.length; k++) if ((KINDS[k].crown ? crownBits : trunkBits) & (1 << k)) return KINDS[k].name;
  if (cover(x, z) === 'paved') return 'paved';
  for (const [dx, dz] of [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]]) if (cover(x + dx, z + dz) === 'water') return 'water';
  return null;
}
