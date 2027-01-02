// The shops of Bloomfield: which room stands behind a pane, how large it is, and how each kind of shop is lit and painted. Pure: no three.js, no DOM.
// The rooms themselves are in shop-rooms.js (made by tools/town/shop_rooms.mjs), and what stands in each kind is drawn by shop-pictures.js.
import { SHOPS } from './shop-rooms.js';

/**
 * Each kind of shop, in the order of the pictures: the color of its light and how strong it is, whether its side walls have what its back wall has (shelves, racks, machines), whether an "open" sign may hang in
 * its glass, its floor, and the paints of its walls. Two shops of one kind differ by paint, depth, light and by which side its door is on. UNVERIFIED, by eye: what a shop sells comes from its sign, never what is in it.
 */
export const KINDS = {
  plain: { light: [1, 0.8, 0.55], k: 0.5, floor: [0.2, 0.19, 0.17], paint: [[0.5, 0.45, 0.36], [0.44, 0.45, 0.42]] }, // nobody knows what it is: a lit room with nothing in it
  cafe: { light: [1, 0.74, 0.44], k: 0.85, floor: [0.2, 0.125, 0.07], sign: 1, paint: [[0.34, 0.2, 0.13], [0.5, 0.42, 0.3], [0.2, 0.28, 0.24]] },
  eat: { light: [1, 0.64, 0.33], k: 0.75, floor: [0.17, 0.1, 0.06], sign: 1, paint: [[0.42, 0.14, 0.09], [0.5, 0.36, 0.2], [0.24, 0.27, 0.17]] },
  takeaway: { light: [1, 0.93, 0.8], k: 1, floor: [0.34, 0.3, 0.25], sign: 1, paint: [[0.56, 0.5, 0.4], [0.58, 0.44, 0.2]] },
  pizza: { light: [1, 0.78, 0.5], k: 1, floor: [0.3, 0.16, 0.1], sign: 1, paint: [[0.5, 0.13, 0.08], [0.56, 0.48, 0.34]] },
  deli: { light: [1, 0.95, 0.86], k: 1, floor: [0.36, 0.36, 0.33], sign: 1, paint: [[0.58, 0.56, 0.5], [0.3, 0.42, 0.34]] },
  bar: { light: [1, 0.5, 0.22], k: 0.55, floor: [0.1, 0.06, 0.04], sign: 1, paint: [[0.2, 0.11, 0.07], [0.15, 0.17, 0.2]] },
  hair: { light: [1, 0.95, 0.9], k: 1.15, floor: [0.3, 0.28, 0.26], paint: [[0.56, 0.54, 0.52], [0.36, 0.25, 0.4], [0.5, 0.32, 0.34]] },
  nails: { light: [1, 0.93, 0.93], k: 1.2, floor: [0.4, 0.36, 0.34], paint: [[0.6, 0.44, 0.48], [0.58, 0.56, 0.54], [0.4, 0.52, 0.52]] },
  health: { light: [0.92, 0.97, 1], k: 1, floor: [0.3, 0.34, 0.36], paint: [[0.54, 0.58, 0.6], [0.44, 0.56, 0.54]] },
  goods: { light: [1, 0.97, 0.9], k: 1.25, floor: [0.36, 0.35, 0.32], sides: 1, sign: 1, paint: [[0.56, 0.55, 0.5], [0.56, 0.52, 0.3]] },
  grocery: { light: [0.93, 1, 0.97], k: 1.35, floor: [0.4, 0.41, 0.4], sides: 1, sign: 1, paint: [[0.56, 0.57, 0.55]] },
  pharmacy: { light: [0.95, 0.99, 1], k: 1.25, floor: [0.4, 0.42, 0.42], sides: 1, sign: 1, paint: [[0.58, 0.6, 0.6]] },
  clothes: { light: [1, 0.88, 0.7], k: 1.05, floor: [0.26, 0.19, 0.12], sides: 1, paint: [[0.55, 0.52, 0.46], [0.5, 0.5, 0.52]] },
  phones: { light: [0.9, 0.95, 1], k: 1.35, floor: [0.34, 0.35, 0.37], paint: [[0.6, 0.61, 0.63], [0.3, 0.33, 0.38]] },
  cases: { light: [1, 0.86, 0.62], k: 1, floor: [0.14, 0.1, 0.07], sign: 1, paint: [[0.16, 0.2, 0.26], [0.2, 0.28, 0.2], [0.42, 0.36, 0.28]] },
  laundry: { light: [0.94, 1, 0.95], k: 1.25, floor: [0.36, 0.38, 0.36], sides: 1, sign: 1, paint: [[0.5, 0.58, 0.6], [0.56, 0.56, 0.44]] },
  office: { light: [1, 0.94, 0.84], k: 0.8, floor: [0.15, 0.17, 0.2], paint: [[0.5, 0.48, 0.42], [0.36, 0.42, 0.48], [0.44, 0.48, 0.4]] },
  bank: { light: [1, 0.9, 0.74], k: 0.9, floor: [0.3, 0.25, 0.19], paint: [[0.48, 0.42, 0.33], [0.3, 0.36, 0.44]] },
  garage: { light: [0.9, 0.97, 1], k: 0.95, floor: [0.2, 0.2, 0.2], paint: [[0.44, 0.45, 0.45], [0.5, 0.49, 0.44]] },
  furniture: { light: [1, 0.78, 0.5], k: 0.9, floor: [0.22, 0.14, 0.08], paint: [[0.48, 0.4, 0.3], [0.34, 0.38, 0.4]] },
  mats: { light: [1, 0.97, 0.9], k: 1.1, floor: [0.05, 0.12, 0.32], paint: [[0.58, 0.57, 0.54]] },
};
export const NAMES = Object.keys(KINDS);
const SLACK = 1; // metres: how far before its room a pane may stand (a recessed door, a bay)

