// The pictures of the detail levels of a square (levels.mjs). A road or a field of the scripted ground has its markings in
// a picture that lies on it (a paint sheet, 5 cm a pixel). A level puts all sheets of the square into one picture, no finer than its
// distance shows. A sheet that has no marks left at that size is plain asphalt in its mean colour. Every other picture (the statue's
// feathers) becomes a tone for each vertex. The places in the picture and the tones are pure; sharp reads and writes the images.
import sharp from 'sharp';
import { normal } from './level_geom.mjs';

const TEXEL = [0, 0.2, 0.4, 1.6]; // metres of ground a pixel of a level's picture covers: under one pixel of the screen where the level starts
const FIELD = 0.5; // of that for a field of turf: its white lines on green show most
const QUALITY = [0, 80, 78, 75]; // webp, by level
const PAD = 4, WIDEST = 2048; // pixels: the rim round each sheet, which repeats its edge; the widest picture
const MARKS = [0, 9, 9, 24]; // steps of 255, by level: a sheet where fewer than 1.5 % of the pixels differ this much from their mean shows no lines
// by level, so many pixels that differ this many steps are marks too: one arrow on a long road; one row of stalls, whose lines are thinner than a pixel, on a large lot
const ARROW = [0, 10, 5, Infinity], WHITE = 40, ROW = [0, 160, 40, Infinity], PALE = 20;

const linear = v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const LINEAR = Float32Array.from({ length: 256 }, (_, i) => linear(i / 255));

/** A picture whose pixels are added up as light, as the graphics chip does it for its smaller copies: thin white lines on asphalt keep their brightness. */
const inLight = image => image.pipelineColourspace('scrgb').toColourspace('srgb');

/** How many metres of ground one width and one height of a sheet's picture cover: [w, h]. Its places on the picture go straight along the ground. */
export function sheetSize({ P, T }, I) {
  let x = 0, z = 0, all = 0;
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]], at = i => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], A = Math.hypot(...normal(at(a), at(b), at(c)));
    const u1 = T[b * 2] - T[a * 2], v1 = T[b * 2 + 1] - T[a * 2 + 1], u2 = T[c * 2] - T[a * 2], v2 = T[c * 2 + 1] - T[a * 2 + 1];
    const det = u1 * v2 - u2 * v1; if (Math.abs(det) < 1e-12) continue;
    const e1 = at(b).map((v, k) => v - P[a * 3 + k]), e2 = at(c).map((v, k) => v - P[a * 3 + k]);
    x += A * Math.hypot(...e1.map((v, k) => (v * v2 - e2[k] * v1) / det)); z += A * Math.hypot(...e1.map((v, k) => (e2[k] * u1 - v * u2) / det)); all += A;
  }
  return all ? [x / all, z / all] : [1, 1];
}

/** Places for pictures of `sizes` [w, h] in one: rows from the highest to the lowest. { w, h, at: [[x, y]] }, rims counted in. */
export function packed(sizes, pad = PAD) {
  const order = sizes.map((_, i) => i).sort((a, b) => sizes[b][1] - sizes[a][1] || sizes[b][0] - sizes[a][0]), at = [];
  const area = sizes.reduce((s, [w, h]) => s + (w + 2 * pad) * (h + 2 * pad), 0);
  const wide = Math.min(WIDEST, Math.max(...sizes.map(s => s[0] + 2 * pad), Math.ceil(Math.sqrt(area) * 1.15))); let x = 0, y = 0, row = 0, w = 0;
  for (const i of order) {
    const [a, b] = sizes[i].map(v => v + 2 * pad); if (x + a > wide) { x = 0; y += row; row = 0; }
    at[i] = [x + pad, y + pad]; x += a; row = Math.max(row, b); w = Math.max(w, x);
  }
  return { w, h: y + row, at };
}

