// What use and weather leave on large surfaces (look.js). All of it comes from the place alone: no picture is read, nothing
// repeats, and nothing moves with the eye. What a pixel no longer shows apart pales, so that nothing flickers from afar.
// How strong each is: UNVERIFIED, set by eye.

import { cellDiceGLSL } from './noise-math.js';

/**
 * `wrNoise(p)`: value noise, 0 to 1, in cells one unit wide. The numbers of the four corners come from whole numbers, as in
 * noise-math.js and for its reason, but in one go and with one stirring less: half the work, and good enough for soft patches.
 */
export const NOISE_GLSL = `
          float wrNoise(vec2 p) {
            vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
            highp uvec2 q = uvec2(ivec2(i)) * uvec2(1597334673u, 3812015801u);
            highp uvec4 n = (q.xxxx + uvec4(0u, 1597334673u, 0u, 1597334673u)) ^ (q.yyyy + uvec4(0u, 0u, 3812015801u, 3812015801u));
            vec4 h = vec4(((n ^ (n >> 15)) * 2246822519u) >> 8) / 16777216.0;
            h.xy = mix(h.xy, h.zw, f.y); return mix(h.x, h.y, f.x);
          }`;
/** The same number in JavaScript, at the corner (x, y): tests/wear.test.mjs. */
export function wearDice(x, y) { const n = Math.imul(x, 1597334673) ^ Math.imul(y, 3812015801); return (Math.imul(n ^ (n >>> 15), 2246822519) >>> 8) / 16777216; }

/**
 * `wrLawn(p, px, fine)`: the factor on a lawn's colour at `p` (metres), `px` metres to a pixel: soft patches some 8 m wide, lush
 * to sun-dried, and with `fine` (medium and high) clover and thin places a metre or two wide.
 */
export const LAWN_GLSL = `${NOISE_GLSL}
          float wrPatch = 0.0; // the patch at this pixel: -0.5 lush, 0.5 dried
          vec3 wrLawn(vec2 p, float px, float fine) {
            float a = (wrNoise(mat2(0.8, 0.6, -0.6, 0.8) * p / 8.0) - 0.5) * (1.0 - smoothstep(2.0, 6.0, px));
            wrPatch = a;
            vec3 k = 1.0 + a * vec3(0.62, 0.40, 0.30);
            if (fine > 0.5 && px < 0.7) {
              float b = wrNoise(mat2(0.6, -0.8, 0.8, 0.6) * p / 1.7 + 31.0), on = 1.0 - smoothstep(0.25, 0.7, px);
              k *= mix(vec3(1.0), vec3(0.72, 0.90, 0.95), on * smoothstep(0.58, 0.80, b - 0.35 * a));
              k *= mix(vec3(1.0), vec3(1.30, 1.08, 1.05), on * smoothstep(0.62, 0.90, 1.0 - b + 0.5 * a));
            }
            return k;
          }`;

/** How much of the winter's change of colour a lawn takes, [r, g, b], where it stays lush and where it goes to straw. UNVERIFIED, by eye. */
export const WINTER_PATCH = { lush: [0.6, 0.6, 0.6], straw: [3.4, 0.92, 0.7] };
/**
 * `wrWinter(c, lawn, dry)`: the factor on the land's colour `c` in its season: `lawn` (season-math.js lawnOn) as far as `c` is green, so streets, water, built
 * land and straw keep their colour; uneven by `dry`, the patch at this pixel (`wrPatch`), as frost and feet leave it.
 */
export const WINTER_GLSL = `
          vec3 wrWinter(vec3 c, vec3 lawn, float dry) {
            return 1.0 + clamp(4.0 - 4.0 * max(c.r, c.b) / max(c.g, 0.001), 0.0, 1.0) * (lawn - 1.0) * mix(vec3(${WINTER_PATCH.lush.join(', ')}), vec3(${WINTER_PATCH.straw.join(', ')}), clamp(0.5 + 1.3 * dry, 0.0, 1.0));
          }`;

/** `wrRepair(p, share)`: a mended place in a `share` of the fields of 12 by 8 m, square or as long as a trench: how far outside its side `p` is
 * (metres, less than 0 inside), and a number of its own, 0 to 1; less than 0 in a field without one. */
const REPAIR_GLSL = `vec2 wrRepair(vec2 p, float share) {
            vec2 q = p / vec2(12.0, 8.0), i = floor(q);
            if (wrDice(i + 3.0) >= share) return vec2(99.0, -1.0);
            vec2 e = vec2(0.5 + 3.2 * wrDice(i + 11.0) * wrDice(i + 29.0), 0.4 + 1.0 * wrDice(i + 23.0)), c = (q - i - 0.5) * vec2(12.0, 8.0);
            e = abs(wrDice(i + 41.0) < 0.5 ? c : c.yx) - e;
            return vec2(max(e.x, e.y), wrDice(i + 37.0));
          }`;

