// The windows after dark: which panes of glass belong to one room, and which rooms have their light on. Pure: no DOM.
import { parts } from './lamp-math.js';

const ROOM = [5.5, 4.4]; // metres: the widest and the highest a room's window is
const HALL = [2.4, 3.2, 9]; // metres: wider and higher than the first two and no larger than the last, a window by itself is a hall's or a stair's, which stays lit
const HALL_LOOK = 245; // all windows of a hall: bright and nearly white (look.js reads the colour from it)
const GAP = 0.3, CELL = [4.6, 3.9]; // metres: the frame between two panes of one window; the rooms behind a glass wall, along it and up

/** Two numbers from 0 to 255 for a place, the same in every version of a tile. */
export function dice(x, y, z) {
  let h = Math.imul(Math.round(x), 73856093) ^ Math.imul(Math.round(y), 19349663) ^ Math.imul(Math.round(z), 83492791);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h = Math.imul(h ^ (h >>> 12), 0x297a2d39); h ^= h >>> 15;
  return [h & 255, (h >>> 8) & 255];
}

/** `roomLightsOf` for one mesh alone. */
export const roomLights = (xyz, index) => roomLightsOf([{ xyz, index }])[0];

/**
 * The light of the room behind each vertex of some glass meshes, for each mesh four numbers from 0 to 255: the room's dice (its light is on
 * where the first is under the share of lit rooms, the second is its strength and colour), the height in the room's glass,
 * and 0, the mark that the vertex has a room (WebGL reads 1 there for a mesh without these numbers). The meshes of a tile
 * come together: a door leaf that opens is a mesh of its own in the glass wall round it, and has its light.
 * @param {{ xyz: ArrayLike<number>, index: ArrayLike<number>|null }[]} meshes vertices x, y, z, ..., y up; `index` null for none
 */
export function roomLightsOf(meshes) {
  const cut = meshes.map(m => parts(m.xyz, m.index)), list = cut.flatMap(c => c.list), up = list.map((_, i) => i), grid = new Map();
  const find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  // panes with no more than a frame between them are one window
  list.forEach(({ box: b }, i) => {
    for (let x = Math.floor((b[0] - GAP) / 3); x <= (b[3] + GAP) / 3; x++) for (let z = Math.floor((b[2] - GAP) / 3); z <= (b[5] + GAP) / 3; z++) {
      const key = `${x},${z}`, near = grid.get(key) ?? grid.set(key, []).get(key);
      for (const j of near) { const a = list[j].box; if ([0, 1, 2].every(k => a[k] - b[k + 3] <= GAP && b[k] - a[k + 3] <= GAP)) up[find(i)] = find(j); }
      near.push(i);
    }
  });
  const windows = new Map();
  list.forEach(({ box }, i) => { const r = find(i), w = windows.get(r); windows.set(r, w ? w.map((v, k) => (k < 3 ? Math.min : Math.max)(v, box[k])) : box); });
  // a pane larger than the room behind it shines as one; so do the doors that stand in it
  const large = new Map();
  list.forEach(({ box: b }, i) => { if (Math.hypot(b[3] - b[0], b[5] - b[2]) > CELL[0] || b[4] - b[1] > CELL[1]) (large.get(find(i)) ?? large.set(find(i), []).get(find(i))).push(i); });
  const size = ({ box: b }) => Math.hypot(b[3] - b[0], b[5] - b[2]) * (b[4] - b[1]);
  const place = ({ at }, i) => {
    const round = (large.get(find(i)) ?? []).filter(j => size(list[j]) > size(list[i]) && [0, 1, 2].every(k => at[k] > list[j].box[k] - GAP && at[k] < list[j].box[k + 3] + GAP));
    return round.length ? list[round.reduce((a, j) => (size(list[j]) > size(list[a]) ? j : a))].at : at;
  };
  const rooms = list.map((pane, i) => {
    const at = place(pane, i), w = windows.get(find(i)), wide = Math.hypot(w[3] - w[0], w[5] - w[2]), high = w[4] - w[1];
    const hall = wide > HALL[0] && high > HALL[1] && Math.max(wide, high) < HALL[2], one = hall || (wide <= ROOM[0] && high <= ROOM[1]);
    const [x, y, z] = one ? [0, 0, 0] : [0, 1, 2].map(k => Math.floor((at[k] - w[k]) / CELL[k % 2])), foot = w[1] + y * CELL[1];
    const [a, b] = dice(w[0] + x * CELL[0], foot, w[2] + z * CELL[0]);
    return { on: hall ? 0 : a, look: hall ? HALL_LOOK : b, foot, high: one ? high : CELL[1] };
  });
  let first = 0;
  return cut.map(({ list: own, of }, m) => {
    const { xyz } = meshes[m], out = new Uint8Array(xyz.length / 3 * 4);
    for (let v = 0; v < of.length; v++) {
      const r = rooms[first + of[v]]; if (of[v] < 0 || !r) continue;
      out[4 * v] = r.on; out[4 * v + 1] = r.look; out[4 * v + 2] = Math.round(255 * Math.min(1, Math.max(0, (xyz[3 * v + 1] - r.foot) / Math.max(r.high, 0.01))));
    }
    first += own.length;
    return out;
  });
}

/** The share of the rooms with their light on at `hour` (0 to 24, Montclair's clock). UNVERIFIED, by eye: about two thirds of the windows at dusk. */
export function litShare(hour) {
  const at = [[0, 0.34], [1.5, 0.16], [5, 0.14], [7, 0.4], [9, 0.6], [21.5, 0.6], [24, 0.34]], i = Math.max(1, at.findIndex(([h]) => h > hour)), a = at[i - 1], b = at[i];
  return a[1] + (b[1] - a[1]) * (hour - a[0]) / (b[0] - a[0]);
}
