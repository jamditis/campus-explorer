// Four textures of the library, drawn in code. "books": shelves full of books seen from the front, each with a back of its own width, height
// and cloth, some leaning, some with a label, the dark of the shelf over them. "carpet": tiles of short loops in streaks, each tile turned
// a quarter from the next. "loops": a carpet of one colour, its loops darker and lighter in small clouds, for a mat too. "vinyl": a polished
// floor of pale tiles, marbled with short strokes. RGB is made for a material of the colour white in the first and keeps the mid-grey mean (about sRGB 160) in
// the others; alpha is height, and level. After the photographs of the library's tour; the sizes are UNVERIFIED, by eye.
// A row of the books is ROW metres high and begins at a multiple of ROW over the sea: blender/scripted/library_furniture.py sets its shelves there.
export const ROW = 0.32;
export const BOOKS = { size: 6 * ROW, px: 1024, rows: 6, relief: 0 };
export const CARPET = { size: 2, px: 512, tiles: 4, relief: 0, tone: 160 };
export const LOOPS = { size: 1.5, px: 512, relief: 0, tone: 160 };
export const VINYL = { size: 2.4, px: 512, strokes: 5200, relief: 0, tone: 160 };

/** Numbers from 0 to 1, always the same ones. */
function* dice(seed) {
  for (let h = seed; ;) { h = (h + 0x6d2b79f5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; yield ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
}

/** The cloth and paper of the books, sRGB; the first ones stand there most. */
const CLOTH = [[118, 34, 36], [30, 52, 92], [34, 72, 54], [46, 46, 50], [150, 128, 92], [186, 178, 160], [96, 62, 42], [70, 104, 138], [206, 200, 188], [132, 52, 74], [172, 92, 40], [64, 88, 72], [110, 112, 118], [196, 166, 70], [52, 40, 66], [214, 214, 212]];

/** RGBA pixels of one tile, `rows` shelves over each other; the first row of pixels is the lowest. It repeats to the sides without a visible edge. */
export function booksPixels({ size, px, rows } = BOOKS) {
  const out = new Uint8Array(px * px * 4), high = px / rows, per = px / size, next = dice(7), roll = () => next.next().value;
  const put = (x, y, [r, g, b]) => { const k = (y * px + ((x % px) + px) % px) * 4; out[k] = r; out[k + 1] = g; out[k + 2] = b; };
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) { put(x, y, [22, 20, 19]); out[(y * px + x) * 4 + 3] = 200; }
  for (let row = 0; row < rows; row++) {
    const foot = Math.round(row * high), shelf = Math.round(0.022 * per), top = Math.round((row + 1) * high);
    for (let y = foot; y < foot + shelf; y++) for (let x = 0; x < px; x++) put(x, y, y === foot + shelf - 1 ? [176, 168, 150] : [150, 142, 126]);
    let x = 0, tall = 0.23, cloth = CLOTH[0], wide = 0.03, left = 0;
    while (x < px) {
      if (left <= 0) { left = 1 + Math.floor(roll() * (roll() < 0.2 ? 9 : 2)); tall = 0.185 + 0.085 * roll(); cloth = CLOTH[Math.floor(roll() ** 1.4 * CLOTH.length)]; wide = 0.016 + 0.034 * roll() ** 1.5; if (roll() < 0.05) x += Math.round((0.03 + 0.06 * roll()) * per); } // a set of one cloth now and then, and a gap
      left--;
      const w = Math.max(6, Math.round(wide * (0.9 + 0.2 * roll()) * per)), h = Math.min(Math.round(tall * per), top - foot - shelf - 4), shade = 0.86 + 0.26 * roll(), label = roll(), band = roll();
      if (px - x < 6) break;
      for (let u = 0; u < w && x + u < px; u++) {
        const round = 1 - 0.55 * Math.abs((u + 0.5) / w - 0.5) ** 2 * 4, edge = u === 0 || u === w - 1 ? 0.45 : 1; // the back is round, and dark between two books
        for (let v = 0; v < h; v++) {
          const at = v / h; let c = cloth, k = shade * round * edge * (v > h - 3 ? 0.7 : 1);
          if (label < 0.55 && at > 0.07 && at < 0.17 && u > 1 && u < w - 2) { c = [226, 222, 208]; k = round; } // the library's own label
          else if (band < 0.45 && ((at > 0.7 && at < 0.84) || (at > 0.3 && at < 0.325)) && u > 1 && u < w - 2) { c = band < 0.2 ? [196, 172, 108] : [214, 210, 200]; k = round * (at > 0.7 && (v >> 1) % 3 === 0 ? 0.55 : 0.85); } // its title
          put(x + u, foot + shelf + v, c.map(n => Math.min(255, n * k)));
        }
      }
      x += w;
    }
  }
  return out;
}

/** RGBA pixels of one tile of carpet: `tiles` by `tiles` squares, streaks along one way in one and across it in the next. It repeats without a visible edge. */
export function carpetPixels({ px, tiles, tone } = CARPET) {
  const out = new Uint8Array(px * px * 4), next = dice(23), roll = () => next.next().value, one = px / tiles;
  const streak = Array.from({ length: tiles * tiles }, () => { const line = []; for (let w = 0; w < one;) { const n = 3 + Math.floor(roll() * 9), t = (roll() - 0.5) * 46; for (let i = 0; i < n && w < one; i++, w++) line.push(t); } return line; });
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
    const i = Math.floor(x / one), j = Math.floor(y / one), turned = (i + j) % 2, line = streak[j * tiles + i];
    const loop = 20 * (roll() - 0.5) + (((x + y) & 1) ? 9 : -9), own = tone + line[Math.floor(turned ? y - j * one : x - i * one)] + loop, k = (y * px + x) * 4;
    out[k] = out[k + 1] = out[k + 2] = Math.max(0, Math.min(255, own)); out[k + 3] = 200;
  }
  return out;
}