/**
 * The recipes of wear, which the rows of viewer/surfaces.js name: `numbers`, the strengths that a row gives, in the order of `wear` in the
 * shader (one that it does not give is 0), `call`, and `phone`: drawn on low quality too.
 * ground: `wide` light and dark, the share of places with sealed `cracks`, of fields with a mended place (`mends`), and of places with the oil `drops` of cars that stood.
 * squares: how far the `tone` of a walk's squares differs. side: the `dirt` on the side of a kerb.
 * flatroof: the `dirt` of a flat roof, the width of a `sheet` in metres and that of a dark roof (`narrow`), and the share of fields with a mended place. It takes the colour
 * and gives it back, on the points that lie flat (FLAT) alone.
 */
export const RECIPES = {
  ground: { numbers: ['wide', 'cracks', 'mends', 'drops'], call: 'wrGround(vTpPos.xz, px, tpAge)' },
  squares: { numbers: ['tone'], call: 'wrSquare(walkSquare(vTpPos.xz, vWay), px, tpAge.x)', phone: true },
  side: { numbers: ['dirt'], call: 'wrSide(vTpPos.xz, px, normalize(vTpNrm).y, tpAge.x)' },
  flatroof: { numbers: ['dirt', 'sheet', 'narrow', 'mends'], call: 'wrRoof(diffuseColor.rgb, vTpPos.xz, WR_WAY, px, tpAge)', phone: true },
};

/**
 * The text of the recipes. Each answers (the factor on the light, the change of the roughness) at `p` (metres), `px` metres to a pixel: tar
 * and oil are smooth, a new patch is dull. Mended places have their sides along the town's main streets. `up`: the height of the normal.
 */