/** Three numbers from 0 to 1 for shop `i`, always the same: its light after dark, its closing (and its door's side), its paint. */
export const shopDice = i => [157.31, 97.43, 311.7].map((k, n) => { const v = Math.sin((i + 1) * k + n) * 43758.5453; return v - Math.floor(v); });
/** The place (x, z) in the room of shop `i`: metres to the right of its left front corner seen from the street, and inward. */
export function inShop(i, x, z) { const [cx, cz, turn] = SHOPS[i], a = x - cx, b = z - cz, c = Math.cos(turn), s = Math.sin(turn); return [a * c + b * s, a * s - b * c]; }
/** The number of the shop that has the glass with its middle at (x, z), from `foot` to `head`, or -1: neither the map nor a sign has a shop there. */
export function shopAt(x, z, foot, head) {
  for (let i = 0; i < SHOPS.length; i++) {
    const [cx, cz, , wide, deep, high, floor] = SHOPS[i]; if (foot < floor - 0.6 || head > floor + high + 0.3 || Math.hypot(x - cx, z - cz) > wide + deep + SLACK) continue;
    const [u, v] = inShop(i, x, z); if (u > -0.3 && u < wide + 0.3 && v > -SLACK && v < deep + 0.3) return i;
  }
  return -1;
}
/** The kind of shop `i`. */
export const kindOf = i => KINDS[NAMES[SHOPS[i][7]]];
/** The share of the lit rooms under which shop `i` is dark, 0 to 1. */
export const shopOn = i => shopDice(i)[0];
export const ROWS = 6;
/** What the shader knows of each shop, four numbers a pixel: ROWS rows of SHOPS.length pixels (glass-look.js PANE_ROOM reads them). */
export function shopRows() {
  const n = SHOPS.length, out = new Float32Array(4 * n * ROWS), put = (row, i, v) => out.set(v, 4 * (row * n + i));
  SHOPS.forEach(([x, z, turn, wide, deep, high, floor, kind, mid], i) => {
    const [on, shut, paint] = shopDice(i), k = kindOf(i), own = k.paint[Math.floor(paint * k.paint.length)], tone = 0.85 + 0.3 * shut, closed = kind && shut > 0.86;
    put(0, i, [x, z, Math.cos(turn), Math.sin(turn)]); put(1, i, [wide, deep, high, floor]);
    put(2, i, [kind, on, (shut * 7) % 1 < 0.5 ? 1 : 0, k.sign && !closed && on < 0.8 ? mid : -99]);
    put(3, i, [...k.light.map(v => v * k.k * (closed ? 0.12 : 0.85 + 0.3 * paint)), k.sides ?? 0]); put(4, i, [...own.map(v => v * tone), paint]); put(5, i, [...k.floor, 0]);
  });
  return out;
}
