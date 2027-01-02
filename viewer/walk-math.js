// The joints of a concrete walk: a saw cut between two slabs, drawn in the ground shader (ground-look.js `texturize`), no triangles. Each point of such a walk carries `_way`:
// the way along it in whole degrees, 0 to 179, and 180 more where the paving is broad; as a share of 360. A narrow walk has joints across it only: it is one slab wide.
// The town's come from its kerbs (tools/town/dips.py `joints`), the campus's from its walks (tools/web-export/walk_ways.mjs). How long a slab is: `pave` of the row in surfaces.js.
import { cellDiceGLSL } from './noise-math.js';

/** Half the width of a joint, in metres, and how much light it keeps. */
export const HALF = 0.007, KEEP = 0.5;
/** The way of a point that has no joints: more than the largest, 359 / 360. */
export const NO_WAY = 1;

const f = x => (Number.isInteger(x) ? x.toFixed(1) : String(x));

/** { turn, broad }: what `way` says. */
export function unpack(way) { const d = Math.round(way * 360) % 360; return { turn: d % 180, broad: d >= 180 }; }

/** Metres from the point (x, z) of the world to the nearest joint of slabs `slab` long: [on a narrow walk, on broad paving]. */
export function toJoint(x, z, way, slab) {
  const { turn, broad } = unpack(way), a = turn * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), long = slab[+broad];
  const near = v => Math.abs(v / long - Math.round(v / long)) * long, across = near(x * c - z * s);
  return broad ? Math.min(across, near(x * s + z * c)) : across;
}

/** What sets a kind of concrete apart (`pave` of its row in surfaces.js), as three numbers: the metres between the joints of a narrow walk and of broad paving (0: none), and
 * how far the tones of the slabs differ, or less than 0, the dirt on the side of a kerb. */
export const paveOf = ({ slab = [0, 0], tone, dirt = 0 }) => [...slab, tone ?? 0 - dirt];
/** The two of them that a point with `way` needs: [metres between its joints, tone or dirt]. */
export const paveAt = ([narrow, broad, wear], way) => { const slab = way >= NO_WAY ? 0 : unpack(way).broad ? broad : narrow; return [slab, slab || wear < 0 ? wear : 0]; };

/**
 * For the points: `vPave`, [way, metres between the joints, tone or dirt], from the point's `_way` and the numbers of its kind, as `paveAt` has it. The pages of parts.js put the numbers of
 * their table in the place of both.
 */
export const PAVE_POINT = { way: 'attribute float _way;', kind: 'uniform vec3 tpPave;' };
export const PAVE_VERTEX = { head: `${PAVE_POINT.way} ${PAVE_POINT.kind} flat varying vec3 vPave;`, main: `
          vPave = vec3(_way, _way > 0.999 ? 0.0 : _way > 0.499 ? tpPave.y : tpPave.x, tpPave.z); if (vPave.y == 0.0) vPave.z = min(vPave.z, 0.0);` };

/** `walkLook(p, dx, dy, pave, up, fine)`: the factor on the light at `p`; `dx`, `dy`: the steps of `p` to the next pixels, `up`: the height of the normal, `fine`: not on a phone. A joint
 * thinner than a pixel pales, so that a walk far away does not flicker. Needs NOISE_GLSL (wear-math.js). */
export const PAVE_GLSL = `
          flat varying vec3 vPave;
          ${cellDiceGLSL('walkDice')}
          float walkLine(float v, float px, float slab) {
            float d = abs(v / slab - floor(v / slab + 0.5)) * slab;
            return (1.0 - smoothstep(${f(HALF)}, ${f(HALF)} + max(px, 0.003), d)) * min(1.0, ${f(HALF * 3)} / max(px, 1e-4));
          }
          float walkLook(vec2 p, vec2 dx, vec2 dy, vec3 pave, float up, bool fine) {
            if (pave.z == 0.0) return 1.0;
            float px = sqrt(max(dot(dx, dx), dot(dy, dy)));
            if (pave.z < 0.0) return fine ? 1.0 + (1.0 - smoothstep(0.3, 0.8, up)) * pave.z * (1.0 + wrNoise(p / 0.9) * (1.0 - smoothstep(0.2, 0.6, px))) : 1.0;
            float d = floor(pave.x * 360.0 + 0.5), broad = step(179.5, d), a = radians(d - 180.0 * broad);
            vec2 u = vec2(cos(a), -sin(a)), v = vec2(-u.y, u.x), at = vec2(dot(p, u), broad * dot(p, v));
            float k = max(walkLine(at.x, abs(dot(dx, u)) + abs(dot(dy, u)), pave.y), broad * walkLine(at.y, abs(dot(dx, v)) + abs(dot(dy, v)), pave.y));
            float own = walkDice(floor(at / pave.y)), far = 1.0 - smoothstep(0.5, 1.4, px); // one slab in fourteen is new and light, one in fourteen old and dark
            return (1.0 - ${f(1 - KEEP)} * k) * (1.0 + far * pave.z * (own - 0.5 + 0.55 * step(0.93, own) - 0.55 * step(own, 0.07)));
          }`;
