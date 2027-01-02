// Pure. What the viewer knows of a tree: far-field trees ([x, y, z, crown radius, height] per tree, three.js axes, models/main
// far_trees.bin) grouped in square ground cells, so trees.js can draw one instanced mesh per cell with its own bounding
// sphere (frustum culling then skips the cells out of view, in the view and in the shadow map); the record of each campus tree;
// and the list of them that a published tile holds.
import { formOf, wideOf, clearOf, habitOf } from './tree-grow-math.js';
import { hash2, leafColour } from './treecards-math.js';

/** Side of a far-tree cell, metres. */
export const FAR_CELL = 500;

// The town's trees as a file: MAGIC, then 8 bytes a tree (tools/web-export/farlite.mjs writes it): x and z in 1/16 m from
// -2048 (FRAME; another place's list says its own: its north-west corner and steps in a metre), the foot's height y in 1/128 m from -100 (16 bits each, unsigned), crown radius in 1/8 m and height in 1/4 m (8
// bits each: the few trees of a phone have crowns of up to 25 m and stand up to 54 m high), and two bytes at the end. So no
// file of this kind is as long as a list of floats, and a page from before it refuses it and does not plant trees at
// random. A list without MAGIC is float32 [x, y, z, crown radius, height], as town.py writes it into the repository.
const MAGIC = 0x31455254, FAR_ROW = 8, FRAME = { x: -2048, z: -2048, per: 16 }, clip = (v, most) => Math.min(most, Math.max(0, Math.round(v)));
/** The bytes of a list of far trees (rows of five numbers). */
export function packFar(a, { x: x0, z: z0, per } = FRAME) {
  const n = Math.floor(a.length / 5), out = new Uint8Array(4 + n * FAR_ROW + 2), v = new DataView(out.buffer); v.setUint32(0, MAGIC, true);
  for (let i = 0, o = 4; i < n; i++, o += FAR_ROW) {
    const [x, y, z, r, h] = a.subarray(i * 5, i * 5 + 5);
    [(x - x0) * per, (z - z0) * per, (y + 100) * 128].forEach((m, k) => v.setUint16(o + k * 2, clip(m, 65535), true)); v.setUint8(o + 6, clip(r * 8, 255)); v.setUint8(o + 7, clip(h * 4, 255));
  }
  return out;
}
/** The rows of five numbers of a file of far trees (ArrayBuffer), packed or not. */
export function farRows(buffer, { x: x0, z: z0, per } = FRAME) {
  const v = new DataView(buffer); if (buffer.byteLength < 4 || v.getUint32(0, true) !== MAGIC) return new Float32Array(buffer);
  const n = Math.floor((buffer.byteLength - 4) / FAR_ROW), a = new Float32Array(n * 5);
  for (let i = 0, o = 4; i < n; i++, o += FAR_ROW) a.set([v.getUint16(o, true) / per + x0, v.getUint16(o + 4, true) / 128 - 100, v.getUint16(o + 2, true) / per + z0, v.getUint8(o + 6) / 8, v.getUint8(o + 7) / 4], i * 5);
  return a;
}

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
 * height of the crown's middle, of its top], crowd }, metres; `crowd` is what is written. Gives all that were reckoned.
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
      for (const t of again) reckon(t); return again;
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
 * The same tree, where `base` was given on the ground. A form's height begins at the end of its trunk in the ground, `ground` of it below the grass (tree-grow-math.js HABIT), as the
 * trees of the campus's tiles have it, and every other use of a record takes `base` for that end. The list of a town (tools/town/build.py tree_list) and a scene of tools/kit/cards give
 * the height of the ground instead. The top, the width and the form stay as they were.
 */
export function rootedIn(t) {
  const { ground } = habitOf(t.name, t.age), h = t.h / (1 - ground), deep = h - t.h, base = [t.base[0], t.base[1] - deep, t.base[2]];
  return { ...t, h, base, trunkH: t.trunkH + deep, wide: t.wide * t.h / h, clear: clearOf(t.name, (t.c[1] - t.s[1] / 0.95 - base[1]) / h) };
}
const SUNK = 0.5; // metres: tools/web-export/town.py writes the ground so much lower
/** The same for a tree of the land beyond: `shape` as farShape gives it, `row` its row of the atlas, `y` its height in far_trees.bin. Returns the shape with `y`, where its card stands. */
export function farRooted(shape, { name, age }, y) {
  const { ground } = habitOf(name, age), h = shape.h / (1 - ground); return { ...shape, h, wide: shape.wide * shape.h / h, y: y + SUNK - ground * h };
}

/**
 * Numbers per tree in the list that a published tile holds in place of tree meshes (scene extras `treeList`: { kinds, rows };
 * tools/web-export/trees_out.mjs writes it; each level of a square has those of its tiles, `treeLists`): kind (its place in `kinds`), note, crown's middle (3), crown's half-size (3), foot (3), height, culling
 * radius, height of the trunk, turn. World axes, metres. The note is 4 for a trunk that has lost its leaves, else 0. A foot that hangs over the
 * ground has come down in the list (tools/web-export/trees_ground.mjs).
 */
export const ROW = 15;
const LEAFLESS = 4;
/** The list of `trees` (treeRecord). */
export function treeRows(trees) {
  const kinds = [...new Set(trees.map(t => t.kind))].sort(), rows = [];
  for (const t of trees) {
    const note = t.leafless ? LEAFLESS : 0, all = [...t.c, ...t.s, ...t.base, t.h, t.rad, t.trunkH, t.yaw];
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
  return Array.from({ length: Math.floor(rows.length / ROW) }, (_, i) => {
    const [k, note, x, y, z, sx, sy, sz, fx, fy, fz, h, rad, trunkH, yaw] = rows.slice(i * ROW, i * ROW + ROW);
    return treeRecord(kinds[k], { c: [x, y, z], s: [sx, sy, sz], base: [fx, fy, fz], h, rad, trunkH, yaw }, note & LEAFLESS ? { leafless: true } : {});
  });
}
