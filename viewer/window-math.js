// The windows: which panes of glass belong to one room, what the room is, and which rooms have their light on after dark. Pure: no DOM.
import { parts } from './lamp-math.js';

const ROOM = [5.5, 4.4]; // metres: the widest and the highest a room's window is
const HALL = [2.4, 3.2, 9]; // metres: wider and higher than the first two and no larger than the last, a window by itself is a hall's or a stair's, which stays lit
const SHOP = [1.8, 1.8, 5, 1.6, 12]; // metres: a shop's glass is at least so wide and high and so many square metres, and begins no more than this over the lowest glass within so many metres (UNVERIFIED: by its shape alone)
const DOOR = 2; // metres: the glass of an entrance is at least so high
/** What a room is, by its glass: glass-look.js (glassInterior) hangs blinds and curtains, lays goods and lights the room by it. The room's second number has it in its upper two bits. */
export const KIND = { home: 0, shop: 1, office: 2, hall: 3 };
const HALL_LOOK = 53; // all windows of a hall: bright and nearly white
/** The looks of a hall in a town that is an entrance or a room that nobody has named (glass-look.js PANE_ENTRY): this one and the seven after it, by its dice. */
export const ENTRY = 24;
const NAVE = [90, 20]; // a wide window under a round arch is a church's or a school's hall: its dice (lit till about midnight) and its look, one dim warm light for all of them
/**
 * What some buildings of the college are for, each by its middle and how far it reaches (x, z and r of viewer/places.json, in whole metres; the halls in Bloomfield by circles over their outlines in
 * tools/town/bloomfield/plan.json, and which they are by the university's list of its residence halls): the residence halls and the decks as the map has them, the buildings for teaching by
 * their names (UNVERIFIED), and some that are none of these: offices, theaters, the library and the Student Center. A place that no circle holds has the look that its glass alone gives it.
 */
export const USES = {
  home: [[142, -451, 61], [229, -383, 39], [-98, -1197, 37], [108, -596, 76], [-210, -1124, 38], [-199, -956, 38], [-92, 196, 28], [-282, -749, 37], [-256, -830, 43], [-311, -663, 46], [229, -728, 82], [-143, -1219, 37], [-151, 242, 30], [152, -260, 49], [-174, -1088, 37],
    [24, 7279, 23], [30, 7244, 23], [48, 7282, 23], [93, 7070, 22], [106, 7071, 22], [140, 7116, 12], [140, 7129, 9], [138, 7141, 11], [117, 7268, 17], [129, 7258, 15], [147, 7251, 15], [137, 7180, 13], [147, 7187, 14], [195, 7271, 11], [188, 7235, 10]], // Bloomfield: Franklin Street, 23 Park Place, 225 Liberty, Schweitzer and Clee halls, 19 and 23 Austin Place
  deck: [[4, -590, 67], [-286, 8, 53], [-87, -1019, 66]],
  teach: [[-91, -184, 42], [22, -216, 30], [100, -185, 37], [-159, -121, 48], [-224, -196, 39], [-40, -107, 24], [102, -309, 37], [29, -57, 52], [-83, -257, 26], [84, -264, 35], [-3, -153, 46], [86, -131, 23], [-158, -267, 56]],
  other: [[-216, 30, 40], [-193, 189, 46], [3, -5, 38], [64, -101, 32], [-24, 44, 31], [-77, -32, 52], [-4, -305, 49], [-79, -318, 41], [-113, 95, 58]],
};
const BUSY = { home: 0.85, teach: 0.22 }, EVENING = 0.6; // the share of rooms with their light on in the evening, where `litShare` has EVENING (UNVERIFIED, by eye): students are in, and most lecture rooms are empty
const TEACH_HALL = 130, DECK_LOOK = 5; // a hall for teaching goes dark with the last classes; the stairs of a deck are lit all night, plainly white
/** What a place is for: a name of USES, or null. Of two circles the one that it lies deeper in. */
export function useAt(x, z) {
  let use = null, best = 1;
  for (const k in USES) for (const [a, b, r] of USES[k]) { const d = Math.hypot(x - a, z - b) / r; if (d < best) { best = d; use = k; } }
  return use;
}
/** The dice of a room's light, moved so that `busy` of the rooms are lit while EVENING of all are. */
const busier = (on, busy) => { const v = on / 255; return Math.round(255 * (v < busy ? v * EVENING / busy : EVENING + (1 - EVENING) * (v - busy) / (1 - busy))); };
/**
 * What the shops of Bloomfield sell, each by the middle of its front (x and z in whole metres, on the glass), in four kinds: food and drink; hair, nails, teeth and doctors; goods on shelves; and what is done over a
 * desk or a counter. First by the signs over the doors (tools/town/bloomfield/avenuesigns.py), then by viewer/search.json and the map (trades.json), as of January 2, 2027.
 */
