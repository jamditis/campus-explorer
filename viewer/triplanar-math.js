// Which sides of a surface the ground and wall shader reads its pictures from (ground-look.js `texturize`). A picture lies on a
// surface along the three axes of the world, each side weighed by how much the surface faces it. Level ground and a wall
// along an axis face one side alone, and the relief is gone 120 m away: what would count nothing is not read.
// GLSL and the same formula in JavaScript (tests/triplanar.test.mjs). Shingles lie on their slope instead: one side, whatever way it looks.

import { SHINGLE } from './cladding-math.js';
import { cellDiceGLSL } from './noise-math.js';

/** A side with less than this share is not read. The others lose as much, so a side comes in from nothing: no line on a slope. */
export const CUT = 0.02;
/** Metres from the eye where the relief is gone. */
export const RELIEF_END = 120;
// under this share of the leading side, a neighbour pixel may lead with another side: no detail level from the pixel steps
const SURE = 0.75;

/** The share of each side (seen along x, y, z) for the unit normal `n`; they sum to 1. */
export function shares(n) {
  const w = n.map(x => (x * x) ** 2), all = w[0] + w[1] + w[2], c = w.map(x => Math.max(x / all - CUT, 0)), left = c[0] + c[1] + c[2];
  return c.map(x => x / left);
}

/** How many sides the shader reads for the shares `w`. */
export const reads = w => w.filter(x => x > 0).length;

/** The normal under the relief `t` (a normal map's reading for each side, -1 to 1) for the unit normal `n`: whiteout blend in the world. */
export function relief(n, w, t) {
  const b = [0, 0, 0], add = (k, x, y, z) => { b[0] += x * w[k]; b[1] += y * w[k]; b[2] += z * w[k]; };
  if (w[0] > 0) add(0, Math.abs(t[0][2]) * n[0], t[0][1] + n[1], t[0][0] + n[2]);
  if (w[1] > 0) add(1, t[1][0] + n[0], Math.abs(t[1][2]) * n[1], t[1][1] + n[2]);
  if (w[2] > 0) add(2, t[2][0] + n[0], t[2][1] + n[1], Math.abs(t[2][2]) * n[2]);
  const l = Math.hypot(...b); return b.map(x => x / l);
}

const f = x => (Number.isInteger(x) ? x.toFixed(1) : String(x));

/**
 * `tpShares(n)`, and `tpSample(p, w, dx, dy)`: the colour picture at `p` (repeats) by the shares `w`; `dx` and `dy` are the
 * steps of `p` to the next pixels. The leading side is read as any texture is; the others, and it as well where the
 * neighbours may lead with another, with those steps, because a read inside a branch has no detail level of its own.
 */
export const TRIPLANAR_GLSL = `
          vec3 tpShares(vec3 n) {
            vec3 w = n * n; w *= w; w = max(w / (w.x + w.y + w.z) - ${f(CUT)}, 0.0);
            return w / (w.x + w.y + w.z);
          }
          vec4 tpSample(vec3 p, vec3 w, vec3 dx, vec3 dy) {
            float lead = max(w.x, max(w.y, w.z)); bool isY = w.y == lead, isX = !isY && w.x == lead;
            vec4 c = texture2D(tpMap, isY ? p.xz : isX ? p.zy : p.xy);
            if (lead < 1.0) {
              bool sure = lead > ${f(SURE)}; c *= sure ? lead : 0.0;
              if (w.x > 0.0 && !(sure && isX)) c += textureGrad(tpMap, p.zy, dx.zy, dy.zy) * w.x;
              if (w.y > 0.0 && !(sure && isY)) c += textureGrad(tpMap, p.xz, dx.xz, dy.xz) * w.y;
              if (w.z > 0.0 && (!sure || isX || isY)) c += textureGrad(tpMap, p.xy, dx.xy, dy.xy) * w.z;
            }
            return c;
          }`;

/** For a picture that lies along the slopes: `tpEave(n)`, the level way along a slope with the normal `n` (x and z), and `tpSlope(n)`, the place on the
 * picture: metres along the eave and up the slope, times `tpScale`. The way up comes from the height alone, so that each course is level. One read for each picture. */
export const SLOPE_GLSL = `
          vec2 tpEave(vec3 n) { return length(n.xz) > 1e-3 ? normalize(vec2(n.z, -n.x)) : vec2(1.0, 0.0); }
          vec2 tpSlope(vec3 n) { return vec2(dot(vTpPos.xz, tpEave(n)), vTpPos.y / max(length(n.xz), 0.05)) * tpScale; }
          ${cellDiceGLSL('tpDice')}
          float tpTab(vec2 p, vec2 dx, vec2 dy) { // the tone of a shingle; gone where a pixel sees a few of them
            vec2 q = p * vec2(${f(SHINGLE.size / SHINGLE.tab)}, ${f(SHINGLE.size / SHINGLE.course)}); float row = floor(q.y);
            return 1.0 + 0.34 * (tpDice(vec2(floor(q.x + 0.5 * mod(row, 2.0)), row)) - 0.5) * (1.0 - smoothstep(0.5, 2.5, ${f(SHINGLE.size / SHINGLE.course)} * max(length(dx), length(dy))));
          }`;

/** How much of the relief is left at a pixel, by its distance. */
export const FADE = `clamp(1.0 - length(vViewPosition) / ${f(RELIEF_END)}, 0.0, 1.0)`;

/** `tpRelief`: the world normal under the relief, for a pixel that has some (`FADE` over 0). */
export const RELIEF_GLSL = `
          vec3 tpRelief(vec3 n, vec3 p, vec3 w, vec3 dx, vec3 dy) {
            vec3 b = vec3(0.0), t;
            if (w.x > 0.0) { t = textureGrad(tpNMap, p.zy, dx.zy, dy.zy).xyz * 2.0 - 1.0; b += vec3(abs(t.z) * n.x, t.y + n.y, t.x + n.z) * w.x; }
            if (w.y > 0.0) { t = textureGrad(tpNMap, p.xz, dx.xz, dy.xz).xyz * 2.0 - 1.0; b += vec3(t.x + n.x, abs(t.z) * n.y, t.y + n.z) * w.y; }
            if (w.z > 0.0) { t = textureGrad(tpNMap, p.xy, dx.xy, dy.xy).xyz * 2.0 - 1.0; b += vec3(t.xy + n.xy, abs(t.z) * n.z) * w.z; }
            return normalize(b);
          }`;
