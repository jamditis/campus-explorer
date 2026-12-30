// The "pavers" texture, drawn in code: small unit pavers in running bond, 20 x 10 cm blocks with 1 cm darker
// joints, each block up to 6 % lighter or darker, and a faint grain. No streaks, unlike the photo texture it
// replaces (that one made plazas read as brushed wood or stained concrete). RGB keeps the mid-grey mean
// (about sRGB 160) that look.js expects of every category texture; alpha is height (blocks high, joints low), and
// `relief` says how many metres its whole range stands for (relief-math.js makes the normal map; joints 4 to 7 mm deep,
// UNVERIFIED). Past about 25 m a block is under a pixel and the mipmaps average it to a flat tone.
export const PAVER = { size: 1.6, px: 512, block: [0.2, 0.1], joint: 0.01, relief: 0.008, spread: 0.06, tone: 164, seam: 118 };
// The "brick" texture, drawn the same way: US modular brick, 203 x 68 mm with its joint, in running bond, 12 bricks
// by 36 courses. 576 px puts a course on 16 whole pixels and a brick on 48. The joints are lighter, as mortar is.
export const BRICK = {
  size: 2.4384, px: 576, block: [0.2032, 2.4384 / 36], joint: 0.0085, relief: 0.011, spread: 0.09, tone: 154, seam: 190,
};
// The "square_block" texture, for brick named so (the ground floor of Dickson Hall): square blocks, three courses of
// brick to one, in running bond with pale joints. `rise` lifts the pattern so that a joint lies at the head of the
// hall's ground-floor windows, 140.50 m, as in the photographs: 140.50 is 691 courses and 0.089 m.
export const BLOCK = {
  size: 2.4384, px: 576, block: [0.2032, 0.2032], joint: 0.012, relief: 0.011, spread: 0.1, tone: 154, seam: 200, rise: 0.089,
};

