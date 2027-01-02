// What the campus tiles have built, by kind, in a CELL m grid: every triangle of a tile is painted into it. far_clear.mjs
// asks it which of the town's houses and trees stand twice. Pure, tested in tests/tile_mask.test.mjs.
export const CELL = 2, TRUNK = 1; // metres
/** The kinds, the first that fits counts. */
export const KINDS = [
  { name: 'pitch', re: /pitch|soccer|football|turf|court|stadium|athletic|track|infield|diamond|tennis|basketball|sport/i },
  { name: 'water', re: /water|pond|lake|stream|pool/i },
  { name: 'road', re: /road|street|asphalt|parking|_lot|lot_|drive|curb|kerb|crosswalk|stall/i },
  { name: 'path', re: /path|walk|paving|paver|concrete|plaza|stair|step|sidewalk|brick_band/i },
  { name: 'ground', re: /terrain|ground|lawn|grass|mulch|soil|bed|lidar|dtm|bank|planting|meadow/i },
  { name: 'building', re: null }, // anything else a tile carries: walls, roofs, stands, fences, lamps
];
/** Meshes that are not the campus: the far field stand-ins some tiles carry, and trees (their own ground is beside them). */
// `tree` only where no letter comes before it, so a street is still campus
export const NOT_CAMPUS = /farfield|far_field|skirt|(^|[^a-z])tree|leaf|leaves|shrub|bush/i;

/** The parts of the Valley Road buildings say what they are made of (`VR_wall_concrete_...`): a building, not a path of concrete. */
const BUILT = /(^|\s)VR_(wall|roof|trim|window)_/;

/** The kind (index into KINDS) of a tile mesh by its node, mesh and material names, or -1 for one that is not campus. */
export function kindOf(names) {
  const s = names.filter(Boolean).join(' ');
  if (NOT_CAMPUS.test(s)) return -1;
  if (BUILT.test(s)) return KINDS.length - 1;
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
  /** Bits of the kinds painted in the cell at (x, z). */
  const at = (x, z) => { const i = cell(x), j = cell(z); return i < 0 || j < 0 || i >= n || j >= n ? 0 : bits[j * n + i]; };
  /** Bits of the kinds within r metres of (x, z) (cells whose centre is within r plus half a cell). */
  function near(x, z, r) {
    let out = 0;
    const i0 = cell(x - r), i1 = cell(x + r), j0 = cell(z - r), j1 = cell(z + r), reach = r + CELL * 0.71;
    for (let j = Math.max(0, j0); j <= Math.min(n - 1, j1); j++) for (let i = Math.max(0, i0); i <= Math.min(n - 1, i1); i++) {
      if (Math.hypot(-half + (i + 0.5) * CELL - x, -half + (j + 0.5) * CELL - z) <= reach) out |= bits[j * n + i];
    }
    return out;
  }
  return { paint, at, near };
}
