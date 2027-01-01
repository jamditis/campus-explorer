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
          vec3 wrLawn(vec2 p, float px, float fine) {
            float a = (wrNoise(mat2(0.8, 0.6, -0.6, 0.8) * p / 8.0) - 0.5) * (1.0 - smoothstep(2.0, 6.0, px));
            vec3 k = 1.0 + a * vec3(0.62, 0.40, 0.30);
            if (fine > 0.5 && px < 0.7) {
              float b = wrNoise(mat2(0.6, -0.8, 0.8, 0.6) * p / 1.7 + 31.0), on = 1.0 - smoothstep(0.25, 0.7, px);
              k *= mix(vec3(1.0), vec3(0.72, 0.90, 0.95), on * smoothstep(0.58, 0.80, b - 0.35 * a));
              k *= mix(vec3(1.0), vec3(1.30, 1.08, 1.05), on * smoothstep(0.62, 0.90, 1.0 - b + 0.5 * a));
            }
            return k;
          }`;

/**
 * The recipes of wear, which the rows of viewer/surfaces.js name: `numbers`, the strengths that a row gives, in the order of `wear` in the
 * shader (one that it does not give is 0), `call`, and `phone`: drawn on low quality too.
 * ground: `wide` light and dark, the share of places with sealed `cracks`, of fields with a mended place (`mends`), and of places with the oil `drops` of cars that stood.
 * squares: how far the `tone` of a walk's squares differs. side: the `dirt` on the side of a kerb.
 */
export const RECIPES = {
  ground: { numbers: ['wide', 'cracks', 'mends', 'drops'], call: 'wrGround(vTpPos.xz, px, tpAge)' },
  squares: { numbers: ['tone'], call: 'wrSquare(walkSquare(vTpPos.xz, vWay), px, tpAge.x)', phone: true },
  side: { numbers: ['dirt'], call: 'wrSide(vTpPos.xz, px, normalize(vTpNrm).y, tpAge.x)' },
};

/**
 * The text of the recipes. Each answers (the factor on the light, the change of the roughness) at `p` (metres), `px` metres to a pixel: tar
 * and oil are smooth, a new patch is dull. Mended places have their sides along the town's main streets. `up`: the height of the normal.
 */
export const WEAR_GLSL = `${NOISE_GLSL}
          ${cellDiceGLSL('wrDice')}
          // a sealed crack in each strip of 7 m across v.x: it wanders with the noise w and runs only on part of its way
          float wrCrack(vec2 v, float w, float px, float share) {
            float x = v.x + 1.6 * w, i = floor(x / 7.0); vec2 at = vec2(i, floor(v.y / 9.0 + wrDice(vec2(i, 5.0))));
            float d = abs(x - (i + 0.2 + 0.6 * wrDice(vec2(i, 2.0))) * 7.0), y = abs(fract(v.y / 9.0 + wrDice(vec2(i, 5.0))) - 0.5);
            return step(wrDice(at), share) * (1.0 - smoothstep(0.02, 0.02 + max(px, 0.015), d)) * (1.0 - smoothstep(0.34, 0.44, y)) * min(1.0, 0.07 / px);
          }
          vec2 wrGround(vec2 p, float px, vec4 wear) {
            p = vec2(0.9945 * p.x + 0.1045 * p.y, 0.9945 * p.y - 0.1045 * p.x); // along the main streets: most walks run so
            float n = wrNoise(p / 11.0), near = 1.0 - smoothstep(0.5, 1.2, px);
            vec2 k = vec2(1.0 + wear.x * (n - 0.5) * (1.0 - smoothstep(3.0, 8.0, px)), -0.25 * wear.x * n);
            if (near <= 0.0) return k;
            float w = wrNoise(p / 1.9) + 0.25 * wrNoise(p / 0.45), tar = near * max(wrCrack(p, w, px, wear.y), wrCrack(p.yx + 400.0, w, px, wear.y));
            // a repair in some of the fields of 12 by 8 m, often as long as a trench
            vec2 q = p / vec2(12.0, 8.0), i = floor(q);
            if (wrDice(i + 3.0) < wear.z) {
              vec2 e = vec2(0.5 + 3.2 * wrDice(i + 11.0) * wrDice(i + 29.0), 0.4 + 1.0 * wrDice(i + 23.0)), c = (q - i - 0.5) * vec2(12.0, 8.0);
              e = abs(wrDice(i + 41.0) < 0.5 ? c : c.yx) - e;
              float s = max(e.x, e.y), inside = near * (1.0 - smoothstep(-px, px, s)), fresh = step(wrDice(i + 37.0), 0.65);
              k.x *= 1.0 + mix(0.20, -0.34, fresh) * inside; k.y += 0.10 * fresh * inside; tar *= 1.0 - inside;
              tar = max(tar, 0.8 * near * (1.0 - smoothstep(0.025, 0.025 + max(px, 0.02), abs(s))) * min(1.0, 0.1 / px));
            }
            k.x *= 1.0 - 0.5 * tar; k.y -= 0.10 * tar;
            if (wear.w > 0.0) {
              vec2 o = p / 2.6, j = floor(o); float r = 2.6 * length(o - j - 0.3 - 0.4 * vec2(wrDice(j + 51.0), wrDice(j + 67.0)));
              float oil = near * step(wrDice(j + 79.0), wear.w) * (1.0 - smoothstep(0.05, 0.2 + 0.3 * wrDice(j + 83.0), r));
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
          }`;