export const TRADES = {
  eat: [[-314, 6940], [-245, 7592], [-186, 7145], [-132, 7542], [-129, 7374], [-121, 7527], [-118, 7377], [-106, 7508], [-98, 7498], [-95, 7139], [-91, 7387], [-57, 7444], [-56, 7357], [-53, 7362], [-47, 7373], [-16, 7431], [-8, 7160], [44, 6663], [44, 7488], [46, 7492], [52, 6631], [456, 7522]],
  care: [[-275, 6895], [-219, 6934], [-131, 7540], [-117, 7521], [-116, 7194], [-113, 7198], [-85, 7482], [-84, 7479], [-80, 7475], [-72, 7275], [-72, 7416], [-68, 7282], [-61, 7346], [-50, 7367], [-40, 7421], [-14, 7265]],
  goods: [[-240, 7587], [-165, 7199], [-139, 7371], [-113, 7483], [-92, 7489], [-90, 7296], [-89, 7242], [-85, 7446], [-82, 7309], [-80, 7312], [-78, 7264], [-67, 7335], [-48, 7431], [-16, 7307], [-10, 7440], [5, 7417], [12, 7481]],
  desk: [[-638, 6649], [-322, 6899], [-244, 6928], [-236, 7581], [-231, 7574], [-117, 7192], [-86, 7247], [-77, 7469], [-69, 7429], [-64, 7341], [-60, 7349], [-46, 7322], [-42, 7381], [-24, 7425], [-17, 7317], [3, 7353], [8, 7474], [20, 7503], [24, 7503], [41, 7482], [504, 6910], [506, 6912], [555, 7537]],
};
const KINDS = Object.keys(TRADES), NEAR = 7; // metres: how far a pane may be from the middle of its shop's front
const inTown = z => z > 4000; // Montclair's campus ends at 400, Bloomfield begins at 6400
/** The number of a shop's trade (0 to 3, the order of TRADES) by the middle of its glass, or null: neither the map nor a sign has a shop there. */
export function tradeAt(x, z) {
  let trade = null, best = NEAR;
  for (const k in TRADES) for (const [a, b] of TRADES[k]) { const d = Math.hypot(x - a, z - b); if (d < best) { best = d; trade = KINDS.indexOf(k); } }
  return trade;
}
const GAP = 0.3, CELL = [4.6, 3.9]; // metres: the frame between two panes of one window; the rooms behind a glass wall, along it and up

/** Two numbers from 0 to 255 for a place, the same in every version of a tile. */
export function dice(x, y, z) {
  let h = Math.imul(Math.round(x), 73856093) ^ Math.imul(Math.round(y), 19349663) ^ Math.imul(Math.round(z), 83492791);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h = Math.imul(h ^ (h >>> 12), 0x297a2d39); h ^= h >>> 15;
  return [h & 255, (h >>> 8) & 255];
}

/** The two numbers of an instanced pane, by its place, for a detail level that has it as plain glass (tools/web-export/level_tiles.mjs): one window by itself, as look.js takes it, so no room is drawn behind it. */
export function alone(x, y, z) { const [a, b] = dice(x, y, z); return [a, 64 * KIND.home + (b >> 2)]; }

/** What look.js knows an opening by: a hall's number that no hall has (HALL_LOOK is theirs, and a pane without a room has no such fourth number). */
export const OPENING = 255;
export const INWARD = 16; // metres: the depth that an opening's first number reaches at 255
const BEHIND = 1.5; // metres: how far a flat dark wall stands behind its opening