/** RGBA pixels of a carpet of loops, a loop each 6 mm, with soft clouds of wear. It repeats without a visible edge. */
export function loopsPixels({ px, tone } = LOOPS) {
  const out = new Uint8Array(px * px * 4), next = dice(31), roll = () => next.next().value, n = 8, cloud = Array.from({ length: n * n }, () => roll() - 0.5), ease = t => t * t * (3 - 2 * t);
  const soft = (x, y) => { const u = x * n / px, v = y * n / px, i = Math.floor(u), j = Math.floor(v), a = ease(u - i), b = ease(v - j), at = (p, q) => cloud[((q % n) * n) + (p % n)]; return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b; };
  const loops = Array.from({ length: (px / 2) ** 2 }, () => roll());
  for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
    const own = loops[(y >> 1) * (px / 2) + (x >> 1)], dark = own < 0.16 ? -44 : own > 0.9 ? 26 : 30 * (own - 0.5), k = (y * px + x) * 4; // a dark gap between loops now and then
    out[k] = out[k + 1] = out[k + 2] = Math.max(0, Math.min(255, tone + 3 + dark + 14 * soft(x, y) + (((x ^ y) & 1) ? 5 : -5))); out[k + 3] = 200;
  }
  return out;
}

/** RGBA pixels of the polished floor: short soft strokes, a little darker or lighter than the ground. It repeats without a visible edge. */
export function vinylPixels({ size, px, strokes, tone } = VINYL) {
  const sum = new Float32Array(px * px).fill(tone), next = dice(53), roll = () => next.next().value;
  for (let i = 0; i < strokes; i++) {
    const x = roll() * px, y = roll() * px, turn = roll() * Math.PI, long = (0.015 + 0.05 * roll()) * px / size, own = (roll() < 0.6 ? -1 : 0.7) * (5 + 11 * roll() ** 2);
    for (let t = -long; t <= long; t += 0.7) { const u = Math.round(x + t * Math.cos(turn)), v = Math.round(y + t * Math.sin(turn) + 1.5 * Math.sin(t * 0.3)), k = ((v % px + px) % px) * px + (u % px + px) % px; sum[k] += (tone + own - sum[k]) * 0.6; }
  }
  const out = new Uint8Array(px * px * 4);
  for (let k = 0; k < sum.length; k++) { out[4 * k] = out[4 * k + 1] = sum[k] + 0.5; out[4 * k + 2] = sum[k] - 1; out[4 * k + 3] = 200; }
  return out;
}
