// ETC2 RGB (the format that the graphics chips of phones read as it is: 8 bytes for each 4 x 4 pixels) for pictures of few flat colours with soft edges, such as paint on
// asphalt. Written from the format's description (Khronos Data Format Specification 1.3, chapter 21). Three of its five ways to say a block are used: two halves with a base
// each (4 bits a channel, or 5 and the difference), and T, one colour by itself beside a colour in three lights. All channels count the same: an encoder that minds the blue less
// leaves olive and green spots on grey. Pure; tests/etc2.test.mjs.
const TABLE = [[2, 8], [5, 17], [9, 29], [13, 42], [18, 60], [24, 80], [33, 106], [47, 183]].map(([a, b]) => [a, b, -a, -b]), DIST = [3, 6, 11, 16, 23, 32, 41, 64];
const KEEP = 96, LOWS = 48, TRIES = 6, TINT = 3; // colour words and patterns of the last blocks that a new block may use again; colour words tried with every pattern; how much more the eye minds a block of another colour than grain
const clamp = v => (v < 0 ? 0 : v > 255 ? 255 : v), q5 = v => clamp(v) * 31 / 255 + 0.5 | 0, q4 = v => clamp(v) * 15 / 255 + 0.5 | 0, x5 = i => i << 3 | i >> 2, x4 = i => i * 17, signed = v => v << 29 >> 29, RGB = [0, 1, 2];
// pixel i of a block stands at x = i >> 2, y = i & 3; the halves side by side, and one over the other
const HALVES = [[[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14, 15]], [[0, 1, 4, 5, 8, 9, 12, 13], [2, 3, 6, 7, 10, 11, 14, 15]]];
const px = new Int32Array(48), errs = new Int32Array(64); // the pixels of the block, and the error of each with each of four colours

