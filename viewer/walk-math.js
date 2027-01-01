// The joints of a concrete walk: squares of 1.5 m, drawn in the ground shader (look.js `texturize`), no triangles. Each point
// of such a walk carries `_way` (tools/town/dips.py `joints`): the way of its kerb in whole degrees, 0 to 179, and 180 more
// where the paving is broad; as a share of 360. A narrow walk has joints across it only: it is one square wide.

/** Metres between two joints, and half the width of one. */
export const SQUARE = 1.5, HALF = 0.007;
/** How much light a joint keeps. */
export const KEEP = 0.5;
export const NAMED = /walk_squares/i;

const f = x => (Number.isInteger(x) ? x.toFixed(1) : String(x));

/** { turn, broad }: what `way` says. */
export function unpack(way) { const d = Math.round(way * 360) % 360; return { turn: d % 180, broad: d >= 180 }; }

/** Metres from the point (x, z) of the world to the nearest joint. */
export function toJoint(x, z, way) {
  const { turn, broad } = unpack(way), a = turn * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  const near = v => Math.abs(v / SQUARE - Math.round(v / SQUARE)) * SQUARE, across = near(x * c - z * s);
  return broad ? Math.min(across, near(x * s + z * c)) : across;
}

/** `walkJoint(p, way, dx, dy)`: 0 to 1, how much of a joint a pixel shows; `dx`, `dy`: the steps of `p` to the next pixels. A joint
 * thinner than a pixel pales, so that a walk far away does not flicker. */
export const WALK_GLSL = `
          float walkLine(float v, float px) {
            float d = abs(v / ${f(SQUARE)} - floor(v / ${f(SQUARE)} + 0.5)) * ${f(SQUARE)};
            return (1.0 - smoothstep(${f(HALF)}, ${f(HALF)} + max(px, 0.003), d)) * min(1.0, ${f(HALF * 3)} / max(px, 1e-4));
          }
          float walkJoint(vec2 p, float way, vec2 dx, vec2 dy) {
            float d = floor(way * 360.0 + 0.5), broad = step(179.5, d), a = radians(d - 180.0 * broad);
            vec2 u = vec2(cos(a), -sin(a)), v = vec2(-u.y, u.x);
            float k = walkLine(dot(p, u), abs(dot(dx, u)) + abs(dot(dy, u)));
            return max(k, broad * walkLine(dot(p, v), abs(dot(dx, v)) + abs(dot(dy, v))));
          }
          vec2 walkSquare(vec2 p, float way) { // which square this is: whole numbers, the second one 0 on a narrow walk
            float d = floor(way * 360.0 + 0.5), broad = step(179.5, d), a = radians(d - 180.0 * broad);
            vec2 u = vec2(cos(a), -sin(a));
            return floor(vec2(dot(p, u), broad * dot(p, vec2(-u.y, u.x))) / ${f(SQUARE)});
          }`;
