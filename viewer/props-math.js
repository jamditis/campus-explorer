// Pure. The street kit's props (viewer/props.js): the list of them that a square of a place carries, and which level of detail each is drawn at.

/** Numbers a prop has in a list: kind, x, y, z (three.js axes), turn (radians, anticlockwise from above), scale, tint (0xrrggbb, -1: none), pitch and roll (radians: how it lies on a slope). */
export const ROW = 9;
/** Metres up to which levels 0 and 1 are drawn, by profile; past the second it is level 2, up to the kind's own reach times `reach`. */
export const LEVELS = { lite: { near: 12, mid: 40, reach: 0.55 }, low: { near: 16, mid: 50, reach: 0.7 }, medium: { near: 28, mid: 80, reach: 1 }, high: { near: 42, mid: 110, reach: 1.25 } };

/** A square's `propList` as records. A kind that `kinds` (the kit's own table) does not know is left out. `says`: what stands in a prop's slots for words, by its row. */
export function rowProps({ kinds: names, rows, says }, kinds) {
  const out = [];
  for (let i = 0; i + ROW <= rows.length; i += ROW) {
    const [k, x, y, z, turn, scale, tint, pitch, roll] = rows.slice(i, i + ROW), kind = names[k];
    if (kinds[kind]) out.push({ kind, x, y, z, turn, scale, tint, m: matrixOf(x, y, z, turn, scale, pitch, roll), ...(says?.[i / ROW] && { says: says[i / ROW] }) });
  }
  return out;
}

/** A prop's place as a column-major matrix: rolled about its own x, its nose pushed down by `pitch`, turned about the upright axis. */
export function matrixOf(x, y, z, turn, s, pitch = 0, roll = 0) {
  const ct = Math.cos(turn), st = Math.sin(turn), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
  // in the kit's own axes (x ahead, y left, z up) Rz(turn) Ry(pitch) Rx(roll), then to y up: (x, y, z) -> (x, z, -y)
  const r = [[ct * cp, ct * sp * sr - st * cr, ct * sp * cr + st * sr], [st * cp, st * sp * sr + ct * cr, st * sp * cr - ct * sr], [-sp, cp * sr, cp * cr]];
  const up = v => [v[0], v[2], -v[1]], X = up([r[0][0], r[1][0], r[2][0]]), Y = up([r[0][2], r[1][2], r[2][2]]), Z = up([-r[0][1], -r[1][1], -r[2][1]]);
  return [...X.map(v => v * s), 0, ...Y.map(v => v * s), 0, ...Z.map(v => v * s), 0, x, y, z, 1];
}

/** The level that a prop `d` metres off is drawn at: 0, 1, 2, or -1 for none. */
export const levelAt = (d, reach, { near, mid, reach: k }) => d > reach * k ? -1 : d < near ? 0 : d < mid ? 1 : 2;

const FACES = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7];
/** The boxes that a walker cannot enter, as one body: { position, index }. `kinds`: each kind's `solid` [x0, y0, x1, y1, height] in its own axes. */
export function solidBoxes(props, kinds) {
  const position = [], index = [];
  for (const { kind, m } of props) {
    const b = kinds[kind].solid; if (!b) continue;
    const [x0, y0, x1, y1, h] = b, at = position.length / 3;
    for (const y of [-0.3, h]) for (const [x, w] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) for (let k = 0; k < 3; k++) position.push(m[k] * x + m[4 + k] * y - m[8 + k] * w + m[12 + k]);
    for (const i of FACES) index.push(at + i);
  }
  return { position, index };
}

const CELL = 8, FAR = 6; // m: a cell of the index of boxes; how far round a box a way out is looked for
/**
 * The same boxes for whoever may stand in one: `holding(x, y, z)` gives the prop whose box is round a walker with the feet at height y, or null.
 * The box holds only who cannot stand on it: its top is over `step` above the feet (the walker's ray to the ground starts there), and it begins under the head (`tall`).
 */
