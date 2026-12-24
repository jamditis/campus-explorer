// Pure. What the viewer knows of a tree: far-field trees ([x, y, z, crown radius, height] per tree, three.js axes, models/main
// far_trees.bin) grouped in square ground cells, so trees.js can draw one instanced mesh per cell with its own bounding
// sphere (frustum culling then skips the cells out of view, in the view and in the shadow map); the record of each campus tree;
// and the list of them that a published tile holds.
import { formOf, wideOf, clearOf } from './tree-grow-math.js';
import { hash2, leafColour } from './treecards-math.js';

/** Side of a far-tree cell, metres. */
export const FAR_CELL = 500;

/** Map of "i,j" cell key -> indices of the trees in it, in input order. */
export function farCells(a, cell = FAR_CELL) {
  const out = new Map(), n = Math.floor(a.length / 5);
  for (let i = 0; i < n; i++) {
    const k = `${Math.floor(a[i * 5] / cell)},${Math.floor(a[i * 5 + 2] / cell)}`;
    if (!out.has(k)) out.set(k, []);
    out.get(k).push(i);
  }
  return out;
}

/** Mesh names of shrubs and bed plants. They may have leaves and a second material (a core, blossoms) as a tree has bark, but no trunk: trees.js keeps them out of the trees. */
export const LOW_PLANT = /shrub|clump/i;

/**
 * Floats that the boxes of an instanced tree's meshes give (trees-find.js takeTrees): crown centre (3), crown half-size (3), trunk base (3), half the
 * tree's height (1), and 3 not used. World axes, metres.
 */
export const STAND_IN = 13;

/** The far tree of record `i` in `a`: crown centre and size, trunk base and height (the film's clearance), the tree's height, culling radius. */
export function standIn(a, i = 0) {
  const o = i * STAND_IN, sx = a[o + 3], sy = a[o + 4], sz = a[o + 5];
  return {
    c: [a[o], a[o + 1], a[o + 2]],
    s: [sx * 0.95, sy * 0.95, sz * 0.95],
    base: [a[o + 6], a[o + 7], a[o + 8]],
    trunkH: Math.max(0.5, a[o + 1] - sy * 0.6 - a[o + 7]),
    h: 2 * a[o + 9],
    rad: Math.max(sx, sy, sz, a[o + 9]),
  };
}

/**
 * How closely other crowns stand round each tree: 0 for one alone, 1 in a closed wood. What stands beside a crown takes the light from its sides (treecards.js AMONG).
 * A neighbour counts by the part of the horizon that it hides, less with a gap between the two crowns, and only as far as it reaches over the middle of this one.
 * put(come, go): trees that come, or that go away; they and those beside them are reckoned again. A tree is { beside: [x, z, half its crown's width, the
 * height of the crown's middle, of its top], crowd }, metres; `crowd` is what is written.
 */
export function crowdBook() {
  const CELL = 16, GAP = 8, cells = new Map(), key = (i, j) => i * 1e5 + j, cellOf = ({ beside: [x, z] }) => key(Math.floor(x / CELL), Math.floor(z / CELL)); let widest = 0;
  /** Every tree beside `t`, with its distance: those whose crowns are at most GAP apart. */
  function beside(t, f) {
    const [x, z, r] = t.beside, far = r + widest + GAP, a1 = Math.floor((x + far) / CELL), b1 = Math.floor((z + far) / CELL);
    for (let a = Math.floor((x - far) / CELL); a <= a1; a++) for (let b = Math.floor((z - far) / CELL); b <= b1; b++) {
      const c = cells.get(key(a, b)); if (c) for (const o of c) { const n = o.beside, dx = n[0] - x, dz = n[1] - z, most = r + n[2] + GAP, d2 = dx * dx + dz * dz; if (d2 < most * most && o !== t) f(n, Math.sqrt(d2), o); }
    }
  }
  function reckon(t) {
    const [, , r, mid] = t.beside; let sum = 0;
    beside(t, (n, d) => {
      const over = n[4] - mid, from = Math.max(0, d - r - n[2]) + n[2] / 2; if (over <= 0) return; // `from` its rounded top
      sum += Math.asin(Math.min(1, n[2] / Math.max(d, 0.01))) / Math.PI * over * over / (over * over + from * from);
    });
    t.crowd = Math.min(1, 1.25 * sum); // crown to crown on every side is .85
  }
  return {
    put(come, go = []) {
      const others = cells.size > 0, again = new Set(come);
      for (const t of come) { const k = cellOf(t), c = cells.get(k); c ? c.push(t) : cells.set(k, [t]); widest = Math.max(widest, t.beside[2]); }
      for (const t of go) { const c = cells.get(cellOf(t)); c.splice(c.indexOf(t), 1); }
      if (others) for (const t of [...come, ...go]) beside(t, (n, d, o) => again.add(o));
      for (const t of again) reckon(t);
    },
  };
}