/**
 * Where each vertex of some openings (the ways into garages, drawn as boxes behind the wall) lies in its own: four numbers from 0 to 255 in the places of
 * `roomLightsOf`: how far inward, OPENING, how high and how far across, never over 254. A box has no face to the street, so its faces look there together.
 * @param {{ xyz: ArrayLike<number>, index: ArrayLike<number>|null }} mesh y up, the faces look into the box
 */
export function openingsOf({ xyz, index }) {
  const { list, of } = parts(xyz, index), n = list.map(() => [0, 0]), count = index ? index.length : xyz.length / 3, at = (v, k) => xyz[3 * v + k];
  for (let t = 0; t + 2 < count; t += 3) {
    const [a, b, c] = [t, t + 1, t + 2].map(i => (index ? index[i] : i)), e = [0, 1, 2].map(k => at(b, k) - at(a, k)), f = [0, 1, 2].map(k => at(c, k) - at(a, k));
    n[of[a]][0] += e[1] * f[2] - e[2] * f[1]; n[of[a]][1] += e[0] * f[1] - e[1] * f[0];
  }
  const ways = n.map(([x, z]) => { const l = Math.hypot(x, z) || 1; return [-x / l, -z / l]; }), put = v => { const [x, z] = ways[of[v]]; return [at(v, 0) * x + at(v, 2) * z, at(v, 1), at(v, 0) * z - at(v, 2) * x]; };
  const box = list.map(() => [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]), out = new Uint8Array(xyz.length / 3 * 4);
  for (let v = 0; v < of.length; v++) if (of[v] >= 0) put(v).forEach((q, k) => { const b = box[of[v]]; b[k] = Math.min(b[k], q); b[k + 3] = Math.max(b[k + 3], q); });
  for (let v = 0; v < of.length; v++) {
    if (of[v] < 0) continue;
    const b = box[of[v]], q = put(v), share = k => (q[k] - b[k]) / Math.max(b[k + 3] - b[k], 0.01), deep = b[3] - b[0] < 0.1 ? BEHIND : q[0] - b[0];
    out.set([Math.round(255 * Math.min(1, deep / INWARD)), OPENING, Math.round(255 * share(1)), Math.round(254 * share(2))], 4 * v);
  }
  return out;
}

/** `roomLightsOf` for one mesh alone. */
export const roomLights = (xyz, index) => roomLightsOf([{ xyz, index }])[0];

/**
 * The light of the room behind each vertex of some glass meshes, for each mesh four numbers from 0 to 255: the room's dice (its light is on
 * where the first is under the share of lit rooms, the second is what it is, KIND, and its strength and colour), the height in the room's glass,
 * and how far across it the vertex is, never over 254 (WebGL reads 1 there for a mesh without these numbers). The meshes of a tile
 * come together: a door leaf that opens is a mesh of its own in the glass wall round it, and has its light.
 * @param {{ xyz: ArrayLike<number>, index: ArrayLike<number>|null, open?: boolean }[]} meshes vertices x, y, z, ..., y up; `index` null for none; `open`: openings, which have no glass (openingsOf)
 */
