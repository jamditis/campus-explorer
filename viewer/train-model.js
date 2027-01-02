// The shapes of an NJ Transit train for viewer/trains.js, built in code: a MultiLevel coach, its cab car, an ALP-45DP
// locomotive, a bogie, a door leaf and a pantograph. A car's own frame: +z toward the end away from New York, +y up from
// the top of the rails, metres. Sizes and places come from PLAN in train-paint.js, with their sources; windows, letters and
// the stripe are pictures drawn there. Every wall is one sheet cut into cells, and a cell is either one colour or one
// piece of the drawn sheet, so nothing lies on top of another surface and flickers far away.
import { PLAN, TONE, END, uvAt } from './train-paint.js';

const K = PLAN.coach, L = PLAN.loco;
const C = { ...TONE, roof: '#919394', rib: '#5f615f', dark: '#2a2b2c', under: '#4a4743', frame: '#5a554f', inside: '#b9ae97', panel: '#8d877b', floor: '#4c4a47', steel: '#6f7376', ballast: '#8a8178', rust: '#5a4b40', arm: '#8e3a2b', wheel: '#57524d', gear: '#7c8386', horn: '#1d2a58' };
export const BODY = { half: K.half, coachEnd: K.end, locoEnd: L.end, doorSlide: 0.82 };
/** The front's z on the locomotive at a height: a flat front that leans back. */
const noseZ = y => L.end - (y - L.front.y[0]) * L.front.lean;
/** Where the lamps are, [x, y, z] in the car's own frame: white when that end leads, red when it is the tail; a fourth number is its share of glow (two lamps in one glass). */
export const LAMPS = {
  loco: {
    head: [...[-1, 1].map(m => [m * L.lamps.x, L.lamps.y, noseZ(L.lamps.y) + 0.03, 0.5]), ...[-1, 1].map(m => [m * L.corner.x, L.corner.y, noseZ(L.corner.y) + 0.03])],
    tail: [-1, 1].map(m => [m * L.tail.x, L.tail.y, noseZ(L.tail.y) + 0.03]),
  },
  cab: {
    head: [...[-1, 1].map(m => [m * 0.14, 3.845, -K.end - 0.03, 0.5]), ...[-1, 1].map(m => [m * 1.07, 1.45, -K.end - 0.03])],
    tail: [-1, 1].map(m => [m * 1.1, 3.6, -K.end - 0.03]),
  },
};
const DOOR = { ...K.door, deep: 1.15 };
/** The door leaves of a coach's side: the middle of each, and the way it slides open (along z, into the wall toward the car's end: UNVERIFIED). */
export const LEAVES = [-1, 1].map(way => ({ z: way * DOOR.z, way }));