export function createBoxes(props, kinds, { step = 0.5, tall = 1.75 } = {}) {
  const cells = new Map(), key = (i, j) => `${i},${j}`;
  for (const p of props) {
    const b = kinds[p.kind].solid; if (!b) continue;
    const r = Math.hypot(Math.max(-b[0], b[2]), Math.max(-b[1], b[3])) * p.scale + b[4] * Math.hypot(p.m[4], p.m[6]), at = v => Math.floor(v / CELL);
    for (let i = at(p.x - r); i <= at(p.x + r); i++) for (let j = at(p.z - r); j <= at(p.z + r); j++) { const k = key(i, j); if (!cells.has(k)) cells.set(k, []); cells.get(k).push(p); }
  }
  /** A point in the prop's own axes: ahead, left, up, in metres of the kit. */
  const local = ({ m, x, y, z, scale }, px, py, pz) => [0, 8, 4].map((c, n) => (n === 1 ? -1 : 1) * ((px - x) * m[c] + (py - y) * m[c + 1] + (pz - z) * m[c + 2]) / (scale * scale));
  function holding(x, y, z) {
    for (const p of cells.get(key(Math.floor(x / CELL), Math.floor(z / CELL))) ?? []) {
      const [x0, y0, x1, y1, h] = kinds[p.kind].solid, [u, v, w] = local(p, x, y + step, z);
      if (u > x0 && u < x1 && v > y0 && v < y1 && w < h && w > -(tall - step) / p.scale) return p;
    }
    return null;
  }
  /** Whether the straight way from (x, y, z) to (px, py, pz), feet to feet, goes through a box that is not round the start already. */
  function crossed(x, y, z, px, py, pz) {
    const at = v => Math.floor(v / CELL), seen = new Set();
    for (let i = at(Math.min(x, px)); i <= at(Math.max(x, px)); i++) for (let j = at(Math.min(z, pz)); j <= at(Math.max(z, pz)); j++) for (const p of cells.get(key(i, j)) ?? []) seen.add(p);
    for (const p of seen) {
      const [x0, y0, x1, y1, h] = kinds[p.kind].solid, a = local(p, x, y + step, z), b = local(p, px, py + step, pz), lo = [x0, y0, -(tall - step) / p.scale], hi = [x1, y1, h];
      if (a.every((v, n) => v > lo[n] && v < hi[n])) continue;
      let from = 0, to = 1;
      for (let n = 0; n < 3; n++) {
        const d = b[n] - a[n]; if (Math.abs(d) < 1e-9) { if (a[n] <= lo[n] || a[n] >= hi[n]) to = -1; continue; }
        const s = (lo[n] - a[n]) / d, t = (hi[n] - a[n]) / d; from = Math.max(from, Math.min(s, t)); to = Math.min(to, Math.max(s, t));
      }
      if (from < to) return true;
    }
    return false;
  }
  /** Places [x, z] round the box of `p`, `gap` metres off its sides and farther, the nearest to (x, z) first. */
  function waysOut(p, x, z, gap) {
    const [x0, y0, x1, y1] = kinds[p.kind].solid.map(v => v * p.scale), out = [], c = Math.cos(p.turn), s = Math.sin(p.turn);
    const add = (u, v) => { const q = [p.x + u * c - v * s, p.z - u * s - v * c]; out.push([...q, Math.hypot(q[0] - x, q[1] - z)]); };
    const [du, dv] = [x - p.x, z - p.z], u = Math.min(x1, Math.max(x0, du * c - dv * s)), v = Math.min(y1, Math.max(y0, -du * s - dv * c));
    for (let g = gap; g < FAR; g += 0.6) {
      add(x0 - g, v); add(x1 + g, v); add(u, y0 - g); add(u, y1 + g); // straight out of each side
      for (let a = x0 - g; a <= x1 + g; a += 0.6) { add(a, y0 - g); add(a, y1 + g); }
      for (let b = y0 - g; b <= y1 + g; b += 0.6) { add(x0 - g, b); add(x1 + g, b); }
    }
    return out.sort((a, b) => a[2] - b[2]);
  }
  return { holding, crossed, waysOut };
}

/** Where the light of each prop's lamp is, x, y, z, ..., for the glass `glass`. */
export function lampPoints(props, kinds, glass) {
  const out = [];
  for (const { kind, m } of props) {
    const l = kinds[kind].lamp; if (l?.glass !== glass) continue;
    for (let i = 0; i < l.at.length; i += 3) for (let k = 0; k < 3; k++) out.push(m[k] * l.at[i] + m[4 + k] * l.at[i + 1] + m[8 + k] * l.at[i + 2] + m[12 + k]);
  }
  return out;
}

/** Metres up to which the names of streets and the license plates are written, by the bands of LEVELS: past that they are a few pixels. */
export const wordReach = ({ near, mid }) => ({ plate: near * 1.25, name: mid * 1.1 });
/**
 * The words on a prop, from the kit's slots for them (`kinds[kind].words`: at, along and up in y-up axes) and the sheet's table (words.json): for each a unit
 * square's matrix, `cell` [u, v, width, height] on the sheet with v from its foot, and `slot`. A plate is one of the made-up ones, by where the car stands.
 */
export function wordsOf({ kind, m, x, z, says }, kinds, { size: [w, h], names, plates }) {
  const out = [];
  for (const { slot, at, along, up } of kinds[kind].words ?? []) {
    const box = slot === 'plate' ? plates[Math.abs(Math.round(x * 7.3 + z * 13.7)) % plates.length] : names[says?.[slot]]; if (!box) continue;
    const turned = ([a, b, c], one) => [0, 1, 2].map(k => m[k] * a + m[4 + k] * b + m[8 + k] * c + m[12 + k] * one);
    const X = turned(along, 0), Y = turned(up, 0), n = [X[1] * Y[2] - X[2] * Y[1], X[2] * Y[0] - X[0] * Y[2], X[0] * Y[1] - X[1] * Y[0]], l = Math.hypot(...n);
    out.push({ slot, m: [...X, 0, ...Y, 0, ...n.map(v => v / l), 0, ...turned(at, 1), 1], cell: [box[0] / w, 1 - (box[1] + box[3]) / h, box[2] / w, box[3] / h] });
  }
  return out;
}