/** The best base and table for the pixels `list`, with 5 bits a channel (`five`) or 4. `near`: the base may lie only so far from this one as 3 bits can say. */
function half(list, five, near) {
  const q = five ? q5 : q4, x = five ? x5 : x4, best = { e: Infinity }, base = (v, c) => (near ? Math.max(0, near[c] - 4, Math.min(31, near[c] + 3, q(v))) : q(v));
  let mr = 0, mg = 0, mb = 0; for (const i of list) { mr += px[i * 3]; mg += px[i * 3 + 1]; mb += px[i * 3 + 2]; }
  for (let t = 0; t < 8; t++) {
    const mod = TABLE[t]; let ar = mr, ag = mg, ab = mb, was = -1;
    for (let turn = 0; turn < 4; turn++) { // each pixel takes a step, then the base moves to the middle of what is left
      const br = base(ar / 8, 0), bg = base(ag / 8, 1), bb = base(ab / 8, 2), now = br << 10 | bg << 5 | bb; if (now === was) break; was = now;
      const r = x(br), g = x(bg), l = x(bb); let e = 0; ar = ag = ab = 0;
      for (let k = 0; k < 8 && e < best.e; k++) {
        const o = list[k] * 3, pr = px[o], pg = px[o + 1], pb = px[o + 2]; let step = 0, least = Infinity;
        for (let j = 0; j < 4; j++) { const s = mod[j], u = clamp(r + s) - pr, v = clamp(g + s) - pg, w = clamp(l + s) - pb, d = u * u + v * v + w * w; if (d < least) { least = d; step = s; } }
        e += least; ar += pr - step; ag += pg - step; ab += pb - step;
      }
      if (e >= best.e) break; best.e = e; best.b = [br, bg, bb]; best.t = t;
    }
  }
  return best;
}
/** The colour word of two halves, and its error. */
function halves() {
  let e = Infinity, hi = 0;
  HALVES.forEach(([A, B], flip) => {
    for (const five of [true, false]) {
      const a = half(A, five), b = half(B, five, five ? a.b : null); if (a.e + b.e >= e) continue; e = a.e + b.e;
      hi = a.t << 5 | b.t << 2 | (five ? 2 : 0) | flip; RGB.forEach(c => { const s = 24 - 8 * c; hi |= five ? a.b[c] << s + 3 | (b.b[c] - a.b[c] & 7) << s : a.b[c] << s + 4 | b.b[c] << s; });
    }
  });
  return [hi >>> 0, e];
}
/** The same of T: the commonest colour and the one that is farthest from it, each in either place. */
function tee() {
  const gap = (i, j) => RGB.reduce((n, c) => n + (px[i * 3 + c] - px[j * 3 + c]) ** 2, 0), all = [...Array(16).keys()], alike = i => all.filter(j => !gap(i, j)).length;
  const a = all.reduce((m, i) => (alike(i) > alike(m) ? i : m), 0), f = all.reduce((m, i) => (gap(i, a) > gap(m, a) ? i : m), 0); let best = [0, Infinity];
  for (const pair of [[a, f], [f, a]]) {
    let [one, two] = pair.map(i => RGB.map(c => q4(px[i * 3 + c])));
    for (let turn = 0; turn < 3; turn++) {
      let pick = null;
      for (let d = 0; d < 8; d++) {
        const hi = teeWord(one, two, d), e = errorsOf(paints(hi)); if (pick && e >= pick.e) continue;
        const sum = [[0, 0, 0, 0], [0, 0, 0, 0]]; for (const i of all) { let m = 0; for (let j = 1; j < 4; j++) if (errs[i * 4 + j] < errs[i * 4 + m]) m = j; const s = sum[+(m > 0)], off = m === 1 ? DIST[d] : m === 3 ? -DIST[d] : 0; for (const c of RGB) s[c] += px[i * 3 + c] - off; s[3]++; }
        pick = { e, hi, sum };
      }
      if (pick.e < best[1]) best = [pick.hi, pick.e];
      const [n, m] = pick.sum.map((s, k) => (s[3] ? RGB.map(c => q4(s[c] / s[3])) : [one, two][k])); if (`${n} ${m}` === `${one} ${two}`) break; one = n; two = m;
    }
  }
  return best;
}
/** T is said by a red whose base and difference leave the range of 5 bits: its first bits are set so that they do. */
function teeWord([r1, g1, b1], [r2, g2, b2], d) {
  const high = r1 >> 2, low = r1 & 3, over = high + low > 3;
  return ((over ? 7 : 0) << 29 | high << 27 | (over ? 0 : 1) << 26 | low << 24 | g1 << 20 | b1 << 16 | r2 << 12 | g2 << 8 | b2 << 4 | d >> 1 << 2 | 2 | d & 1) >>> 0;
}
/** What the colour word `hi` says: four colours for each of two parts, and the part of each pixel. */
function paints(hi) {
  const colours = new Int16Array(24), part = new Uint8Array(16), set = (k, base, steps) => steps.forEach((s, j) => RGB.forEach(c => { colours[k * 12 + j * 3 + c] = clamp(base[c] + s); }));
  const red = hi >>> 27, diff = hi & 2, r2 = red + signed(hi >> 24 & 7);
  if (diff && (r2 < 0 || r2 > 31)) {
    const d = DIST[(hi >> 2 & 3) << 1 | hi & 1]; set(0, [hi >> 12, hi >> 8, hi >> 4].map(v => x4(v & 15)), [0, d, 0, -d]); set(0, [(hi >> 27 & 3) << 2 | hi >> 24 & 3, hi >> 20 & 15, hi >> 16 & 15].map(x4), [0]);
    return { colours, part };
  }
  const at = [24, 16, 8]; set(0, at.map(s => (diff ? x5(hi >> s + 3 & 31) : x4(hi >> s + 4 & 15))), TABLE[hi >> 5 & 7]); set(1, at.map(s => (diff ? x5((hi >> s + 3 & 31) + signed(hi >> s & 7)) : x4(hi >> s & 15))), TABLE[hi >> 2 & 7]);
  for (let i = 0; i < 16; i++) part[i] = hi & 1 ? +((i & 3) > 1) : +(i > 7);
  return { colours, part };
}
/** Fills `errs`; gives the error of the block when each pixel takes its best colour, or more than `most` as soon as it is more. */
function errorsOf({ colours, part }, most = Infinity) {
  let sum = 0;
  for (let i = 0; i < 16 && sum <= most; i++) {
    let least = Infinity; for (let j = 0, o = part[i] * 12; j < 4; j++, o += 3) { const u = colours[o] - px[i * 3], v = colours[o + 1] - px[i * 3 + 1], w = colours[o + 2] - px[i * 3 + 2], e = errs[i * 4 + j] = u * u + v * v + w * w; if (e < least) least = e; }
    sum += least;
  }
  return sum;
}
/** The pattern in which each pixel takes its best colour (`errs`). */
function pattern() {
  let lo = 0; for (let i = 0; i < 16; i++) { let m = 0; for (let j = 1; j < 4; j++) if (errs[i * 4 + j] < errs[i * 4 + m]) m = j; lo |= m >> 1 << i + 16 | (m & 1) << i; }
  return lo >>> 0;
}
/** How far the whole block goes to another colour: 16 times the squared error of its mean. */
function shift({ colours, part }, lo) {
  let r = 0, g = 0, b = 0;
  for (let i = 0; i < 16; i++) { const o = part[i] * 12 + ((lo >>> i + 16 & 1) << 1 | lo >>> i & 1) * 3; r += colours[o] - px[i * 3]; g += colours[o + 1] - px[i * 3 + 1]; b += colours[o + 2] - px[i * 3 + 2]; }
  return (r * r + g * g + b * b) / 16;
}

