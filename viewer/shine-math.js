// The light that a lit shop window throws on the pavement after dark. Each window becomes a few small lamps behind its glass, which go into the one map of all lamps (lamp-math.js paintLamps):
// a pixel pays nothing for them. Pure: no three.js, no DOM. UNVERIFIED looks, set by eye.
import { ENTRY, KIND } from './window-math.js';
import { kindOf, shopOn } from './shops-math.js';

const APART = 4.6, IN = 1, UP = 1.5; // metres: the glass of one lamp is no wider (window-math.js CELL); how far behind the glass it stands, so that the wall round the glass stays dark, and over the glass's foot
const FULL = 10, DOOR = 0.25; // square metres of glass that shine in full; the light of an entrance beside that of a shop: enough for its own steps
export const SHINE = { k: 0.8, h: 2.4 }; // of a street lamp's light at its foot, and the height that its reach on the ground is worked out from

/**
 * The lamps behind the shop glass of some meshes.
 * @param {{ xyz: ArrayLike<number>, index: ArrayLike<number>|null, town?: boolean }[]} meshes as for window-math.js roomLightsOf; `town`: a town's glass, which has trades and is lit longer
 * @param {Uint8Array[]} rooms what roomLightsOf made of them
 * @returns {{ at: number[], k: number, h: number, on: number, town: boolean }[]} `on`: the dice, lit where shines() says so
 */
export function shopLamps(meshes, rooms) {
  const found = new Map();
  meshes.forEach(({ xyz, index, town = false }, m) => {
    const room = rooms[m], count = index ? index.length : xyz.length / 3, at = (v, k) => xyz[3 * v + k];
    for (let t = 0; t + 2 < count; t += 3) {
      const [a, b, c] = [t, t + 1, t + 2].map(i => (index ? index[i] : i)), look = room[4 * a + 1]; const door = town && look >> 3 === (64 * KIND.hall + ENTRY) >> 3; if (look >> 6 !== KIND.shop && !door) continue;
      const e = [0, 1, 2].map(k => at(b, k) - at(a, k)), f = [0, 1, 2].map(k => at(c, k) - at(a, k)), n = [e[1] * f[2] - e[2] * f[1], e[0] * f[1] - e[1] * f[0]], size = Math.hypot(...n) / 2; if (size < 1e-4) continue;
      const mid = [0, 1, 2].map(k => (at(a, k) + at(b, k) + at(c, k)) / 3), key = `${room[4 * a]},${look}`, near = found.get(key) ?? found.set(key, []).get(key);
      let g = near.find(o => Math.hypot(o.sum[0] / o.size - mid[0], o.sum[1] / o.size - mid[2]) < APART); if (!g) near.push(g = { sum: [0, 0], n: [0, 0], size: 0, foot: Infinity, on: room[4 * a], door, town });
      g.sum[0] += size * mid[0]; g.sum[1] += size * mid[2]; g.size += size; g.n[0] += n[0]; g.n[1] += n[1]; g.foot = Math.min(g.foot, at(a, 1), at(b, 1), at(c, 1));
    }
  });
  return [...found.values()].flat().map(({ sum, n, size, foot, on, door, town }) => {
    const l = Math.hypot(...n) || 1, shop = town && !door, strong = door ? DOOR : shop ? Math.min(1, kindOf(on).k) : 1;
    return { at: [sum[0] / size - IN * n[0] / l, foot + UP, sum[1] / size - IN * n[1] / l], k: SHINE.k * strong * Math.min(1, size / FULL), h: SHINE.h, on: shop ? 255 * shopOn(on) : on, town: shop };
  });
}
/** Whether such a lamp burns while `share` of the rooms are lit (window-math.js litShare), as its glass does in glass-look.js PANE_ROOM. */
export const shines = ({ on, town }, share) => on / 255 < share * (town ? 1.45 : 1);