export function roomLightsOf(meshes) {
  if (meshes.some(m => m.open)) { const rest = roomLightsOf(meshes.filter(m => !m.open)); return meshes.map(m => (m.open ? openingsOf(m) : rest.shift())); }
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
  // the lowest glass round each place, for what stands at the pavement
  const low = new Map(), cell = v => Math.floor(v / SHOP[4]);
  for (const w of windows.values()) for (const dx of [-1, 0, 1]) for (const dz of [-1, 0, 1]) { const k = `${cell(w[0]) + dx},${cell(w[2]) + dz}`; low.set(k, Math.min(low.get(k) ?? Infinity, w[1])); }
  // under a round arch the highest points of the glass stand close together
  const tops = new Map();
  cut.forEach(({ of }, m) => { const { xyz } = meshes[m], from = cut.slice(0, m).reduce((n, c) => n + c.list.length, 0); for (let v = 0; v < of.length; v++) {
    if (of[v] < 0) continue; const r = find(from + of[v]), w = windows.get(r), x = xyz[3 * v], z = xyz[3 * v + 2]; if (xyz[3 * v + 1] < w[4] - 0.05 * Math.hypot(w[3] - w[0], w[5] - w[2])) continue;
    const t = tops.get(r); tops.set(r, t ? [Math.min(t[0], x), Math.min(t[1], z), Math.max(t[2], x), Math.max(t[3], z)] : [x, z, x, z]);
  } });
  const arched = (r, wide) => { const t = tops.get(r); return !!t && Math.hypot(t[2] - t[0], t[3] - t[1]) < 0.6 * wide; };
  const rooms = list.map((pane, i) => {
    const at = place(pane, i), w = windows.get(find(i)), wide = Math.hypot(w[3] - w[0], w[5] - w[2]), high = w[4] - w[1];
    const hall = wide > HALL[0] && high > HALL[1] && Math.max(wide, high) < HALL[2], one = hall || (wide <= ROOM[0] && high <= ROOM[1]);
    const [x, y, z] = one ? [0, 0, 0] : [0, 1, 2].map(k => Math.floor((at[k] - w[k]) / CELL[k % 2])), foot = w[1] + y * CELL[1];
    const large = y === 0 && wide >= SHOP[0] && high >= SHOP[1] && wide * high >= SHOP[2] && w[1] - low.get(`${cell(w[0])},${cell(w[2])}`) < SHOP[3];
    // on the campus such glass is a glass wall; in a town it is a shop's only where a shop is known, else an entrance or a plain room, or a window like any other
    const town = inTown(w[2]), trade = town && large ? tradeAt((w[0] + w[3]) / 2, (w[2] + w[5]) / 2) : null, shop = large && (!town || trade !== null), entry = town && large && !shop && high >= DOOR;
    const use = useAt((w[0] + w[3]) / 2, (w[2] + w[5]) / 2), nave = !use && (large || hall) && high > 1.2 * wide && arched(find(i), wide); if (nave) return { on: NAVE[0], look: 64 * KIND.hall + NAVE[1], foot: w[1], high, k: w[3] - w[0] > w[5] - w[2] ? 0 : 2, from: w[w[3] - w[0] > w[5] - w[2] ? 0 : 2], wide: w[3] - w[0] > w[5] - w[2] ? w[3] - w[0] : w[5] - w[2] };
    const kind = shop ? KIND.shop : hall ? KIND.hall : one ? KIND.home : KIND.office, k = w[3] - w[0] > w[5] - w[2] ? 0 : 2; // k: the axis the wall runs along
    const [a, b] = dice(w[0] + x * CELL[0], foot, w[2] + z * CELL[0]);
    const on = use === 'deck' || (hall && !entry && use !== 'teach') ? 0 : hall && !entry ? TEACH_HALL : BUSY[use] ? busier(a, BUSY[use]) : a;
    // a shop has its trade in the upper two bits of its six; all glass of a residence hall has the upper half of a single window's numbers (nothing is looked into there), a single window of another known building the lower half (look.js PANE_ROOM)
    const look = use === 'deck' ? 64 * KIND.hall + DECK_LOOK : use === 'home' ? 64 * KIND.home + 32 + (b >> 3) : entry ? 64 * KIND.hall + ENTRY + (b >> 5) : 64 * kind + (hall ? HALL_LOOK : kind === KIND.shop ? 16 * (trade ?? 2) + (b >> 4) : use && kind === KIND.home ? b >> 3 : b >> 2);
    return { on, look, foot, high: one ? high : CELL[1], k, from: one ? w[k] : w[k] + (k ? z : x) * CELL[0], wide: one ? w[k + 3] - w[k] : CELL[0] };
  });
  let first = 0;
  return cut.map(({ list: own, of }, m) => {
    const { xyz } = meshes[m], share = v => Math.min(1, Math.max(0, v)), out = new Uint8Array(xyz.length / 3 * 4);
    for (let v = 0; v < of.length; v++) {
      const r = rooms[first + of[v]]; if (of[v] < 0 || !r) continue;
      out[4 * v] = r.on; out[4 * v + 1] = r.look; out[4 * v + 2] = Math.round(255 * share((xyz[3 * v + 1] - r.foot) / Math.max(r.high, 0.01)));
      out[4 * v + 3] = Math.round(254 * share((xyz[3 * v + r.k] - r.from) / Math.max(r.wide, 0.01)));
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