/** Whether a sheet shows marks at a level, from how much each of its pixels differs from their mean. */
export function marked(off, level) {
  const far = Float32Array.from(off).sort().reverse();
  return far[Math.floor(far.length * 0.015)] >= MARKS[level] || far[ARROW[level] - 1] >= WHITE || far[ROW[level] - 1] >= PALE;
}
/** A sheet's picture at the size of a level: { px, w, h, mean (linear), marks }. */
async function shrunk({ bytes, metres, name }, level) {
  const image = sharp(bytes), { width, height } = await image.metadata();
  const texel = TEXEL[level] * (/_turf_/.test(name) ? FIELD : 1), side = (most, m) => Math.max(2, Math.min(most, WIDEST - 2 * PAD, Math.round(m / texel)));
  const w = side(width, metres[0]), h = side(height, metres[1]);
  const px = await inLight(image.removeAlpha()).resize(w, h, { fit: 'fill', kernel: 'mitchell' }).raw().toBuffer();
  const mean = [0, 0, 0], tone = [0, 0, 0], part = 3 / px.length;
  for (let i = 0; i < px.length; i++) { mean[i % 3] += LINEAR[px[i]] * part; tone[i % 3] += px[i] * part; }
  const off = []; for (let i = 0; i < px.length; i += 3) off.push(Math.max(...[0, 1, 2].map(k => Math.abs(px[i + k] - tone[k]))));
  return { px, w, h, mean, marks: marked(off, level) };
}

/**
 * One picture for the sheets of a square at a level. `sheets` is a list of { bytes, metres, name }. Returns { image (webp, or null), of: for each
 * sheet { place: [x, y, w, h] in shares of the picture } or { mean } for one with no marks }.
 */
export async function sheetPicture(sheets, level) {
  const small = await Promise.all(sheets.map(s => shrunk(s, level))), kept = small.flatMap((s, i) => (s.marks ? [i] : []));
  if (!kept.length) return { image: null, of: small.map(s => ({ mean: s.mean })) };
  const { w, h, at } = packed(kept.map(i => [small[i].w, small[i].h])), px = Buffer.alloc(w * h * 3, 128);
  kept.forEach((i, j) => {
    const s = small[i], [x0, y0] = at[j];
    for (let y = -PAD; y < s.h + PAD; y++) for (let x = -PAD; x < s.w + PAD; x++) {
      const from = (Math.min(s.h - 1, Math.max(0, y)) * s.w + Math.min(s.w - 1, Math.max(0, x))) * 3;
      s.px.copy(px, ((y0 + y) * w + x0 + x) * 3, from, from + 3);
    }
  });
  const image = await sharp(px, { raw: { width: w, height: h, channels: 3 } }).webp({ quality: QUALITY[level], effort: 6 }).toBuffer();
  const placeOf = (s, j) => (j < 0 ? { mean: s.mean } : { place: [at[j][0] / w, at[j][1] / h, s.w / w, s.h / h] });
  return { image, of: small.map((s, i) => placeOf(s, kept.indexOf(i))) };
}

const SOLID = 115; // of 255: a leaf's picture is a hole where it is less opaque (the viewer's alpha test)
const cache = new Map();
/**
 * A picture as colours for places on it: a function (u, v) -> linear [r, g, b], blurred to `size` pixels a side; `mean` is its mean over what is not
 * see-through, and `solid(u, v)` says where that is.
 */
export async function colours(bytes, key, size = 32) {
  if (cache.has(key)) return cache.get(key);
  const { data, info } = await inLight(sharp(bytes).ensureAlpha()).resize(size, size, { fit: 'fill' }).raw().toBuffer({ resolveWithObject: true });
  const mean = [0, 0, 0]; let sum = 0;
  for (let i = 0; i < data.length; i += 4) if (data[i + 3] > SOLID) { sum++; for (let k = 0; k < 3; k++) mean[k] += LINEAR[data[i + k]]; }
  const wrap = (v, n) => Math.min(n - 1, Math.floor((v - Math.floor(v)) * n));
  const pixel = (u, v) => (wrap(v, info.height) * info.width + wrap(u, info.width)) * 4;
  const at = (u, v) => { const i = pixel(u, v); return [0, 1, 2].map(k => LINEAR[data[i + k]]); }, solid = (u, v) => data[pixel(u, v) + 3] > SOLID;
  const out = { at, solid, mean: mean.map(v => v / Math.max(1, sum)) }; cache.set(key, out); return out;
}