const hash = (a, b) => {
  let h = (Math.imul(a, 374761393) + Math.imul(b, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

/** RGBA pixels of one tile, px x px, seamless: the tile holds a whole number of blocks and rows. */
export function paverPixels({ size, px, block, joint, spread, tone: base, seam: mortar, rise = 0 } = PAVER) {
  const cols = Math.round(size / block[0]), rows = Math.round(size / block[1]);
  const bw = px / cols, bh = px / rows, j = joint * px / size, up = Math.round(rise * px / size); // pixels
  const out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) {
    const v = (y + px - up) % px, row = Math.floor(v / bh), fy = v - row * bh;
    for (let x = 0; x < px; x++) {
      const sx = x + (row % 2) * bw / 2, n = Math.floor(sx / bw), fx = sx - n * bw;
      const seam = fx < j || fy < j;
      const tone = 1 + spread * (2 * hash(n % cols, row) - 1), grain = 1 + 0.02 * (2 * hash(x + 7919, y + 104729) - 1);
      const c = Math.round(Math.min(255, (seam ? mortar : base * tone) * grain)), i = (y * px + x) * 4;
      out[i] = out[i + 1] = out[i + 2] = c;
      out[i + 3] = seam ? 60 : 200;
    }
  }
  return out;
}

// The "herringbone" texture: the same 20 x 10 cm pavers laid in 90-degree herringbone, for paving named so (the
// Alumni Green plaza, photo collegetour-1846-alumni-green-path). On a grid of 10 cm cells, a cell's place in the
// pattern is s = (x - y) mod 4: s 0 and 1 are the left and right halves of a brick along x, s 3 and 2 the lower and
// upper halves of a brick along y. The pattern repeats every 4 cells both ways; 1.6 m holds 16.
export const HERRING = { size: 1.6, px: 512, block: [0.2, 0.1], joint: 0.01, relief: 0.008, spread: 0.08, tone: 164, seam: 118 };

/** The brick a 10 cm cell belongs to, as [along y, x, y] of its first cell (pure). */
export function herringBrick(x, y) {
  const s = (((x - y) % 4) + 4) % 4;
  if (s < 2) return [0, x - s, y];
  return s === 3 ? [1, x, y] : [1, x, y - 1];
}

/** RGBA pixels of one herringbone tile, px x px, seamless; RGB and alpha as paverPixels. */
export function herringbonePixels({ size, px, block, joint, spread, tone: base, seam: mortar } = HERRING) {
  const cells = Math.round(size / block[1]), c = px / cells, j = joint * px / size;
  const wrap = (v) => ((v % cells) + cells) % cells;
  const out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) {
    const cy = Math.floor(y / c), fy = y - cy * c;
    for (let x = 0; x < px; x++) {
      const cx = Math.floor(x / c), fx = x - cx * c;
      const b = herringBrick(cx, cy);
      const same = (o) => o[0] === b[0] && o[1] === b[1] && o[2] === b[2];
      const seam = (fx < j && !same(herringBrick(cx - 1, cy))) || (fy < j && !same(herringBrick(cx, cy - 1)));
      const tone = 1 + spread * (2 * hash(wrap(b[1]) * 2 + b[0], wrap(b[2])) - 1);
      const grain = 1 + 0.02 * (2 * hash(x + 7919, y + 104729) - 1);
      const v = Math.round(Math.min(255, (seam ? mortar : base * tone) * grain)), i = (y * px + x) * 4;
      out[i] = out[i + 1] = out[i + 2] = v;
      out[i + 3] = seam ? 60 : 200;
    }
  }
  return out;
}

// The "flagstone" texture: flat natural stones of random shape in pale mortar, for paving named so (the stage of the
// amphitheatre). A stone is the ground nearer to its own seed than to any other; one seed stands somewhere in each cell of a
// grid that repeats, so the tile is seamless. Each stone has its own lightness and leans tan or blue-grey.
export const FLAG = { size: 4.2, px: 384, cells: 6, jitter: 0.36, joint: 0.03, relief: 0.016, spread: 0.14, warm: 0.065, tone: 157, seam: 196 };

/** The "rubble" texture: walls of rough stones about 30 cm across, laid as they came, in dull mortar (the towns' churches and foundations); sizes UNVERIFIED. */
export const RUBBLE = { size: 2.7, px: 384, cells: 9, jitter: 0.33, joint: 0.022, relief: 0.02, spread: 0.15, warm: 0.07, tone: 163, seam: 124 };

/** RGBA pixels of one tile of flagstones (or of RUBBLE), px x px, seamless; alpha as paverPixels. */
export function flagstonePixels({ size, px, cells, jitter, joint, spread, warm, tone: base, seam: mortar } = FLAG) {
  const wrap = v => ((v % cells) + cells) % cells, cell = px / cells, half = joint * px / size / 2;
  const seed = (cx, cy) => {
    const a = wrap(cx), b = wrap(cy);
    return [(cx + 0.5 + jitter * (2 * hash(a + 11, b) - 1)) * cell, (cy + 0.5 + jitter * (2 * hash(a, b + 37) - 1)) * cell, a, b];
  };
  const out = new Uint8Array(px * px * 4);
  for (let cy = 0; cy < cells; cy++) for (let cx = 0; cx < cells; cx++) {
    // the seeds two cells round: a stone's edge can lie past its own cell
    const seeds = []; for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) seeds.push(seed(cx + i, cy + j));
    for (let y = Math.ceil(cy * cell); y < (cy + 1) * cell; y++) for (let x = Math.ceil(cx * cell); x < (cx + 1) * cell; x++) {
      let s = seeds[0], d = Infinity;
      for (const q of seeds) { const e = (q[0] - x) ** 2 + (q[1] - y) ** 2; if (e < d) { d = e; s = q; } }
      let edge = Infinity; // how far the nearest other stone's border is: the line midway between the two seeds
      for (const q of seeds) if (q !== s) edge = Math.min(edge, ((q[0] - x) ** 2 + (q[1] - y) ** 2 - d) / (2 * Math.hypot(q[0] - s[0], q[1] - s[1])));
      const seam = Math.min(1, Math.max(0, half - edge + 0.5)); // 1 in the mortar; a pixel on the edge takes a share of both, or the joints have steps
      const of = (stone, joint) => stone + (joint - stone) * seam, grain = 1 + 0.03 * (2 * hash(x + 7919, y + 104729) - 1), i = (y * px + x) * 4;
      const tone = of(base * (1 + spread * (2 * hash(s[2] + 5, s[3] + 91) - 1)), mortar), lean = of(warm * (2 * hash(s[2] + 71, s[3] + 3) - 0.8), 0.02);
      out[i] = Math.min(255, Math.round(tone * grain * (1 + lean))); out[i + 1] = Math.min(255, Math.round(tone * grain)); out[i + 2] = Math.min(255, Math.round(tone * grain * (1 - lean)));
      out[i + 3] = Math.round(of(190 + 20 * hash(s[2], s[3]), 80));
    }
  }
  return out;
}

