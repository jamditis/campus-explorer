// Pure helpers for plain_lite.mjs: what the lite profile's file of the plain keeps. No dependencies, unit-tested from
// node --test. The numbers and why: tools/skyline/glb.py, plain.py (choose, bright).

const MAST = 255; // the use byte of a mast (viewer/skyline-math.js CODE)

/** The index list of the walls, rows and masts that stay, in their order. `life`: the _LIFE bytes, four a vertex. */
export function keepFaces(index, life) {
  const keep = [];
  for (let i = 0; i + 2 < index.length; i += 3) {
    const v = 4 * index[i];
    if (life[v] === MAST || life[v + 3] & 1) keep.push(index[i], index[i + 1], index[i + 2]);
  }
  return new index.constructor(keep);
}

/** The lamps that stay, by number. `lamp`: the _LAMP bytes, four a point. */
export function keepLamps(lamp) {
  const keep = [];
  for (let i = 0; 4 * i < lamp.length; i++) if (lamp[4 * i + 3] & 1) keep.push(i);
  return keep;
}

/** The elements numbered in `keep` of a list with `size` numbers each. */
export function pick(array, size, keep) {
  const out = new array.constructor(keep.length * size);
  keep.forEach((i, k) => out.set(array.subarray(i * size, (i + 1) * size), k * size));
  return out;
}