export const WEAR_GLSL = `${NOISE_GLSL}
          ${cellDiceGLSL('wrDice')}
          ${REPAIR_GLSL}
          // a sealed crack in each strip of 7 m across v.x: it wanders with the noise w and runs only on part of its way
          float wrCrack(vec2 v, float w, float px, float share) {
            float x = v.x + 1.6 * w, i = floor(x / 7.0); vec2 at = vec2(i, floor(v.y / 9.0 + wrDice(vec2(i, 5.0))));
            float d = abs(x - (i + 0.2 + 0.6 * wrDice(vec2(i, 2.0))) * 7.0), y = abs(fract(v.y / 9.0 + wrDice(vec2(i, 5.0))) - 0.5);
            return step(wrDice(at), share) * (1.0 - smoothstep(0.008, 0.008 + max(px, 0.008), d)) * (1.0 - smoothstep(0.34, 0.44, y)) * min(1.0, 0.03 / px);
          }
          float wrPaint = 0.0; // road paint at this pixel, on a surface with its own sheet: no crack is drawn over it
          vec2 wrGround(vec2 p, float px, vec4 wear) {
            p = vec2(0.9945 * p.x + 0.1045 * p.y, 0.9945 * p.y - 0.1045 * p.x); // along the main streets: most walks run so
            float n = wrNoise(p / 11.0), near = 1.0 - smoothstep(0.5, 1.2, px);
            vec2 k = vec2(1.0 + wear.x * (n - 0.5) * (1.0 - smoothstep(3.0, 8.0, px)), -0.25 * wear.x * n);
            if (near <= 0.0) return k;
            float w = wrNoise(p / 1.9) + 0.25 * wrNoise(p / 0.45), tar = near * max(wrCrack(p, w, px, wear.y), wrCrack(p.yx + 400.0, w, px, wear.y));
            vec2 r = wrRepair(p, wear.z);
            if (r.y >= 0.0) {
              float s = r.x, inside = near * (1.0 - smoothstep(-px, px, s)), fresh = step(r.y, 0.65);
              k.x *= 1.0 + mix(0.20, -0.34, fresh) * inside; k.y += 0.10 * fresh * inside; tar *= 1.0 - inside;
              tar = max(tar, 0.8 * near * (1.0 - smoothstep(0.025, 0.025 + max(px, 0.02), abs(s))) * min(1.0, 0.1 / px));
            }
            tar *= 1.0 - wrPaint; k.x *= 1.0 - 0.5 * tar; k.y -= 0.10 * tar;
            if (wear.w > 0.0) {
              vec2 o = p / 2.6, j = floor(o); float away = 2.6 * length(o - j - 0.3 - 0.4 * vec2(wrDice(j + 51.0), wrDice(j + 67.0)));
              float oil = near * step(wrDice(j + 79.0), wear.w) * (1.0 - smoothstep(0.05, 0.2 + 0.3 * wrDice(j + 83.0), away));
              k.x *= 1.0 - 0.45 * oil; k.y -= 0.15 * oil;
            }
            return k;
          }
          vec2 wrSquare(vec2 i, float px, float tone) {
            float a = wrDice(i), far = 1.0 - smoothstep(0.5, 1.4, px); // one in fourteen is new and light, one in fourteen old and dark
            return vec2(1.0 + far * tone * (a - 0.5 + 0.55 * step(0.93, a) - 0.55 * step(a, 0.07)), 0.0);
          }
          vec2 wrSide(vec2 p, float px, float up, float dirt) {
            float side = 1.0 - smoothstep(0.3, 0.8, up);
            return vec2(1.0 - side * dirt * (1.0 + wrNoise(p / 0.9) * (1.0 - smoothstep(0.2, 0.6, px))), 0.0);
          }
          // the colour c of a flat roof and the change of its roughness: dirt, the rings of dried puddles, mended places, and sheets with their seams. Gravel has dirt and bald places
          vec4 wrRoof(vec3 c, vec2 p, float way, float px, vec4 wear) {
            float l = dot(c, vec3(0.2126, 0.7152, 0.0722)), n = wrNoise(p / 6.5), m = px < 0.8 ? wrNoise(p / 1.1 + 9.0) : 0.5, dark = step(l, 0.12);
            if (way > ${(190 / 255).toFixed(3)}) return vec4(c * (1.0 + 0.34 * (n - 0.5) + 0.26 * (m - 0.5)), 0.1);
            float e = n + 0.14 * m, pool = smoothstep(0.66, 0.72, e), ring = pool * (1.0 - smoothstep(0.72, 0.86, e));
            c *= (1.0 + wear.x * (n - 0.5 + 0.54 * (m - 0.5)) - 0.06 * pool) * mix(vec3(1.0), dark > 0.5 ? vec3(1.5) : vec3(0.84, 0.80, 0.74), 0.55 * ring * (0.4 + m));
            float wide = mix(wear.y, wear.z, dark), rough = 0.16 * ring - 0.12 * n;
            if (px < 0.3 * wide) {
              float a = way * ${(255 * Math.PI / 180).toFixed(5)}, s = sin(a), t = cos(a), on = 1.0 - smoothstep(0.08, 0.3, px / wide); p = vec2(t * p.x - s * p.y, s * p.x + t * p.y);
              float u = p.y / wide, d = abs(u - floor(u + 0.5)) * wide;
              float k = 0.10 * (wrDice(vec2(floor(u), 5.0)) - 0.5) - 0.26 * (1.0 - smoothstep(0.02, 0.02 + max(px, 0.02), d)) * min(1.0, 0.06 / px) - 0.08 * (1.0 - smoothstep(0.0, 0.25, d));
              vec2 r = wrRepair(p, wear.w); // a mended place is a new sheet: clean on a white roof, black on a dark one
              k = mix(k, mix(0.16, -0.35, dark) * (0.5 + r.y), 1.0 - smoothstep(-px, px, r.x)) - 0.16 * (1.0 - smoothstep(0.02, 0.02 + max(px, 0.02), abs(r.x))) * min(1.0, 0.06 / px);
              c *= 1.0 + on * k;
            }
            return vec4(c, rough);
          }`;

/** A point's fourth colour number under `FLAT` lies on a flat roof: the way of its sheets in degrees / 255 (roof-math.js `flatRoofs`), or `GRAVEL`. */
export const FLAT = 0.9, GRAVEL = 200;
/**
 * The age of a flat roof: [r, g, b (linear), is it gravel]. `seed`: the roof's own number. Dirt takes the white from a white membrane, more on an old one,
 * and an old dark roof has faded. Gravel lies on warm roofs and on some of the grey ones. UNVERIFIED: which roof is how old, and which has gravel.
 */
export function roofAge(r, g, b, seed) {
  const light = 0.2126 * r + 0.7152 * g + 0.0722 * b, white = Math.min(Math.max((light - 0.3) / 0.35, 0), 1), dark = Math.min(Math.max((0.12 - light) / 0.06, 0), 1);
  const k = (1 - white * (0.18 + 0.5 * seed)) * (1 + dark * 1.1 * seed), warm = white * 0.1 * seed;
  return [r * k, g * k * (1 - warm / 2), b * k * (1 - warm), r - b > 0.16 * r || (light > 0.1 && light < 0.5 && (seed * 7) % 1 < 0.35)];
}