export function buildTrainModel(THREE) { const { track, parts } = trainParts(THREE); return { track, ...Object.fromEntries(Object.entries(parts).map(([k, make]) => [k, make()])) }; }
/** The same in pieces: `parts`, a function for each that makes it. */
export function trainParts(THREE) {
  const _u = new THREE.Vector3(), _w = new THREE.Vector3(), _n = new THREE.Vector3();
  const PLAIN = uvAt('plain', 0.5, 0.5), colours = new Map(); // colours: each by its words

  /** How bright a window is at a height, 0.45 to 1: lamps in the ceiling of each deck, seats below. */
  const lamplight = y => 0.45 + 0.55 * Math.min(1, Math.max(0, y < 2.2 ? (y - K.lower[0]) / 0.6 : (y - 3) / 0.8));

  /**
   * A mesh in the making: flat quads with a colour, `fin` = [glow after dark, gloss (glass), always lit, 1 for a car's
   * number], and the place on the drawn sheet of each corner (none: plain colour).
   */
  function sheet() {
    const pos = [], nor = [], col = [], fin = [], uv = [];
    const put = (points, colour, f, t) => {
      if (!colours.has(colour)) colours.set(colour, new THREE.Color(colour)); const { r, g, b } = colours.get(colour); // to read the words of a colour for each face took most of the time
      for (let i = 0; i < points.length; i++) { const p = points[i], [u, v] = t ? t[i] : PLAIN; pos.push(p[0], p[1], p[2]); nor.push(_n.x, _n.y, _n.z); col.push(r, g, b); fin.push(f[0] && f[0] * lamplight(p[1]), f[1], f[2], f[3] ?? 0); uv.push(u, v); }
    };
    const quad = (a, b, c, d, colour, f = [0, 0, 0], t = null) => { // counter-clockwise seen from outside
      _u.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]); _w.set(d[0] - b[0], d[1] - b[1], d[2] - b[2]);
      _n.crossVectors(_u, _w).normalize(); put([a, b, c, a, c, d], colour, f, t && [t[0], t[1], t[2], t[0], t[2], t[3]]);
    };
    const tri = (a, b, c, colour, f = [0, 0, 0]) => {
      _u.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); _w.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]);
      _n.crossVectors(_u, _w).normalize(); put([a, b, c], colour, f, null);
    };
    /** The last quad again with a normal at each corner: round parts look round with few faces. */
    const smooth = (a, b, c, d) => [a, b, c, a, c, d].forEach((n, i) => { const at = nor.length - 18 + i * 3; _n.set(...n).normalize(); nor[at] = _n.x; nor[at + 1] = _n.y; nor[at + 2] = _n.z; });
    const flip = p => [-p[0], p[1], p[2]];
    /** A quad on the +x side and its mirror picture on the other. */
    const both = (a, b, c, d, colour, f) => { quad(a, b, c, d, colour, f); quad(flip(b), flip(a), flip(d), flip(c), colour, f); };
    const box = (x0, x1, y0, y1, z0, z1, colour, f) => {
      quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], colour, f); quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], colour, f);
      quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], colour, f); quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], colour, f);
      quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], colour, f); quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], colour, f);
    };
    /** A box on each side of the car, x0 to x1 from the middle. */
    const boxes = (x0, x1, ...rest) => { box(x0, x1, ...rest); box(-x1, -x0, ...rest); };
    /** A wheel or another round part: its axis along `axis`, from a - half to a + half. */
    const wheel = (x, y, z, r, half, colour, n = 14, axis = 'x', face = colour) => {
      const at = (k, h) => { const s = Math.sin(k / n * Math.PI * 2) * r, c = Math.cos(k / n * Math.PI * 2) * r; return axis === 'x' ? [x + h, y + s, z + c] : [x + c, y + s, z - h]; };
      const mid = h => (axis === 'x' ? [x + h, y, z] : [x, y, z - h]);
      for (let k = 0; k < n; k++) {
        quad(at(k, -half), at(k, half), at(k + 1, half), at(k + 1, -half), colour);
        const o = mid(0), way = q => at(q, 0).map((v, i) => v - o[i]), n0 = way(k), n1 = way(k + 1); smooth(n0, n0, n1, n1);
        tri(mid(half), at(k + 1, half), at(k, half), face); tri(mid(-half), at(k, -half), at(k + 1, -half), face);
      }
    };
    /** A round tube along points [x, y] in the plane z = const. */
    const tube = (points, z, r, colour, n = 8) => {
      const ring = points.map((p, i) => {
        const a = points[Math.max(0, i - 1)], b = points[Math.min(points.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l;
        return Array.from({ length: n }, (_, k) => { const t = k / n * Math.PI * 2, s = Math.cos(t) * r; return [p[0] + nx * s, p[1] + ny * s, z + Math.sin(t) * r]; });
      });
      const way = (i, k) => [ring[i][k][0] - points[i][0], ring[i][k][1] - points[i][1], ring[i][k][2] - z];
      for (let i = 1; i < ring.length; i++) for (let k = 0; k < n; k++) {
        const l = (k + 1) % n;
        quad(ring[i - 1][k], ring[i - 1][l], ring[i][l], ring[i][k], colour); smooth(way(i - 1, k), way(i - 1, l), way(i, l), way(i, k));
      }
    };
    const geometry = () => {
      const g = new THREE.BufferGeometry();
      for (const [name, list, n] of [['position', pos, 3], ['normal', nor, 3], ['color', col, 3], ['fin', fin, 4], ['uv', uv, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
      return g;
    };
    return { quad, tri, both, box, boxes, wheel, tube, geometry };
  }

  /** Half-width of a profile [[x, y], ...] (bottom to top) at height y. */
  const widthAt = (profile, y) => {
    for (let i = 1; i < profile.length; i++) {
      const [x0, y0] = profile[i - 1], [x1, y1] = profile[i];
      if (y <= y1) return x0 + (x1 - x0) * Math.max(0, y - y0) / (y1 - y0);
    }
    return profile.at(-1)[0];
  };

  /**
   * Both sides as one sheet: rows between the heights `ys`, columns between the cuts `zs` (a number, or a function of the
   * height for a slanted cut). `paint(z, y, side)` of a cell's middle gives its colour, or { c: colour, f: fin, at(z, y):
   * its place on the drawn sheet }, or null for no wall there.
   */
  function shell(s, profile, ys, zs, paint) {
    const cut = (z, y) => (typeof z === 'function' ? z(y) : z), top = ys.length - 1;
    for (let j = 0; j < top; j++) for (let i = 0; i < zs.length - 1; i++) for (const side of [1, -1]) {
      const y0 = ys[j], y1 = ys[j + 1], ym = (y0 + y1) / 2, got = paint((cut(zs[i], ym) + cut(zs[i + 1], ym)) / 2, ym, side);
      if (!got || [y0, y1].every(y => cut(zs[i], y) === cut(zs[i + 1], y))) continue;
      const { c, f, at } = typeof got === 'string' ? { c: got } : got, x0 = side * widthAt(profile, y0), x1 = side * widthAt(profile, y1);
      const [a, b] = side > 0 ? [i + 1, i] : [i, i + 1], p = [[x0, y0, cut(zs[a], y0)], [x0, y0, cut(zs[b], y0)], [x1, y1, cut(zs[b], y1)], [x1, y1, cut(zs[a], y1)]];
      s.quad(...p, c, f, at && p.map(q => at(q[2], q[1])));
    }
  }
  /** An end wall: rows across the profile at z(y), facing `way` along z; `paint(x, y)` as in shell (its `at` takes x and y), columns between `xs` (metres, clipped to the profile). */
  function endWall(s, profile, ys, xs, zAt, way, paint) {
    for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < xs.length - 1; i++) {
      const y0 = ys[j], y1 = ys[j + 1], w0 = widthAt(profile, y0), w1 = widthAt(profile, y1), clip = (x, w) => Math.max(-w, Math.min(w, x));
      if (clip(xs[i], w0) === clip(xs[i + 1], w0) && clip(xs[i], w1) === clip(xs[i + 1], w1)) continue;
      const got = paint((xs[i] + xs[i + 1]) / 2, (y0 + y1) / 2);
      if (!got) continue;
      const { c, f, at } = typeof got === 'string' ? { c: got } : got, [a, b] = way > 0 ? [i, i + 1] : [i + 1, i];
      const p = [[clip(xs[a], w0), y0, zAt(y0)], [clip(xs[b], w0), y0, zAt(y0)], [clip(xs[b], w1), y1, zAt(y1)], [clip(xs[a], w1), y1, zAt(y1)]];
      s.quad(...p, c, f, at && p.map(q => at(q[0], q[1])));
    }
  }
  const within = (v, [a, b]) => v > a && v < b;
  const sorted = list => [...new Set(list)].sort((a, b) => a - b);
  const share = (v, [a, b]) => (v - a) / (b - a);
  const GLASS = [1, 1, 0, 0], NUMBER = [0, 0, 0, 1];
  /** A piece of the drawn sheet, `left` to `right` as the viewer sees it. */
  const picture = (name, left, right, ys, f, c = '#ffffff') => ({ c, f, at: (h, y) => uvAt(name, share(h, [left, right]), share(y, ys)) });
  /** The first of a row of eight numbers; the shader steps to the car's own (NUMBER_STEP). */
  const number = (name, left, right, ys) => ({ c: '#ffffff', f: NUMBER, at: (h, y) => uvAt(name, share(h, [left, right]) / 8, share(y, ys)) });

  // ---- the coach: two decks between the bogies, one level over them where the doors are ----
  // the roof's shape in the middle, past the doors and at the car's ends, bottom to top
  const ROOFS = {
    mid: [[1.515, K.eave - 0.02], [1.46, 4.06], [1.2, 4.22], [0.7, 4.36], [0, K.height]],
    past: [[1.515, K.endEave - 0.02], [1.02, 4.12], [0.5, 4.3], [0, 4.34]],
    cap: [[1.515, K.capEave - 0.02], [1.12, 3.9], [0.55, 4.08], [0, 4.12]],
  };
  function coach(cab) {
    const s = sheet(), { half, end, pitch, door } = K, wall = [[half, 0], [half, 5]], edge = K.bays / 2 * pitch, [low, sill] = K.sill, [dip0, dip1] = K.dip;
    const slant = m => y => m * (y >= sill ? dip1 : dip0 + (y - low) / (sill - low) * (dip1 - dip0));
    const bay = i => -edge + i * pitch, bays = Array.from({ length: K.bays + 1 }, (_, i) => bay(i));
    // the two-deck part: a window bay is one picture; the glass rows are apart, so the light in them follows the deck
    shell(s, wall, [low, sill, ...K.lower, ...K.stripe, ...K.upper, K.eave], [slant(-1), -K.stripeEnd, ...bays, K.stripeEnd, slant(1)], (z, y, side) => {
      if (within(y, K.stripe) && Math.abs(z) < K.stripeEnd) return picture('stripe', side * K.stripeEnd, -side * K.stripeEnd, K.stripe); // blue at the viewer's left on both sides
      const glass = within(y, K.lower) || within(y, K.upper) ? GLASS : undefined;
      if (Math.abs(z) > edge) return picture('louvre', Math.sign(z) * edge, Math.sign(z) * (door.z - door.half), [low, K.eave]);
      const i = Math.floor((z + edge) / pitch), [a, b] = side > 0 ? [bay(i + 1), bay(i)] : [bay(i), bay(i + 1)];
      return picture('bay', a, b, [low, K.eave], glass);
    });
    const { number: num, flag } = K;
    for (const m of [-1, 1]) {
      const front = cab && m < 0, letters = front ? K.cabLetters : K.letters, isDoor = z => Math.abs(Math.abs(z) - door.z) < door.half;
      const cuts = [dip1, door.z - door.half, door.z + door.half, END.z[0], ...num.z, ...letters.z, ...(front ? flag.z : []), K.cap, end];
      const rows = sorted([sill, door.y0, door.y1, ...num.y, ...letters.y, ...(front ? flag.y : []), K.capEave, K.endEave]);
      shell(s, wall, rows, sorted(cuts.map(z => m * z)), (z, y, side) => {
        const a = Math.abs(z), read = (name, zs, ys) => picture(name, side * m > 0 ? m * zs[1] : m * zs[0], side * m > 0 ? m * zs[0] : m * zs[1], ys);
        if (a > K.cap && y > K.capEave || isDoor(z) && within(y, [door.y0, door.y1])) return null;
        if (a < door.z - door.half) return picture('louvre', m * edge, m * (door.z - door.half), [low, K.eave]);
        if (a < END.z[0]) return { c: '#ffffff', at: (h, q) => uvAt(front ? 'cabEnd' : 'coachEnd', 0, share(q, END.y)) }; // round the door: the seams of the wall beside it, run on
        if (within(a, num.z) && within(y, num.y)) { const p = side * m > 0 ? [m * num.z[1], m * num.z[0]] : [m * num.z[0], m * num.z[1]]; return number(cab ? 'cabNumber' : 'coachNumber', ...p, num.y); }
        // a coach has the letters at the viewer's left end, the cab car beside its cab [P]
        if (within(a, letters.z) && within(y, letters.y) && (cab ? front : side * m > 0)) return read('letters', letters.z, letters.y);
        if (front && within(a, flag.z) && within(y, flag.y)) return read('flag', flag.z, flag.y);
        return picture(front ? 'cabEnd' : 'coachEnd', m * END.z[0], m * END.z[1], END.y, [front ? 0.1 : 0.7, 1, 0, 0]);
      });
    }
    // the roof: ribs along the middle part, smooth slopes past the doors, each part closed where it steps down
    const roof = (profile, z0, z1, ribs) => {
      const y0 = profile[0][1], ys = sorted([...profile.map(p => p[1]), ...(ribs ? [4.09, 4.15, 4.18, 4.25, 4.28] : [])]);
      shell(s, profile, ys, [z0, z1], (z, y) => (ribs && (within(y, [4.06, 4.09]) || within(y, [4.15, 4.18]) || within(y, [4.25, 4.28])) ? C.rib : y < y0 + 0.1 ? C.light : C.roof));
      s.both([half - 0.02, y0, z0], [half + 0.015, y0, z0], [half + 0.015, y0, z1], [half - 0.02, y0, z1], C.shade); // the gutter's underside
    };
    const step = (outer, inner, z, way) => { // the face between two roofs, seen from the lower one
      const ys = sorted([inner[0][1], ...outer.map(p => p[1]), ...inner.map(p => p[1])]);
      for (let j = 0; j < ys.length - 1; j++) {
        const [y0, y1] = [ys[j], ys[j + 1]], o = y => (y < outer[0][1] ? half : widthAt(outer, y)), i = y => Math.min(o(y), widthAt(inner, y)), p = [[i(y0), y0, z], [o(y0), y0, z], [o(y1), y1, z], [i(y1), y1, z]];
        if (way > 0) s.both(...p, C.light); else s.both(p[1], p[0], p[3], p[2], C.light);
      }
    };
    roof(ROOFS.mid, -dip1, dip1, true);
    for (const m of [-1, 1]) {
      const span = (a, b) => (m > 0 ? [a, b] : [-b, -a]);
      roof(ROOFS.past, ...span(dip1, K.cap)); roof(ROOFS.cap, ...span(K.cap, end));
      step(ROOFS.mid, ROOFS.past, m * dip1, m); step(ROOFS.past, ROOFS.cap, m * K.cap, m);
      const [a, b] = span(8.9, 11.3); s.box(-0.72, 0.72, 4.1, 4.38, a, b, C.shade); // the air conditioner over each end [P: seen over the cab]
      s.boxes(half - 0.05, 1.53, door.y1 + 0.03, door.y1 + 0.07, ...span(door.z - 0.55, door.z + 0.55), C.shade); // the rain strip over the door
    }
    // the doorways: a lit vestibule set back in the wall; the leaves (LEAVES) close them a little inside the wall
    const x = half, xi = x - DOOR.deep, dim = [0.6, 0, 0.12], { y0, y1 } = door;
    for (const m of [-1, 1]) {
      const z0 = m * door.z - door.half, z1 = m * door.z + door.half;
      for (const [a, b, c] of [[z0, z0 + 0.16, C.inside], [z0 + 0.16, z1 - 0.16, C.panel], [z1 - 0.16, z1, C.inside]]) s.both([xi, y0, b], [xi, y0, a], [xi, y1, a], [xi, y1, b], c, dim);
      for (const [xo, xn, frame] of [[x, x - 0.08, true], [x - 0.08, xi, false]]) { // the frame outside the leaf is bare metal, the rest is lit
        const [ceiling, wall, ground] = frame ? [C.shade, C.shade, C.steel] : [C.light, C.inside, C.floor], [cl, wl, gl] = frame ? [] : [[1, 0, 0.3], dim, [0.3, 0, 0.03]];
        s.both([xo, y0, z1], [xo, y0, z0], [xn, y0, z0], [xn, y0, z1], ground, gl);
        s.both([xn, y1, z1], [xn, y1, z0], [xo, y1, z0], [xo, y1, z1], ceiling, cl);
        s.both([xn, y0, z1], [xn, y1, z1], [xo, y1, z1], [xo, y0, z1], wall, wl);
        s.both([xo, y0, z0], [xo, y1, z0], [xn, y1, z0], [xn, y0, z0], wall, wl);
      }
    }
    // underside: the low floor between the bogies with its slanted ends, and the high floor over them
    const belly = low - 0.09, bx = half - 0.13;
    s.quad([-bx, belly, -dip0], [bx, belly, -dip0], [bx, belly, dip0], [-bx, belly, dip0], C.under);
    s.both([bx, belly, dip0], [bx, belly, -dip0], [half, low, -dip0], [half, low, dip0], C.shade);
    for (const m of [-1, 1]) {
      const p = [[-half, low, m * dip0], [half, low, m * dip0], [half, sill, m * dip1], [-half, sill, m * dip1]], q = [[-bx, belly, m * dip0], [bx, belly, m * dip0], p[1], p[0]];
      const f = [[-half, sill, m * dip1], [half, sill, m * dip1], [half, sill, m * end], [-half, sill, m * end]];
      if (m > 0) { s.quad(...p, C.under); s.quad(...q, C.under); s.quad(...f, C.under); }
      else { s.quad(p[1], p[0], p[3], p[2], C.under); s.quad(q[1], q[0], q[3], q[2], C.under); s.quad(f[1], f[0], f[3], f[2], C.under); }
      // under the high floor (places UNVERIFIED): the draw gear, step boxes at the corners, gear by the bogie
      const span = (a, b) => (m > 0 ? [a, b] : [-b, -a]);
      s.box(-0.2, 0.2, 0.68, 0.98, ...span(11.4, 12.94), C.dark); s.boxes(1.02, 1.44, 0.45, sill - 0.01, ...span(12.05, end - 0.04), C.under); s.boxes(0.9, 1.4, 0.72, sill, ...span(11.05, 11.75), C.frame);
      s.boxes(1.28, 1.42, 0.78, sill, ...span(7.75, 8.15), C.frame);
    }
    // the ends: a door in the middle with the black folding diaphragm round it
    const cap = [[half, 0], [half, K.capEave], ...ROOFS.cap.slice(1)], arch = (w, y, r) => [[-w, 1.18], [-w, y - r], ...[0.25, 0.5, 0.75].map(t => [-w + r - Math.cos(t * Math.PI / 2) * r, y - r + Math.sin(t * Math.PI / 2) * r]), [-w + r, y]];
    const gate = (w, y, r) => { const l = arch(w, y, r); return [...l, ...l.map(([a, b]) => [-a, b]).reverse()]; };
    for (const m of [-1, 1]) {
      if (cab && m < 0) {
        endWall(s, cap, [sill, K.capEave, ...cap.slice(2).map(p => p[1])], [-half, half], () => -end, -1, () => picture('cabFront', half, -half, [sill, sill + 3.1], [0.1, 1, 0, 0]));
        s.tube(gate(0.61, 3.55, 0.2), -end - 0.12, 0.115, C.black);
        s.box(-1.42, 1.42, 0.9, sill, -end - 0.05, -end + 0.3, C.gear); s.box(-0.66, 0.66, 0.93, 1.16, -end - 0.22, -end - 0.05, C.black); // the buffer beam and its plate
        s.boxes(1.0, 1.4, 0.42, 0.9, -end - 0.02, -end + 0.6, C.gear); // cable boxes
        for (const n of [-1, 1]) { const p = [[0, 0.28, -end - 0.3], [n * 1.15, 0.28, -end + 0.05], [n * 1.15, 0.62, -end + 0.15], [0, 0.62, -end - 0.1]]; s.quad(...(n > 0 ? [p[1], p[0], p[3], p[2]] : p), C.under); s.quad(...(n > 0 ? p : [p[1], p[0], p[3], p[2]]), C.under); } // the plough
        s.boxes(0.36, 0.44, 4.08, 4.42, -end + 0.25, -end + 0.6, C.gear); // lifting lugs beside the horns
        for (const [h, y, r] of [[-0.18, 4.23, 0.07], [0, 4.27, 0.1], [0.18, 4.22, 0.06]]) s.wheel(h, y, -end + 0.35, r, 0.2, C.horn, 8, 'z', C.black);
      } else {
        endWall(s, cap, [sill, 1.2, 3.3, K.capEave, ...cap.slice(2).map(p => p[1])], [-half, -0.45, 0.45, half], () => m * end, m, (h, y) => (Math.abs(h) < 0.45 && within(y, [1.2, 3.3]) ? C.dark : C.metal));
        s.tube(gate(0.55, 3.45, 0.18), m * (end + 0.075), 0.08, C.black);
      }
    }
    return s.geometry();
  }

  // ---- the locomotive: a cab at each end with a flat raked front, black wedges at the corners, air intakes along the roof ----
  function loco() {
    const s = sheet(), { half, front, side, roof, mask } = L, [f0, f1] = front.y, w = front.half, wall = [[half, 0], [half, 5]], end = L.end;
    const corner = y => noseZ(y) - side.back; // where the wedge meets the side
    const sill = 1.05, line = f0, top = side.top, zr = end - roof.back - 1; // zr: where the roof stops rising
    const words = { z: [8.35, 9.4], y: [1.27, 1.475] }, pane = { z: [8.45, 8.95], y: [2.3, 2.95] }, cabDoor = [7.35, 8.05];
    const cuts = sorted([-L.stripeEnd, L.stripeEnd, ...[-1, 1].flatMap(m => [...words.z, ...pane.z, ...cabDoor].map(z => m * z))]);
    shell(s, wall, sorted([sill, line, ...L.stripe, ...words.y, 1.74, ...pane.y, top]), [y => -corner(y), ...cuts.map(z => y => Math.max(-corner(y), Math.min(corner(y), z))), corner], (z, y, sd) => {
      const a = Math.abs(z), m = Math.sign(z);
      if (y < line) return C.sill;
      if (within(y, L.stripe) && a < L.stripeEnd) return picture('locoStripe', sd * L.stripeEnd, -sd * L.stripeEnd, L.stripe);
      if (within(y, [1.7, 1.74])) return C.front;
      if (within(a, words.z) && within(y, words.y) && sd * m > 0) return picture('lettersLoco', m * words.z[1], m * words.z[0], words.y);
      if (within(a, pane.z) && within(y, pane.y)) return { c: C.black, f: [0.05, 1, 0] };
      if (within(a, cabDoor) && y < pane.y[1]) return '#65686b';
      return C.loco;
    });
    for (const m of [1, -1]) {
      const out = (a, b, c, d, colour, f) => (m > 0 ? s.quad(a, b, c, d, colour, f) : s.quad(b, a, d, c, colour, f)), Z = z => m * z;
      const zn = y => Z(noseZ(y)), { letters, patch, plate } = L;
      endWall(s, [[w, 0], [w, 5]], sorted([f0, patch.y[0], letters.y[1], patch.y[1], plate.y[0], plate.y[1], f1]), sorted([-w, letters.x[0], plate.x[0], letters.x[1], patch.x[0], plate.x[1], patch.x[1], w]), zn, m, (h, y) => {
        const u = h * m; // from the viewer's left
        const at = (name, box) => picture(name, m * box.x[0], m * box.x[1], box.y);
        if (within(u, letters.x) && within(y, letters.y)) return at('lettersWhite', letters);
        if (within(u, patch.x) && within(y, patch.y)) return at('patch', patch);
        if (within(u, plate.x) && within(y, plate.y)) return number('locoNumber', m * plate.x[0], m * plate.x[1], plate.y);
        return picture('locoFront', -m * w, m * w, front.y, [0.08, 1, 0, 0]);
      });
      // the wedge between the front and the side, the orange line under it, and the silver roof that rises from the front
      for (const n of [1, -1]) {
        const o = (a, b, c, d, colour, f) => (n > 0 ? out(a, b, c, d, colour, f) : out(b, a, d, c, colour, f)), X = v => n * v;
        const F0 = [X(w), f0, zn(f0)], F1 = [X(w), f1, zn(f1)], S0 = [X(half), f0, Z(corner(f0))], S1 = [X(half), top, Z(corner(top))], R = [X(roof.half), roof.y, Z(zr)], B = [X(half + 0.01), top - 0.01, Z(zr)];
        o(F0, S0, S1, F1, C.black, [0, 0.75, 0]);
        o([X(w), sill, zn(f0)], [X(half), sill, Z(corner(sill))], S0, F0, C.sill);
        const t = (a, b, c, colour) => (n * m > 0 ? s.tri(a, b, c, colour) : s.tri(b, a, c, colour));
        t(S1, R, F1, C.front); t(S1, B, R, C.loco);
      }
      out([-w, f1, zn(f1)], [w, f1, zn(f1)], [roof.half, roof.y, Z(zr)], [-roof.half, roof.y, Z(zr)], C.front);
      out([-w, sill, zn(f0)], [w, sill, zn(f0)], [w, f0, zn(f0)], [-w, f0, zn(f0)], C.sill);
      const span = (a, b) => (m > 0 ? [a, b] : [-b, -a]), nose = y => noseZ(y);
      // under the front: the pilot, a steel plate, the coupler, hose boxes; black grab irons over it; five horns on the roof
      s.box(-1.35, 1.35, 0.32, sill, ...span(end - 1.1, end - 0.12), C.black); s.box(-0.6, 0.6, 0.83, sill, ...span(end - 0.12, end + 0.04), C.steel); s.box(-0.2, 0.2, 0.62, 0.86, ...span(end - 0.12, end + 0.28), C.under);
      s.boxes(0.75, 1.0, 0.58, 0.72, ...span(end - 0.12, end - 0.04), '#7d1d1b'); s.boxes(1.3, 1.36, 0.38, 0.72, ...span(end - 0.1, end - 0.06), C.sill);
      s.boxes(0.6, 1.04, 2.13, 2.16, ...span(nose(2.15) + 0.05, nose(2.15) + 0.08), C.black); s.box(-0.2, 0.2, 1.83, 1.86, ...span(nose(1.85) + 0.05, nose(1.85) + 0.08), C.black); s.box(-0.18, 0.18, 1.49, 1.515, ...span(nose(1.5) + 0.05, nose(1.5) + 0.08), C.black);
      [[0.24, 3.9, 0.085], [0.38, 3.98, 0.1], [0.56, 4.01, 0.12], [0.74, 3.98, 0.1], [0.88, 3.9, 0.085]].forEach(([h, y, r]) => s.wheel(m * h, y, Z(nose(f1) - 0.55), r, 0.16, C.horn, 10, 'z')); s.box(...(m > 0 ? [0.5, 0.62] : [-0.62, -0.5]), 3.7, 3.95, ...span(nose(f1) - 0.62, nose(f1) - 0.48), C.dark);
      s.boxes(half - 0.03, 1.53, 1.2, 2.85, ...span(7.23, 7.26), C.sill); s.boxes(half - 0.03, 1.53, 1.2, 2.85, ...span(8.14, 8.17), C.sill); // the rails beside the cab door
    }
    // the roof between the cabs: slopes with black intakes (their places UNVERIFIED), a nearly flat top
    const rise = [[half + 0.01, top - 0.01], [roof.half, roof.y]], rp = [...rise, [0, roof.y + 0.04]], grilles = [[-7.1, -5.3], [-4.6, -2.4], [-1.6, 0.6], [1.4, 3.6], [4.5, 6.9]], mid = [top + 0.12, roof.y - 0.16];
    shell(s, rise, [top - 0.01, ...mid, roof.y], [-zr, ...grilles.flat(), zr], (z, y) => {
      const g = grilles.find(q => within(z, q)); return g && within(y, mid) ? picture('grille', g[0], g[1], mid) : C.loco;
    });
    shell(s, rp, [roof.y, roof.y + 0.04], [-zr, zr], () => C.shade);
    s.box(-0.62, 0.62, roof.y, 4.33, 2.6, 5.4, C.shade); s.box(-0.62, 0.62, roof.y, 4.36, -1.6, 2, C.steel); s.boxes(0.3, 0.55, 4.32, 4.38, 3, 5, C.dark); // roof gear and the engines' outlets (UNVERIFIED)
    s.box(-0.68, 0.68, roof.y, 4.33, -7.2, -4.4, C.arm); s.box(-0.03, 0.03, 4.36, 4.42, -4.4, -1.7, C.light); // the pantograph's base and its busbar
    // under the frame: tanks, and the two bogies with their real wheels; the coaches' bogies are of another size
    s.quad([-half, sill, -end + 0.6], [half, sill, -end + 0.6], [half, sill, end - 0.6], [-half, sill, end - 0.6], C.under);
    s.box(-1.3, 1.3, 0.34, sill, -3.9, 3.9, C.dark); s.boxes(1.3, 1.36, 0.45, 0.9, -3.2, 3.2, C.under);
    for (const m of [-1, 1]) {
      const z = m * L.bogies / 2; s.boxes(1.05, 1.2, 0.55, 0.92, z - 2.1, z + 2.1, C.under); s.boxes(1.2, 1.3, 0.6, 1, z - 0.35, z + 0.35, C.frame); s.box(-1.05, 1.05, 0.5, 0.75, z - 0.3, z + 0.3, C.dark);
      for (const e of [-1, 1]) { for (const n of [-1, 1]) s.wheel(n * 0.78, L.wheel, z + e * L.base / 2, L.wheel, 0.065, C.wheel, 16); s.boxes(1.2, 1.32, 0.42, 0.72, z + e * L.base / 2 - 0.2, z + e * L.base / 2 + 0.2, C.frame); }
    }
    return s.geometry();
  }

  /** A coach's bogie: 36 in wheels [W1] 2.59 m (8 ft 6 in, UNVERIFIED) apart, the frame outside them as in the picture of 7020. */
  function bogie() {
    const s = sheet(), r = 0.457, a = 1.295;
    s.boxes(1.05, 1.2, 0.3, 0.62, -0.72, 0.72, C.frame); s.boxes(1.2, 1.25, 0.34, 0.5, -0.4, 0.4, C.under); // the frame hangs low in the middle
    for (const e of [-1, 1]) {
      const [z0, z1] = e > 0 ? [0.72, 1.75] : [-1.75, -0.72];
      s.boxes(1.05, 1.18, 0.62, 0.84, z0, z1, C.frame); s.boxes(1.05, 1.18, 0.4, 0.62, e > 0 ? 0.72 : -0.9, e > 0 ? 0.9 : -0.72, C.frame);
      s.boxes(1.1, 1.26, 0.3, 0.62, e * a - 0.17, e * a + 0.17, C.under); // axle boxes
      for (const m of [-1, 1]) { s.wheel(m * 0.77, r, e * a, r, 0.065, C.wheel, 16); s.wheel(m * 1.27, r, e * a, 0.13, 0.03, C.wheel, 8); }
      s.boxes(1.18, 1.27, 0.66, 0.74, e > 0 ? 0.35 : -1.6, e > 0 ? 1.6 : -0.35, C.under); // the link to the car's floor
      s.boxes(0.86, 1.04, 0.2, 0.6, e * 0.55 - 0.1, e * 0.55 + 0.1, C.under); // brake gear by each wheel
      s.box(-0.71, 0.71, r - 0.07, r + 0.07, e * a - 0.07, e * a + 0.07, C.dark);
    }
    s.box(-1.2, 1.2, 0.62, 0.9, -0.34, 0.34, C.under); s.boxes(1.12, 1.24, 0.62, 0.98, -0.3, 0.3, C.dark); // the cross beam and its springs
    return s.geometry();
  }

  /** The door leaf for the +x side, its middle at z 0; turned half round for the other side. */
  function leaf() {
    const s = sheet(), x1 = K.half - 0.05, x0 = x1 - 0.04, h = DOOR.half + 0.02, { y0, y1 } = DOOR;
    const p = [[x1, y0, h], [x1, y0, -h], [x1, y1, -h], [x1, y1, h]];
    s.quad(...p, '#ffffff', [0.9, 1, 0], [[0, 0], [1, 0], [1, 1], [0, 1]].map(q => uvAt('leaf', ...q)));
    s.quad([x0, y0, -h], [x0, y0, h], [x0, y1, h], [x0, y1, -h], C.light);
    for (const m of [-1, 1]) { const q = [[x0, y0, m * h], [x1, y0, m * h], [x1, y1, m * h], [x0, y1, m * h]]; s.quad(...(m > 0 ? q : [q[1], q[0], q[3], q[2]]), C.rubber); }
    return s.geometry();
  }

  /** A pantograph with its base at y 0 and its head at y 1, to be scaled to the wire's height; at the locomotive's rear [W2], over z -6. */
  function pantograph() {
    const s = sheet(), bar = (a, b, r, colour) => { // a square bar between two points of the x = const plane
      const dy = b[1] - a[1], dz = b[2] - a[2], l = Math.hypot(dy, dz), ny = -dz / l * r, nz = dy / l * r;
      const p = (q, sx, k) => [q[0] + sx * r, q[1] + k * ny, q[2] + k * nz];
      s.quad(p(a, 1, -1), p(a, 1, 1), p(b, 1, 1), p(b, 1, -1), colour); s.quad(p(a, -1, 1), p(a, -1, -1), p(b, -1, -1), p(b, -1, 1), colour);
      s.quad(p(a, -1, 1), p(b, -1, 1), p(b, 1, 1), p(a, 1, 1), colour); s.quad(p(a, 1, -1), p(b, 1, -1), p(b, -1, -1), p(a, -1, -1), colour);
    };
    bar([0, 0, -5.1], [0, 0.48, -6.5], 0.05, C.arm); for (const x of [-0.12, 0.12]) bar([x * 0.4, 0.48, -6.5], [x, 0.97, -5.55], 0.03, C.arm);
    for (const z of [-5.44, -5.72]) s.box(-0.85, 0.85, 0.96, 1, z - 0.04, z + 0.04, C.dark);
    return s.geometry();
  }

  /** Plain track along polylines of rail-top points: a ballast bed with sloped shoulders and two rails. */
  function track(lines) {
    const s = sheet(), G = 0.7535;
    for (const line of lines) {
      const at = (i, x, y) => { // a point `x` to the side and `y` over the rail top
        const a = line[Math.max(0, i - 1)], b = line[Math.min(line.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[2] - a[2]);
        return [line[i][0] + (b[2] - a[2]) / l * x, line[i][1] + y, line[i][2] - (b[0] - a[0]) / l * x];
      };
      const strip = (x0, y0, x1, y1, colour) => { for (let i = 1; i < line.length; i++) s.quad(at(i, x0, y0), at(i, x1, y1), at(i - 1, x1, y1), at(i - 1, x0, y0), colour); };
      strip(-3.2, -1.4, -1.6, -0.2, C.ballast); strip(-1.6, -0.2, 1.6, -0.2, C.ballast); strip(1.6, -0.2, 3.2, -1.4, C.ballast);
      for (const m of [-G, G]) { strip(m - 0.037, -0.2, m - 0.036, 0, C.rust); strip(m - 0.036, 0, m + 0.036, 0, C.steel); strip(m + 0.036, 0, m + 0.037, -0.2, C.rust); }
    }
    return s.geometry();
  }

  return { track, parts: { loco, coach: () => coach(false), cab: () => coach(true), bogie, leaf, pantograph } };
}
