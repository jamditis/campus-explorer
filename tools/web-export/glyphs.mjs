// The sheet of letters, for flat_words.mjs: the front of a raised letter as a small picture of distances to its edge, one cell for all
// letters of one shape. Pure (no dependencies), tested in tests/glyphs.test.mjs.
export const CAP = 32, SPREAD = 4, FINE = 4, STEP = 8; // pixels of the sheet for a letter's height, and how far from the edge the distances go; points looked at for each pixel; the distances go in steps, for a smaller file
const STRETCH = 0.35; // how much wider or narrower than a cell a letter can be drawn from it
const LOOK = 48, ALIKE = 0.006, LOST = 0.03; // points high in which two letters are compared, and the share of them that can differ by more than one; the share of a shape's own points that the sheet can lose

/** The front of a letter, seen from `n`, as triangles [[s, z] * 3] in its own box: { s0, s1, z0, z1, d, front }. `tris`: [[a, b, c], ...]. */
export function front(tris, n) {
  const flat = p => [p[0] * n[2] - p[2] * n[0], p[1], p[0] * n[0] + p[2] * n[2]], out = []; let [s0, s1, z0, z1, d] = [Infinity, -Infinity, Infinity, -Infinity, -Infinity];
  for (const t of tris) {
    const [a, b, c] = t.map(flat), area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); if (area < 1e-9) continue; // what looks away or stands edge on
    out.push([a, b, c]); for (const p of [a, b, c]) { s0 = Math.min(s0, p[0]); s1 = Math.max(s1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); d = Math.max(d, p[2]); }
  }
  return out.length ? { s0, s1, z0, z1, d, front: out } : null;
}

/** A front as points, 1 inside: { w, h, on }, `high` points high. */
export function raster({ s0, s1, z0, z1, front }, high, wide = Math.max(1, Math.round((s1 - s0) / (z1 - z0) * high))) {
  const on = new Uint8Array(wide * high), kx = wide / (s1 - s0), ky = high / (z1 - z0);
  for (const t of front) {
    const [a, b, c] = t.map(p => [(p[0] - s0) * kx, (z1 - p[1]) * ky]);
    for (let y = Math.max(0, Math.ceil(Math.min(a[1], b[1], c[1]) - 0.5)), y1 = Math.min(high - 1, Math.floor(Math.max(a[1], b[1], c[1]) - 0.5)); y <= y1; y++) {
      let lo = Infinity, hi = -Infinity;
      for (const [p, q] of [[a, b], [b, c], [c, a]]) { const v = y + 0.5; if ((p[1] <= v) === (q[1] <= v)) continue; const x = p[0] + (q[0] - p[0]) * (v - p[1]) / (q[1] - p[1]); lo = Math.min(lo, x); hi = Math.max(hi, x); }
      for (let x = Math.max(0, Math.ceil(lo - 0.5)), x1 = Math.min(wide - 1, Math.floor(hi - 0.5)); x <= x1; x++) on[y * wide + x] = 1;
    }
  }
  return { w: wide, h: high, on };
}

/** Looks for the shape of a letter in `shapes`: letter -> its number, or -1. Two are one shape where no edge differs by more than a point of LOOK. */
export function finder(shapes) {
  const of = q => q.look ? q : Object.assign(q, measure(raster(q, LOOK)));
  return l => {
    const mine = measure(raster(l, LOOK)), again = new Map([[mine.look.w, mine]]); let best = -1, least = ALIKE;
    shapes.forEach((s, i) => {
      const q = of(s); if (Math.abs(q.aspect / mine.aspect - 1) > STRETCH || Math.abs(q.full - mine.full) > 0.15) return;
      if (!again.has(q.look.w)) again.set(q.look.w, measure(raster(l, LOOK, q.look.w)));
      const same = again.get(q.look.w), most = least * q.look.on.length; let off = 0;
      for (let k = 0; k < same.look.on.length && off < most; k++) off += (same.look.on[k] & ~q.fat[k]) + (q.look.on[k] & ~same.fat[k]);
      if (off < most) { least = off / q.look.on.length; best = i; }
    });
    return best;
  };
}
/** A raster with its share of points that are on, its aspect, and itself one point wider on all sides. */
function measure(look) {
  const { on, w, h } = look, fat = Uint8Array.from(on);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (on[y * w + x]) { if (x) fat[y * w + x - 1] = 1; if (x < w - 1) fat[y * w + x + 1] = 1; if (y) fat[(y - 1) * w + x] = 1; if (y < h - 1) fat[(y + 1) * w + x] = 1; }
  return { look, fat, full: on.reduce((m, v) => m + v, 0) / on.length, aspect: w / h };
}
/** The different shapes among letters [{ s0, s1, z0, z1, front }, ...]. */
export function shapesOf(letters) { const shapes = [], find = finder(shapes); for (const l of letters) if (find(l) < 0) shapes.push({ ...l }); return shapes; }

