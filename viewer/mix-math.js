// A picture of the ground without its repeat, and paint on it that wears (look.js, the rows of viewer/surfaces.js with `mix`).
// The way: iquilezles.org/articles/texturerepetition, the third one. Needs `wrNoise` (NOISE_GLSL in wear-math.js).

/** How much paint is gone: everywhere, more in one patch than in the next, more on the few `old` places, and more where wheels go (`rolled`). UNVERIFIED, set by eye. */
export const WORN = { all: 0.02, patch: 0.08, old: 0.20, rolled: 0.16 };
/** An old place: where the slow noise is over the first number, in full over the second. */
export const OLD = [0.70, 0.86];

/**
 * `mixPlane(p, n)`: the two metres of a place that the picture lies on, for a face with the normal `n`.
 * `mixTurn(g, k)`, `mixMove(k)`: how the picture lies in step `k` of the slow noise, a quarter turn on from step to step, and moved.
 * `mixRead(map, at, scale, slow, fine)`: the picture at `at` (metres). With `fine` (medium and high) two reads, this step's and the next one's, blended
 * first in the dark of the grain; on a phone one read, bent by the `slow` noise.
 * `mixBare(at, keep, slow, rolled, px)`: the share of paint that is gone at `at`: `keep`, how long it stays at this point of the picture; `rolled`, how much
 * traffic goes over it, 0 to 1 (a town's crossings have it in the fourth colour number of their points: tools/town/paving.py `rolled`); `px` metres to a pixel.
 */
export const MIX_GLSL = `
          vec2 mixPlane(vec3 p, vec3 n) { return abs(n.y) > 0.5 ? p.xz : vec2(p.x + p.z, p.y); }
          vec2 mixTurn(vec2 g, float k) { float o = mod(k, 2.0), s = mod(k, 4.0) < 1.5 ? 1.0 : -1.0; return vec2(s * mix(-g.y, g.x, o), s * mix(g.x, g.y, o)); }
          vec2 mixMove(float k) { return vec2(sin(3.0 * k) * 9.0, sin(7.0 * k) * 9.0); }
          vec4 mixRead(sampler2D map, vec2 at, float scale, float slow, float fine) {
            vec2 g = at * scale;
            if (fine < 0.5) return texture2D(map, g + vec2(2.3, -1.7) * slow);
            vec2 gx = dFdx(g), gy = dFdy(g); float l = wrNoise(at / 4.7 + 3.0) * 8.0, i = floor(l), j = i + 1.0;
            vec4 a = textureGrad(map, mixTurn(g, i) + mixMove(i), mixTurn(gx, i), mixTurn(gy, i)), b = textureGrad(map, mixTurn(g, j) + mixMove(j), mixTurn(gx, j), mixTurn(gy, j));
            return mix(a, b, smoothstep(0.2, 0.8, l - i - 0.3 * (a.r - b.r)));
          }
          float mixBare(vec2 at, float keep, float slow, float rolled, float px) {
            float n = wrNoise(at / 0.8 + 17.0), w = ${WORN.all} + ${WORN.patch.toFixed(2)} * n * n + max(${WORN.old} * smoothstep(${OLD[0].toFixed(2)}, ${OLD[1]}, slow), ${WORN.rolled} * rolled) * (0.4 + 0.9 * n);
            return mix(1.0 - smoothstep(w - 0.10, w + 0.10, keep), w, smoothstep(0.02, 0.10, px)); // far away the chips run together
          }`;
