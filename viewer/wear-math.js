// What use and weather leave on large surfaces (look.js). All of it comes from the place alone: no picture is read, nothing
// repeats, and nothing moves with the eye. What a pixel no longer shows apart pales, so that nothing flickers from afar.
// How strong each is: UNVERIFIED, set by eye.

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
