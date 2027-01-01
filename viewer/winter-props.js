// Pure. What a New Jersey winter takes from the street kit (viewer/props.js) and from the campus's beds (viewer/scenery.js): tender plants die with the first hard frost and come back when it is over. Hanging baskets
// are taken down, beds stand empty, and a pot keeps its soil. Evergreen shrubs and hedges stay as they are. UNVERIFIED: nobody saw what the town does with its pots in winter.
import { parts } from './lamp-math.js';

/** The days of the year (season-math.js dayOf) from which the tender plants are gone and on which they are back: November 10 and May 10. UNVERIFIED, for the usual first and last hard frost. */
export const GONE = 314, BACK = 130;
/** What stands in the place of each kind then: another kind, or nothing. */
const INSTEAD = { lamp_goose_basket: 'lamp_goose', bloom: null, bed_flowers: null, canna: null, hydrangea: null, flowerpot: 'flowerpot_bare', steps_pot: 'steps_pot_bare', planter_town: 'planter_town_bare' };
/** The pots, in metres: the height of the rim, and of the soil and how wide it is (tools/kit/kinds/planting.py, furniture.py). */
export const POTS = { flowerpot: { rim: 0.53, soil: 0.49, wide: 0.33 }, steps_pot: { rim: 0.3, soil: 0.275, wide: 0.15 }, planter_town: { rim: 0.66, soil: 0.635, wide: 0.41 } };

/** Whether the tender plants are gone on this day; null is summer (the visitor has the seasons off). */
export const frosted = day => day !== null && (day >= GONE || day < BACK);
/**
 * The campus's beds (blender/scripted/plants.py), by the names of their materials: blossoms of every plant, and the leaves of bedding plants, celosias and broad-leaved perennials.
 * Shrubs, conifers and grasses stay. The two colours are those of flower cushions in the plans: a cushion of another colour has the name that a shrub has, and lavender keeps its leaves.
 */
export const TENDER = /^SW_foliage_(blossom_|clump_(cushion|bedding|broad|(3c5026|5d4a30)_twig|\w+_(paddles|blade))$)/;
/** Whether the whole plant goes, by the names of its materials: a shrub loses its blossoms alone. */
export const tenderPlant = names => names.some(n => TENDER.test(n) && !n.startsWith('SW_foliage_blossom_'));
/** The kind that is drawn for `kind`, or null for none. */
export const worn = (kind, gone) => (gone && kind in INSTEAD ? INSTEAD[kind] : kind);

/**
 * The pot without what grows in it: of its triangles those of the bodies that stand on the ground and stay under the rim, and a round of soil.
 * @param {ArrayLike<number>} xyz @param {ArrayLike<number>} index
 * @param {{ rim: number, soil: number, wide: number }} pot @param {number} [sides]
 * @returns {{ keep: number[], soil: { xyz: number[], index: number[] } }} `keep`: the indices that stay; `soil`: a fan that looks up, its own points from 0
 */
export function emptied(xyz, index, { rim, soil, wide }, sides = 12) {
  const { list, of } = parts(xyz, index), keep = [];
  for (let t = 0; t + 2 < index.length; t += 3) {
    const c = [index[t], index[t + 1], index[t + 2]];
    if (list[of[c[0]]].box[1] < 0.02 && c.every(i => xyz[3 * i + 1] <= rim + 0.005)) keep.push(...c);
  }
  const at = [0, soil + 0.01, 0], fan = [];
  for (let i = 0; i < sides; i++) { const a = 2 * Math.PI * i / sides; at.push(wide * Math.cos(a), soil, wide * Math.sin(a)); fan.push(0, 1 + (i + 1) % sides, 1 + i); }
  return { keep, soil: { xyz: at, index: fan } };
}