/** Cells of the sizes [[w, h], ...] in rows on a sheet `wide` pixels wide: { wide, high, cells: [[x, y, w, h], ...] }. */
export function packed(sizes, wide = 2048) {
  const cells = []; let x = 0, y = 0, row = 0;
  sizes.map(([w, h], i) => [h, w, i]).sort((a, b) => b[0] - a[0] || b[1] - a[1]).forEach(([h, w, i]) => { if (x + w > wide) { x = 0; y += row; row = 0; } cells[i] = [x, y, w, h]; x += w; row = Math.max(row, h); });
  return { wide, high: Math.ceil((y + row) / 4) * 4, cells };
}

/** The squared distance of each point of a grid to the nearest one that is `on` (Felzenszwalb and Huttenlocher). */
function away(on, w, h) {
  const d = Float64Array.from(on, v => (v ? 0 : 1e12)), line = (at, step, n) => {
    const f = Array.from({ length: n }, (_, i) => d[at + i * step]), v = [0], z = [-Infinity, Infinity]; let k = 0;
    for (let q = 1; q < n; q++) { let s; while ((s = (f[q] + q * q - f[v[k]] - v[k] * v[k]) / (2 * q - 2 * v[k])) <= z[k]) k--; v[++k] = q; z[k] = s; z[k + 1] = Infinity; }
    k = 0; for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; d[at + q * step] = (q - v[k]) ** 2 + f[v[k]]; }
  };
  for (let x = 0; x < w; x++) line(x, w, h); for (let y = 0; y < h; y++) line(y * w, 1, w);
  return d;
}
/** A shape as bytes for the alpha of the sheet, `w` x `h` pixels and SPREAD more on each side: about 128 at the edge, 255 from SPREAD pixels inside, 0 outside. */
export function distances(shape, w, h) {
  const { on, w: fw, h: fh } = raster(shape, h * FINE, w * FINE), m = SPREAD * FINE, W = fw + 2 * m, H = fh + 2 * m, all = new Uint8Array(W * H);
  for (let y = 0; y < fh; y++) all.set(on.subarray(y * fw, (y + 1) * fw), (y + m) * W + m);
  const out = away(all, W, H), inside = away(all.map(v => 1 - v), W, H), cw = w + 2 * SPREAD, ch = h + 2 * SPREAD, pixels = new Uint8Array(cw * ch);
  for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
    let sum = 0; for (let b = 0; b < FINE; b++) for (let a = 0; a < FINE; a++) { const i = (y * FINE + b) * W + x * FINE + a; sum += all[i] ? Math.sqrt(inside[i]) - 0.5 : 0.5 - Math.sqrt(out[i]); }
    pixels[y * cw + x] = Math.max(0, Math.min(255, STEP * Math.round((127.5 + 127.5 * sum / FINE ** 3 / SPREAD) / STEP)));
  }
  return pixels;
}
/** Whether a letter is a plain bar, which needs no picture. */
export const isBar = letter => { const { on } = raster(letter, LOOK); return on.every(v => v); };
/** Whether the bytes of distances() show the shape: fine lines fall through the sheet. */
export function shows(shape, bytes, w, h) {
  const want = measure(raster(shape, LOOK)), W = want.look.w, cw = w + 2 * SPREAD, got = new Uint8Array(W * LOOK);
  for (let y = 0; y < LOOK; y++) for (let x = 0; x < W; x++) {
    const u = (x + 0.5) / W * w + SPREAD - 0.5, v = (y + 0.5) / LOOK * h + SPREAD - 0.5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, at = j * cw + i;
    got[y * W + x] = (bytes[at] * (1 - a) + bytes[at + 1] * a) * (1 - b) + (bytes[at + cw] * (1 - a) + bytes[at + cw + 1] * a) * b >= 127.5 ? 1 : 0;
  }
  const is = measure({ on: got, w: W, h: LOOK }); let off = 0;
  for (let k = 0; k < got.length; k++) off += (got[k] & ~want.fat[k]) + (want.look.on[k] & ~is.fat[k]);
  return off < LOST * want.full * got.length;
}
