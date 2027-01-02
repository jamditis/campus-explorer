// The "terrazzo" texture, drawn in code: the polished floor of the college, a grey ground full of small long chips of
// stone, darker and lighter, after the photographs of its lounge. They lie without an order and in every direction, so the floor shows
// no repeat and no way. RGB keeps the mid-grey mean (about sRGB 160) that look.js expects of every category's texture; alpha is height,
// and level: the floor is polished. Chip sizes are UNVERIFIED, by eye.
export const TERRAZZO = { size: 1.4, px: 512, chips: 23000, chip: [0.0045, 0.0105], relief: 0, tone: 168 };

/** Numbers from 0 to 1, always the same ones. */
function* dice(seed) {
  for (let h = seed; ;) { h = (h + 0x6d2b79f5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; yield ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
}

/** What a chip adds to the tone of the ground, by a number from 0 to 1: half are darker, half lighter, few far from it. */
export const chipTone = r => (r < 0.08 ? -88 : r < 0.32 ? -58 : r < 0.55 ? -32 : r < 0.9 ? 22 : 46);

/** RGBA pixels of one tile, px x px, seamless: a chip that leaves it on one side comes in on the other. */
export function terrazzoPixels({ size, px, chips, chip: [least, most], tone } = TERRAZZO) {
  const sum = new Float32Array(px * px).fill(tone), next = dice(41), roll = () => next.next().value;
  for (let i = 0; i < chips; i++) {
    const x = roll() * px, y = roll() * px, turn = roll() * Math.PI, c = Math.cos(turn), s = Math.sin(turn);
    const a = (least + (most - least) * roll() ** 2) * px / size / 2, b = a * (0.35 + 0.35 * roll()), own = tone + chipTone(roll()), far = Math.ceil(a + 1);
    for (let v = Math.floor(y) - far; v <= y + far; v++) for (let u = Math.floor(x) - far; u <= x + far; u++) {
      const dx = u + 0.5 - x, dy = v + 0.5 - y, r = Math.hypot((dx * c + dy * s) / a, (dy * c - dx * s) / b);
      const on = Math.min(1, Math.max(0, (1 - r) * b + 0.5)); // a soft edge, a pixel wide
      if (on > 0) { const k = ((v + px) % px) * px + (u + px) % px; sum[k] += (own - sum[k]) * on; }
    }
  }
  const out = new Uint8Array(px * px * 4);
  for (let k = 0; k < sum.length; k++) { out[4 * k] = sum[k] + 0.5; out[4 * k + 1] = sum[k] + 0.5; out[4 * k + 2] = sum[k] - 1.5; out[4 * k + 3] = 200; }
  return out;
}
