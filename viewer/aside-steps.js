// Jobs of a second and more for a worker (aside.js), in steps: generators. They have a worker of their own, so that no picture of a tile waits behind a tree, and where
// there is none the page does them a few milliseconds at a time. Loaded with the first of them: nothing here is on the way of the first view.
import { leafAtlas } from './leaf-math.js';
import { grow, mesh, whole } from './tree-grow-math.js';
import { leavesOf, cards } from './crown-math.js';

export const STEPS = {
  /** The pictures of the leaves. */
  leaves: leafAtlas,
  /** The shapes of a tree (growntrees.js formOf): { level, crown: its leaves when it is `leafy`, wood: its branches, for each of `mids` whether only the thick ones }. */
  *tree({ name, seed, age, leafy, mids }) {
    const tree = yield* grow(name, seed, age), s = yield* leavesOf(tree), { open } = s, wood = []; yield;
    const crown = leafy ? yield* cards(s) : null; yield;
    for (const mid of mids) { wood.push(yield* mesh(tree, { mid, open, leafy })); yield; }
    return { level: tree.level, crown, wood };
  },
};
export { whole };