/** The kinds of tree in the tiles, as their materials are named (Leaf_PinOak_v2, Leaf_COLES_pine_tuft). */
export const KINDS = ['AmericanBeech', 'HoneyLocust', 'LondonPlane', 'NorwaySpruce', 'PinOak', 'RedMaple', 'SugarMaple', 'Sweetgum', 'TulipPoplar', 'WhitePine'];
/** The kind a name says, or null: a shrub, a hedge, ivy. */
export const kindIn = name => KINDS.find(k => name.includes(k)) ?? (/pine/i.test(name) ? 'WhitePine' : null);
/**
 * A campus tree: `kind` and where it stands (standIn's fields, or a plain tree's: tree-grow-math.js treeOf), with the form that is grown for it
 * (`name`, `age`, `seed`, `key`), how wide it is against that form, the height its limbs start at, its turn and its leaves' colour. All that is not in
 * the file comes from its place to the metre.
 */
export function treeRecord(kind, { c, s, base, h, rad, trunkH = Math.max(0.5, c[1] - s[1] * 0.6 - base[1]), yaw }, more = {}) {
  const x = Math.round(base[0]), z = Math.round(base[2]), form = formOf(kind, h, base[0], -base[2]), k = 2 / 0.95; // standIn keeps a little off a crown's sides
  return {
    kind, ...form, c, s, base, h, rad, trunkH, yaw: yaw ?? hash2(x, z) * Math.PI * 2, wide: wideOf(form.name, s[0] * k, s[2] * k, h) * (form.wide ?? 1), clear: clearOf(form.name, (c[1] - s[1] * k / 2 - base[1]) / h),
    colour: leafColour(form.name, hash2(z, x), hash2(x + 1, z)), ...more,
  };
}

/**
 * Numbers per tree in the list that a published tile and its far version hold in place of tree meshes (scene extras `treeList`: { kinds, rows };
 * tools/web-export/trees_out.mjs writes it): kind (its place in `kinds`), note, crown's middle (3), crown's half-size (3), foot (3), height, culling
 * radius, height of the trunk, turn. World axes, metres. The note is a sum of: 1 a street tree, whose foot may hang over the ground; 2 its foot is a
 * guess (both: scenery.js settleTrees); 4 its trunk has lost its leaves.
 */
export const ROW = 15;
const STREET = 1, GUESS = 2, LEAFLESS = 4;
/** The list of `trees` (treeRecord). `far`: for a far version, which says nothing of the street trees, for the ground under them comes with the tile. */
export function treeRows(trees, { far = false } = {}) {
  const kinds = [...new Set(trees.map(t => t.kind))].sort(), rows = [];
  for (const t of trees) {
    const note = (t.from?.guess ? GUESS : !far && /\b(Tree_|T_)/.test(t.from?.name ?? '') ? STREET : 0) + (t.leafless ? LEAFLESS : 0), all = [...t.c, ...t.s, ...t.base, t.h, t.rad, t.trunkH, t.yaw];
    // millimetres, but for a tree that would be another one then: what is not in the file comes from its place to the metre
    for (const n of [1e3, 1e6, 1e12]) {
      const row = [kinds.indexOf(t.kind), note, ...all.map(v => Math.round(v * n) / n)], [r] = rowTrees({ kinds, rows: row });
      if (n === 1e12 || r.key === t.key && r.colour.every((v, i) => v === t.colour[i])) { rows.push(...row); break; }
    }
  }
  return { kinds, rows };
}
/** The trees of a list, as takeTrees gives those of a file with meshes. */
export function rowTrees({ kinds, rows }) {
  const street = { name: 'Tree_', settled: false };
  return Array.from({ length: Math.floor(rows.length / ROW) }, (_, i) => {
    const [k, note, x, y, z, sx, sy, sz, fx, fy, fz, h, rad, trunkH, yaw] = rows.slice(i * ROW, i * ROW + ROW), from = note & GUESS ? { name: 'no trunk', settled: false, guess: true } : note & STREET ? street : null;
    return treeRecord(kinds[k], { c: [x, y, z], s: [sx, sy, sz], base: [fx, fy, fz], h, rad, trunkH, yaw }, { ...(note & LEAFLESS && { leafless: true }), ...(from && { from }) });
  });
}
