// The "pavers" texture, drawn in code: small unit pavers in running bond, 20 x 10 cm blocks with 1 cm darker
// joints, each block up to 6 % lighter or darker, and a faint grain. No streaks, unlike the photo texture it
// replaces (that one made plazas read as brushed wood or stained concrete). RGB keeps the mid-grey mean
// (about sRGB 160) that look.js expects of every category texture; alpha is height (blocks high, joints low)
// for its relief. Past about 25 m a block is under a pixel and the mipmaps average it to a flat tone.
export const PAVER = { size: 1.6, px: 512, block: [0.2, 0.1], joint: 0.01, spread: 0.06, tone: 164, seam: 118 };
// The "brick" texture, drawn the same way: US modular brick, 203 x 68 mm with its joint, in running bond, 12 bricks
// by 36 courses. 576 px puts a course on 16 whole pixels and a brick on 48. The joints are lighter, as mortar is.
export const BRICK = {
  size: 2.4384, px: 576, block: [0.2032, 2.4384 / 36], joint: 0.0085, spread: 0.09, tone: 154, seam: 190,
};

const hash = (a, b) => {
  let h = (Math.imul(a, 374761393) + Math.imul(b, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

/** RGBA pixels of one tile, px x px, seamless: the tile holds a whole number of blocks and rows. */
export function paverPixels({ size, px, block, joint, spread, tone: base, seam: mortar } = PAVER) {
  const cols = Math.round(size / block[0]), rows = Math.round(size / block[1]);
  const bw = px / cols, bh = px / rows, j = joint * px / size; // pixels
  const out = new Uint8Array(px * px * 4);
  for (let y = 0; y < px; y++) {
    const row = Math.floor(y / bh), fy = y - row * bh;
    for (let x = 0; x < px; x++) {
      const sx = x + (row % 2) * bw / 2, n = Math.floor(sx / bw), fx = sx - n * bw;
      const seam = fx < j || fy < j;
      const tone = 1 + spread * (2 * hash(n % cols, row) - 1), grain = 1 + 0.02 * (2 * hash(x + 7919, y + 104729) - 1);
      const v = Math.round(Math.min(255, (seam ? mortar : base * tone) * grain)), i = (y * px + x) * 4;
      out[i] = out[i + 1] = out[i + 2] = v;
      out[i + 3] = seam ? 60 : 200;
    }
  }
  return out;
}

// The "herringbone" texture: the same 20 x 10 cm pavers laid in 90-degree herringbone, for paving named so (the
// Alumni Green plaza, photo collegetour-1846-alumni-green-path). On a grid of 10 cm cells, a cell's place in the
// pattern is s = (x - y) mod 4: s 0 and 1 are the left and right halves of a brick along x, s 3 and 2 the lower and
// upper halves of a brick along y. The pattern repeats every 4 cells both ways; 1.6 m holds 16.
export const HERRING = { size: 1.6, px: 512, block: [0.2, 0.1], joint: 0.01, spread: 0.08, tone: 164, seam: 118 };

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
