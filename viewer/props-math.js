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

/** Where the light of each prop's lamp is, x, y, z, ..., for the glass `glass`. */
export function lampPoints(props, kinds, glass) {
  const out = [];
  for (const { kind, m } of props) {
    const l = kinds[kind].lamp; if (l?.glass !== glass) continue;
    for (let k = 0; k < 3; k++) out.push(m[k] * l.at[0] + m[4 + k] * l.at[1] + m[8 + k] * l.at[2] + m[12 + k]);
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