/**
 * The blocks of a picture: `rgba`, `w` x `h` pixels, both multiples of 4. `cheap`: the squared error over a block that 4 bytes may cost which the blocks before have not said. Such a
 * word packs into 2 bytes, so a file of thin lines halves, and its lines keep their place and nearly their colour. A colour word and a pattern that stood together before pack as one: they cost nothing,
 * two that did not cost half.
 */
export function encode(rgba, w, h, { cheap = 0 } = {}) {
  const src = new Uint32Array(rgba.buffer, rgba.byteOffset, w * h), out = new DataView(new ArrayBuffer(w * h / 2)), flat = new Map(), known = new Map(), lows = new Map(); let at = 0;
  const use = (map, k, v, most) => { map.delete(k); map.set(k, v); if (map.size > most) map.delete(map.keys().next().value); };
  function block(same) {
    let [hi, e] = halves(); if (e > 300) { const [t, te] = tee(); if (te < e) { hi = t; e = te; } }
    const fresh = { ...paints(hi), said: new Set() }; errorsOf(fresh); if (!cheap || same) return [hi, pattern()];
    const tries = []; let most = Infinity; // the best words that are known, and the new one
    for (const [word, p] of known) { const n = errorsOf(p, most); if (n >= most) continue; tries.push({ word, p, e: n, more: 0 }); if (tries.length > TRIES) { tries.sort((a, b) => a.e - b.e).pop(); } if (tries.length === TRIES) most = Math.max(...tries.map(t => t.e)); }
    if (!known.has(hi)) tries.push({ word: hi, p: fresh, e, more: cheap });
    let best = { cost: Infinity };
    for (const { word, p, e, more } of tries) {
      if (e + more >= best.cost) continue; errorsOf(p);
      const own = pattern(), cost = e + more + (p.said.has(own) ? 0 : cheap) + shift(p, own) * TINT; if (cost < best.cost) best = { cost, word, p, lo: own };
      for (const lo of lows.keys()) { let n = more + (p.said.has(lo) ? 0 : cheap / 2); for (let i = 0; i < 16 && n < best.cost; i++) n += errs[i * 4 + ((lo >>> i + 16 & 1) << 1 | lo >>> i & 1)]; if (n < best.cost && (n += shift(p, lo) * TINT) < best.cost) best = { cost: n, word, p, lo }; }
    }
    best.p.said.add(best.lo); use(known, best.word, best.p, KEEP); use(lows, best.lo, 1, LOWS); return [best.word, best.lo];
  }
  for (let y = 0; y < h; y += 4) for (let x = 0; x < w; x += 4, at += 8) {
    const o = y * w + x, first = src[o]; let same = true; for (let i = 0; i < 16; i++) { const v = src[o + (i & 3) * w + (i >> 2)]; same &&= v === first; px[i * 3] = v & 255; px[i * 3 + 1] = v >> 8 & 255; px[i * 3 + 2] = v >> 16 & 255; }
    const words = (same && flat.get(first)) || block(same); if (same) flat.set(first, words);
    out.setUint32(at, words[0]); out.setUint32(at + 4, words[1]);
  }
  return new Uint8Array(out.buffer);
}
/** The pixels of `blocks` as RGBA, for the tests and for who wants to look at a file. */
export function decode(blocks, w, h) {
  const out = new Uint8Array(w * h * 4).fill(255), data = new DataView(blocks.buffer, blocks.byteOffset, blocks.byteLength); let at = 0;
  for (let y = 0; y < h; y += 4) for (let x = 0; x < w; x += 4, at += 8) {
    const { colours, part } = paints(data.getUint32(at)), lo = data.getUint32(at + 4);
    for (let i = 0; i < 16; i++) { const o = part[i] * 12 + ((lo >>> i + 16 & 1) << 1 | lo >>> i & 1) * 3; out.set(colours.subarray(o, o + 3), ((y + (i & 3)) * w + x + (i >> 2)) * 4); }
  }
  return out;
}