// The "octagon" texture: concrete stones with eight sides, 15 cm across, and a small square stone in each gap, for paving
// named so (the court before the Student Center). Tan, grey-brown and pinkish stones mixed, pale joints: measured on
// the photograph of September 2026 laid on the court, where the squares lie in rows 21 cm apart, square to the building.
// The pattern stands on a lattice turned 45 degrees to those rows. The picture turns with the world's axes and the
// building stands 23.4 degrees off them, so the lattice runs along (2, 5) and (-5, 2) steps of the tile: 68.2 degrees, a
// fifth of a degree from the building's own, and a pattern turned so repeats every 29 stones.
export const OCTAGON = { size: 1.62, px: 512, repeat: 2, joint: 0.009, relief: 0.008, spread: 0.09, warm: 0.04, tone: 155, seam: 205 };

/** The stone at (x, y) metres and how far (metres) the point is inside its edge: [0 octagon | 1 square, a, b, edge]; a, b: its place on the lattice (pure). */
export function octagonStone(x, y, { size, repeat } = OCTAGON) {
  const side = size / repeat, pitch = side / Math.sqrt(29), p = (2 * x + 5 * y) / side, q = (2 * y - 5 * x) / side;
  const a = Math.floor(p), b = Math.floor(q), dx = p - a - 0.5, dy = q - b - 0.5, u = Math.abs(dx), v = Math.abs(dy);
  const cut = (Math.SQRT1_2 - u - v) * Math.SQRT1_2; // to the side that cuts the corner off
  if (cut < 0) return [1, a + (dx > 0 ? 1 : 0), b + (dy > 0 ? 1 : 0), -cut * pitch];
  return [0, a, b, Math.min(0.5 - u, 0.5 - v, cut) * pitch];
}

/** RGBA pixels of one tile of octagons and squares, px x px, seamless; alpha as paverPixels. */
export function octagonPixels(def = OCTAGON) {
  const { size, px, repeat, joint, spread, warm, tone: base, seam: mortar } = def, m = size / px, n = 29 * repeat;
  const wrap = v => ((v % n) + n) % n, out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
    const [small, a, b, edge] = octagonStone((x + 0.5) * m, (y + 0.5) * m, def);
    const s = wrap(2 * a - 5 * b) + 101 * small, t = wrap(5 * a + 2 * b); // the same stone where the tile repeats
    const seam = Math.min(1, Math.max(0, (joint / 2 - edge) / m + 0.5)), of = (stone, j) => stone + (j - stone) * seam;
    const grain = 1 + 0.04 * (2 * hash(x + 7919, y + 104729) - 1), i = (y * px + x) * 4;
    const tone = of(base * (1 + spread * (2 * hash(s + 5, t + 91) - 1)), mortar), lean = of(warm * (2 * hash(s + 71, t + 3) - 0.6), 0);
    out[i] = Math.min(255, Math.round(tone * grain * (1 + lean))); out[i + 1] = Math.min(255, Math.round(tone * grain)); out[i + 2] = Math.min(255, Math.round(tone * grain * (1 - lean)));
    out[i + 3] = Math.round(of(200, 70));
  }
  return out;
}
