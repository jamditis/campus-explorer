// The train ride that a visitor sees while a place loads: a small scene of its own, drawn without the campus. An NJ Transit
// train (train-model.js) stands at the origin with its front toward +z, and the land, one strip of PERIOD metres laid end to
// end, runs past it. So the ride has no end and no seam. It runs in a worker (OffscreenCanvas) or on the page's thread: no
// document, no window, no import of three. The land, the houses and the inside of the car are made up (UNVERIFIED): no real place.
import { buildTrainModel, LAMPS, LEAVES } from './train-model.js';
import { paintTrain, SHEET, NUMBERS, NUMBER_STEP } from './train-paint.js';

export const PERIOD = 240, COPIES = [-2, -1, 0, 1, 2]; // metres; the view reaches about 450 m back and 330 m ahead
export const SPEED = 21, VIEW_S = 5, ARRIVE_S = 2.2; // m/s, and seconds
const BRAKE_S = 1.1, LIGHT = [0.1, 0.95], CLEAR = [0.95, 1.25], OPEN = [1.1, 1.85], WALK = [1.3, 2.2]; // the arrival: the train brakes, the land goes to plain light, the light goes clear, the doors open, the eye goes out
/** The way out of a real place, in seconds: the eye goes in at the doors, they close, the place goes behind plain light, the train pulls out, and the land passes the windows until LEAVE_S, so that a short ride stays inside. From 4.2 s on it can brake. */
export const LEAVE_S = 7; const BACK_IN = [0, 1.1], SHUT = [0.7, 1.5], HIDE = [1.5, 1.85], DIM = [1.85, 2.9], PULL = [1.6, 2.6]; // PULL: when it begins to roll, and for how long it gets faster
const LOCO_M = 21.8, COACH_M = 25.91, COACHES = 4; // lengths over the couplers, and the cars behind the locomotive (the last has a cab)
const TRACK = 4.1; // the second track's middle
const SEA = -0.9; // the ground beside the railway, under the top of the rails

const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const seeded = n => () => { n = (n + 0x6d2b79f5) | 0; let t = Math.imul(n ^ (n >>> 15), 1 | n); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** The land's height at x metres beside the train and z along the strip: the same at z and z + PERIOD. */
export function landAt(x, z) {
  const a = Math.abs(x - TRACK / 2), w = z / PERIOD * Math.PI * 2, side = x < 0 ? 1.7 : 4.2;
  if (a < 4.6) return -0.2;
  const hills = Math.sin(w + side) * 0.9 + Math.sin(w * 2 + side * 3) * 0.6 + Math.sin(w * 3 + x * 0.05) * 0.35;
  const flat = x < 0 ? smooth(44, 90, -x) : smooth(9, 40, x); // the street beside the railway is level
  return mix(-0.2, SEA, smooth(4.6, 7, a)) + flat * hills + smooth(55, 230, a) * (24 + 9 * Math.sin(w + side * 2) + 5 * Math.sin(w * 2 + side));
}

/** How far the train has gone, in metres, `ms` after the start; while it brakes from `from` (ms) on, it comes to a stand. */
export function gone(ms, from = Infinity) {
  const s = Math.min(ms, from) / 1000 * SPEED, t = Math.min(1, Math.max(0, (ms - from) / 1000 / BRAKE_S));
  return s + SPEED * BRAKE_S * (t - t * t * t + t * t * t * t / 2); // the speed falls as 1 - 3t^2 + 2t^3
}

/** The ride `ms` after a train began to stand at a real place with open doors: [0 to 1 of the plain light, how clear it is, the doors, how far out the eye is], and the metres gone. */
export function departure(ms) {
  const t = ms / 1000, left = ([a, b]) => 1 - smooth(a, b, t), u = Math.min(1, Math.max(0, (t - PULL[0]) / PULL[1]));
  return { bright: left(DIM), clear: left(HIDE), open: left(SHUT), walk: left(BACK_IN), metres: u < 1 ? SPEED * PULL[1] * (u * u * u - u * u * u * u / 2) : SPEED * (t - LAG) };
}
const LAG = PULL[0] + PULL[1] / 2; // the seconds that the start costs

const PALETTE = {
  day: { top: '#3f78b8', low: '#cfdde4', sun: '#ffe3bd', sunAt: [-0.62, 0.46, 0.5], sunI: 3.1, sky: '#b9d0e6', ground: '#8a8069', hemi: 2.1, light: [3, 2.9, 2.7], grey: ['#7f868d', '#b4babf', '#c3c8cc'], haze: '#b3c6d6', night: 0, tree: '#ffffff' },
  dark: { top: '#0b1530', low: '#3f4460', sun: '#9fb6e8', sunAt: [-0.5, 0.6, 0.4], sunI: 0.9, sky: '#5468a0', ground: '#2c2a33', hemi: 1.5, light: [0.17, 0.115, 0.065], grey: ['#1a1d27', '#343847', '#4c5468'], haze: '#2a3049', night: 1, tree: '#434c66' },
};
const SEASON = {
  winter: { grass: '#7c7651', wood: '#6b5f4b', leaves: null },
  summer: { grass: '#62803a', wood: '#466330', leaves: ['#2c481d', '#41652b', '#5c7f3a'], tones: 0.16 },
  autumn: { grass: '#7d7a40', wood: '#8a5a30', leaves: ['#8a4320', '#b8672a', '#d29a44'], tones: 0.55 },
};

/** A mesh in the making: flat faces with a colour and `fin` = [light of its own, 1: grass and gravel, 2: the track's bed, 3: inside the car]. */
function builder(THREE) {
  const pos = [], nor = [], col = [], fin = [], c = new THREE.Color(), u = new THREE.Vector3(), v = new THREE.Vector3();
  const quad = (a, b, d, e, colour, glow = 0, kind = 0) => { // counter-clockwise seen from outside
    u.set(d[0] - a[0], d[1] - a[1], d[2] - a[2]); v.set(e[0] - b[0], e[1] - b[1], e[2] - b[2]); u.cross(v).normalize(); c.set(colour);
    for (const p of [a, b, d, a, d, e]) { pos.push(...p); nor.push(u.x, u.y, u.z); col.push(c.r, c.g, c.b); fin.push(glow, kind); }
  };
  const box = (x0, x1, y0, y1, z0, z1, colour, glow = 0, kind = 0) => {
    quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], colour, glow, kind); quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], colour, glow, kind);
    quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], colour, glow, kind); quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], colour, glow, kind);
    quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], colour, glow, kind); quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], colour, glow, kind);
  };
  /** A thin bar between two points, seen from every side. */
  const bar = (a, b, r, colour) => {
    for (const [dx, dy] of [[r, 0], [0, r]]) for (const m of [1, -1]) quad([a[0] - dx * m, a[1] - dy * m, a[2]], [a[0] + dx * m, a[1] + dy * m, a[2]], [b[0] + dx * m, b[1] + dy * m, b[2]], [b[0] - dx * m, b[1] - dy * m, b[2]], colour);
  };
  const geometry = () => {
    const g = new THREE.BufferGeometry();
    for (const [name, list, n] of [['position', pos, 3], ['normal', nor, 3], ['color', col, 3], ['fin', fin, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
    return g;
  };
  return { pos, nor, col, fin, quad, box, bar, geometry };
}

/** The ground of one strip, with the grade's shape in its normals. */
function ground(THREE, season) {
  const s = builder(THREE), half = [2.3, 4.6, 7, 10, 15, 22, 32, 46, 64, 90, 125, 170, 230, 300], xs = [...half.map(v => TRACK / 2 - v).reverse(), TRACK / 2, ...half.map(v => TRACK / 2 + v)], STEP = 8;
  const grass = new THREE.Color(season.grass), wood = new THREE.Color(season.wood), stone = new THREE.Color('#8c857a'), c = new THREE.Color(), n = new THREE.Vector3();
  const put = (x, z) => {
    const y = landAt(x, z), a = Math.abs(x - TRACK / 2), bed = a < 4.7;
    n.set(landAt(x - 1, z) - landAt(x + 1, z), 2, landAt(x, z - 1) - landAt(x, z + 1)).normalize(); if (bed) n.set(0, 1, 0);
    c.copy(bed ? stone : grass).lerp(wood, bed ? 0 : smooth(60, 140, a));
    s.pos.push(x, y, z); s.nor.push(n.x, n.y, n.z); s.col.push(c.r, c.g, c.b); s.fin.push(0, bed ? 2 : 1);
  };
  for (let z = 0; z < PERIOD; z += STEP) for (let i = 1; i < xs.length; i++) {
    const [x0, x1, z0, z1] = [xs[i - 1], xs[i], z, z + STEP];
    for (const [x, q] of [[x0, z0], [x0, z1], [x1, z1], [x0, z0], [x1, z1], [x1, z0]]) put(x, q);
  }
  return s;
}

const HOUSES = ['#c9c2b2', '#a9b3b5', '#b8a68c', '#8f9a86', '#d6d0c4', '#9a7e6b', '#b9bfc6'], ROOFS = ['#4b4744', '#5d4d43', '#43484e'];
/** What stands on the strip: rails, wires and their poles, a street with its lamps, and made-up houses along it. */
function things(THREE, s, random) {
  for (const t of [0, TRACK]) for (const m of [-0.7535, 0.7535]) {
    const x = t + m; s.quad([x - 0.036, 0, 0], [x - 0.036, 0, PERIOD], [x + 0.036, 0, PERIOD], [x + 0.036, 0, 0], '#a9aaa8');
    s.quad([x - 0.037, -0.2, 0], [x - 0.037, -0.2, PERIOD], [x - 0.037, 0, PERIOD], [x - 0.037, 0, 0], '#5f4a3c'); s.quad([x + 0.037, -0.2, PERIOD], [x + 0.037, -0.2, 0], [x + 0.037, 0, 0], [x + 0.037, 0, PERIOD], '#5f4a3c');
  }
  const SPAN = 40, left = -3.6, right = TRACK + 3.6, steel = '#5b5f5c';
  for (let z = 0; z < PERIOD; z += SPAN) {
    for (const x of [left, right]) s.box(x - 0.14, x + 0.14, SEA - 0.3, 8.3, z - 0.14, z + 0.14, steel);
    s.box(left, right, 7.3, 7.55, z - 0.1, z + 0.1, steel); s.box(left, right, 6.55, 6.63, z - 0.05, z + 0.05, steel);
    for (const x of [0, TRACK]) {
      s.box(x - 0.03, x + 0.03, 5.62, 7.3, z - 0.03, z + 0.03, '#3d3f3e');
      const sag = q => 7.1 - 1.0 * (1 - (2 * q - 1) ** 2), N = 8;
      for (let i = 0; i < N; i++) { const a = i / N, b = (i + 1) / N; s.bar([x, sag(a), z + a * SPAN], [x, sag(b), z + b * SPAN], 0.018, '#2c2e2e'); if (i) s.box(x - 0.008, x + 0.008, 5.56, sag(a), z + a * SPAN - 0.008, z + a * SPAN + 0.008, '#2c2e2e'); }
      s.bar([x, 5.56, z], [x, 5.56, z + SPAN], 0.018, '#2c2e2e');
    }
  }
  const road = SEA + 0.04, flat = (x0, x1, y, colour, glow = 0) => s.quad([x0, y, 0], [x0, y, PERIOD], [x1, y, PERIOD], [x1, y, 0], colour, glow);
  flat(-25, -17, road, '#55565a'); flat(-27.4, -25.6, road + 0.1, '#aaa69c'); flat(-25.6, -25, road + 0.1, '#9a978f'); flat(-21.16, -21.06, road + 0.02, '#c9a63f'); flat(-20.94, -20.84, road + 0.02, '#c9a63f');
  for (let z = 20; z < PERIOD; z += 40) { s.box(-16.4, -16.24, SEA, 6.6, z - 0.08, z + 0.08, '#3a3d3f'); s.box(-18.2, -16.3, 6.5, 6.6, z - 0.05, z + 0.05, '#3a3d3f'); s.box(-18.5, -17.7, 6.38, 6.5, z - 0.14, z + 0.14, '#ffe2b0', 1); }
  for (let i = 0, z = 9; z < PERIOD - 8; i++, z += 20) {
    if (i % 6 === 4) continue; // a gap where the eye goes through
    const w = 4 + random() * 1.3, x1 = -34 - random() * 2, x0 = x1 - 9 - random() * 3, h = 5.4 + random() * 1.2, y = SEA, wall = HOUSES[Math.floor(random() * HOUSES.length)], roof = ROOFS[i % 3], top = y + h, peak = top + 3 + random();
    s.box(x0, x1, y - 0.5, top, z - w, z + w, wall);
    if (i % 2) { // the ridge along the street
      const xm = (x0 + x1) / 2; s.quad([x1 + 0.5, top - 0.2, z + w + 0.4], [x1 + 0.5, top - 0.2, z - w - 0.4], [xm, peak, z - w - 0.4], [xm, peak, z + w + 0.4], roof); s.quad([x0 - 0.5, top - 0.2, z - w - 0.4], [x0 - 0.5, top - 0.2, z + w + 0.4], [xm, peak, z + w + 0.4], [xm, peak, z - w - 0.4], roof);
      for (const m of [-1, 1]) { const p = [[x0, top, z + m * w], [x1, top, z + m * w], [xm, peak - 0.2, z + m * w]]; s.quad(...(m > 0 ? [p[0], p[1], p[2], p[2]] : [p[1], p[0], p[2], p[2]]), wall); }
    } else { // the gable to the street
      s.quad([x0 - 0.3, top - 0.2, z + w + 0.5], [x1 + 0.5, top - 0.2, z + w + 0.5], [x1 + 0.5, peak, z], [x0 - 0.3, peak, z], roof); s.quad([x1 + 0.5, top - 0.2, z - w - 0.5], [x0 - 0.3, top - 0.2, z - w - 0.5], [x0 - 0.3, peak, z], [x1 + 0.5, peak, z], roof);
      s.quad([x1, top, z + w], [x1, top, z - w], [x1, peak - 0.15, z], [x1, peak - 0.15, z], wall); s.box(x1, x1 + 0.03, top + 0.5, top + 1.5, z - 0.45, z + 0.45, '#ffcf8a', random() > 0.5 ? 1 : 0.05);
    }
    s.box(x1, x1 + 1.8, y, y + 0.5, z - w * 0.9, z + w * 0.9, '#8d8880'); s.box(x1, x1 + 2, y + 2.75, y + 2.95, z - w * 0.92, z + w * 0.92, roof); // the porch
    for (const m of [-0.88, -0.3, 0.3, 0.88]) s.box(x1 + 1.65, x1 + 1.78, y + 0.5, y + 2.75, z + m * w - 0.07, z + m * w + 0.07, '#dedbd2');
    for (const [level, at] of [[1.0, [-0.62, 0.62]], [3.6, [-0.62, 0, 0.62]]]) for (const m of at) {
      const a = z + m * w, lit = random() > 0.42; s.box(x1, x1 + 0.05, y + level - 0.08, y + level + 1.48, a - 0.53, a + 0.53, '#e4e1d8'); s.box(x1 + 0.04, x1 + 0.07, y + level, y + level + 1.4, a - 0.45, a + 0.45, lit ? '#ffcb85' : '#3d4852', lit ? 1 : 0.03);
    }
    s.box(x1, x1 + 0.06, y + 0.5, y + 2.55, z - 0.48, z + 0.48, i % 3 ? '#6d2b2b' : '#2f4a45');
    if (i % 2) { const cz = z + w + 2.6; s.box(-33, -28.6, y + 0.35, y + 0.95, cz - 0.85, cz + 0.85, ['#7d8a96', '#8c3a34', '#d3d3cf'][i % 3]); s.box(-32.2, -29.6, y + 0.95, y + 1.45, cz - 0.72, cz + 0.72, '#22272b'); } // a car on the drive
  }
}

/** Four trees side by side on a clear sheet, 256 x 512 each: three broad ones and a conifer. */
function paintTrees(g, season, random) {
  const bark = ['#4d4238', '#5a4f45', '#453b33'];
  const limb = (x, y, way, length, width, depth, lines, tips) => {
    const angle = Math.min(-0.42, Math.max(0.42 - Math.PI, way)), x1 = x + Math.cos(angle) * length, y1 = y + Math.sin(angle) * length; lines.push([x, y, (x + x1) / 2 + (random() - 0.5) * length * 0.2, (y + y1) / 2, x1, y1, width]);
    if (depth <= 3) tips.push([x1, y1]);
    if (depth === 0) return;
    const n = depth > 4 ? 3 : 2 + (random() > 0.55); for (let i = 0; i < n; i++) limb(x1, y1, angle + (i - (n - 1) / 2) * (0.46 + random() * 0.22) + (random() - 0.5) * 0.3 - Math.cos(angle) * 0.1, length * (0.7 + random() * 0.14), width * 0.62, depth - 1, lines, tips);
  };
  for (let k = 0; k < 3; k++) {
    const tips = [], lines = []; limb(0, 0, -Math.PI / 2, 84 + k * 12, 15, 7, lines, tips);
    const wide = Math.max(...tips.map(t => Math.abs(t[0]))), high = Math.max(...tips.map(t => -t[1])), room = season.leaves ? 18 : 4, fx = Math.min(1, (126 - room) / wide), fy = Math.min(1, (508 - room) / high), X = x => k * 256 + 128 + x * fx, Y = y => 512 + y * fy; // the whole tree in its cell
    g.strokeStyle = bark[k]; g.lineCap = 'round';
    for (const [x0, y0, xm, ym, x1, y1, w] of lines) { g.lineWidth = Math.max(0.9, w * fx); g.beginPath(); g.moveTo(X(x0), Y(y0)); g.quadraticCurveTo(X(xm), Y(ym), X(x1), Y(y1)); g.stroke(); }
    if (season.leaves) for (const row of [0, 1, 2]) for (const [tx, ty] of tips) { // from the shade below and behind to the light above
      if (random() < 0.25) continue;
      const q = 5 + random() * 8 - row, px = X(tx) + (random() - 0.5) * 20, py = Y(ty) + 8 - row * 5 + (random() - 0.5) * 14; g.fillStyle = season.leaves[row]; g.beginPath(); g.ellipse(Math.min(k * 256 + 240, Math.max(k * 256 + 16, px)), Math.max(14, py), q, q * 0.72, random() * 3, 0, 7); g.fill();
    }
  }
  const x = 3 * 256 + 128; g.fillStyle = '#4a3d31'; g.fillRect(x - 5, 440, 10, 72);
  for (let y = 24; y < 470; y += 5) { const w = (y - 14) * 0.2 * (0.8 + random() * 0.45); for (let i = 0; i < 9; i++) { const a = (random() * 2 - 1) * w; g.strokeStyle = ['#2c4231', '#37513a', '#223527'][Math.floor(random() * 3)]; g.lineWidth = 3.4; g.beginPath(); g.moveTo(x + a * 0.5, y); g.lineTo(x + a, y + 9 + Math.abs(a) * 0.22); g.stroke(); } }
}
/** Trees of one strip, each two sheets that cross, with the day's light in their colour. */
function trees(THREE, random, tint, tones = 0) {
  const pos = [], uv = [], col = [], c = new THREE.Color(), base = new THREE.Color(tint);
  const tree = (x, z, h, kind) => {
    const y = landAt(x, z) - 0.25, w = h * (kind === 3 ? 0.42 : 0.56) / 2, turn = random() * Math.PI, u0 = kind / 4, u1 = u0 + 0.25, bright = 0.72 + random() * 0.4, red = 1 + (random() - 0.4) * tones, green = 1 + (random() - 0.5) * tones;
    for (const a of [turn, turn + Math.PI / 2]) { const dx = Math.cos(a) * w, dz = Math.sin(a) * w; for (const [m, v] of [[-1, 0], [1, 0], [1, 1], [-1, 0], [1, 1], [-1, 1]]) { pos.push(x + dx * m, y + v * h, z + dz * m); uv.push(m < 0 ? u0 : u1, v); c.copy(base).multiplyScalar(bright * (0.62 + 0.38 * v)); col.push(c.r * red, c.g * green, c.b); } }
  };
  const kind = () => (random() < 0.14 ? 3 : Math.floor(random() * 3)), row = (n, x0, x1, h0, h1) => { for (let i = 0; i < n; i++) tree(mix(x0, x1, random()), (i + random()) / n * PERIOD, mix(h0, h1, random()), kind()); };
  row(34, 13, 20, 7, 12); row(60, 20, 42, 10, 17); row(70, 42, 80, 12, 18); row(80, 80, 150, 12, 19); row(70, 150, 260, 14, 22); // the wood
  row(12, -29.5, -28.6, 6.5, 9); row(30, -62, -50, 9, 16); row(55, -95, -62, 10, 18); row(80, -160, -95, 12, 19); row(70, -270, -160, 14, 22); // the street and the hill behind it
  const g = new THREE.BufferGeometry(); for (const [name, list, n] of [['position', pos, 3], ['uv', uv, 2], ['color', col, 3]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
  return g;
}

const DOOR = { half: 0.72, low: 1.295, top: 3.2, wall: -1.45 }; // the doors of the car's inside, in metres (UNVERIFIED)
/** The inside of a car at its doors: the wall with the doorway and a window on each side, floor, ceiling and grab poles. */
function inside(THREE) {
  const s = builder(THREE), { half, low, top, wall: x } = DOOR, E = 3, ceil = 3.5, steel = '#b3b4b0', cream = '#d9d0bd', lap = 0.004;
  const panel = (z0, z1, y0, y1, colour) => s.box(x - 0.14, x, y0 - lap, y1 + lap, z0 - lap, z1 + lap, colour, 0, 3), part = (...a) => s.box(...a, 0, 3);
  for (const m of [-1, 1]) {
    const span = (a, b) => (m > 0 ? [a, b] : [-b, -a]);
    panel(...span(half, 1.64), low, ceil, cream); panel(...span(2.66, E), low, ceil, cream); panel(...span(1.64, 2.66), low, 2.2, cream); panel(...span(1.64, 2.66), 3.15, ceil, cream);
    part(x, x + 0.03, 2.14, 2.2, ...span(1.58, 2.72), steel); part(x, x + 0.03, 3.15, 3.21, ...span(1.58, 2.72), steel); part(x, x + 0.03, 2.2, 3.15, ...span(1.58, 1.64), steel); part(x, x + 0.03, 2.2, 3.15, ...span(2.66, 2.72), steel); // the window's frame
    part(x, x + 0.04, low, top + 0.07, ...span(half, half + 0.08), steel); part(x, x + 0.012, low, low + 0.3, ...span(half + 0.08, E), steel); // the doorway's post and the kick plate
    part(x + 0.05, x + 0.08, 2.0, 2.95, ...span(0.95, 0.98), '#d9a92c'); part(x, x + 0.08, 2.0, 2.03, ...span(0.95, 0.98), '#d9a92c'); part(x, x + 0.08, 2.92, 2.95, ...span(0.95, 0.98), '#d9a92c'); // a grab bar
    part(x, x + 0.012, 2.35, 2.78, ...span(1.14, 1.44), '#3458a6'); part(x + 0.012, x + 0.016, 2.39, 2.6, ...span(1.17, 1.41), '#e9e5da'); // a notice
    part(x + 0.06, x + 0.5, 1.68, 1.78, ...span(1.66, E), '#33457c'); part(x + 0.02, x + 0.13, 1.78, 2.12, ...span(1.66, E), '#3b5194'); part(x + 0.1, x + 0.44, low, 1.68, ...span(1.7, 1.78), steel); part(x + 0.02, x + 0.5, low, 2.02, ...span(1.6, 1.64), cream); // a bench and the screen beside it
  }
  panel(-half, half, top, ceil, cream); part(x, x + 0.04, top, top + 0.07, -half, half, steel); part(x, x + 0.03, top + 0.11, top + 0.22, -0.36, 0.36, '#17181a'); s.box(x + 0.03, x + 0.034, top + 0.14, top + 0.19, -0.31, 0.31, '#ff7a2e', 0.55); // a lit strip over the doors
  const flat = (x0, x1, y, z0, z1, colour) => s.quad([x0, y, z0], [x0, y, z1], [x1, y, z1], [x1, y, z0], colour, 0, 3);
  flat(x, 1.5, low, -E, E, '#565a61'); flat(x, x + 0.16, low + 0.004, -half, half, '#d9b32a');
  s.quad([1.5, ceil, -E], [1.5, ceil, E], [x, ceil, E], [x, ceil, -E], '#e4dfd2', 0, 3); for (const m of [-1, 1]) s.box(-0.55, -0.25, ceil - 0.04, ceil - 0.01, m * 1.5 - 1.25, m * 1.5 + 1.25, '#fff3dc', 1);
  for (const m of [-1, 1]) for (let i = 0; i < 10; i++) { const a = i / 10 * 6.2832, b = (i + 1) / 10 * 6.2832, r = 0.018, px = -0.92, pz = m * 1.02; s.quad([px + Math.cos(b) * r, low, pz + Math.sin(b) * r], [px + Math.cos(a) * r, low, pz + Math.sin(a) * r], [px + Math.cos(a) * r, ceil, pz + Math.sin(a) * r], [px + Math.cos(b) * r, ceil, pz + Math.sin(b) * r], '#dfae2e', 0, 3); }
  return s.geometry();
}
/** One door leaf, its middle at z 0. It is the same from both sides, so a half turn makes the other. */
function leaf(THREE) {
  const s = builder(THREE), w = DOOR.half / 2, { low, top } = DOOR, metal = '#b9bab6', y0 = 2.0, y1 = 3.0, g = 0.13;
  for (const [a, b, c, d] of [[low, y0, -w, w], [y1, top, -w, w], [y0, y1, -w, -w + g], [y0, y1, w - g, w]]) s.box(-0.02, 0.02, a, b, c, d, metal, 0, 3);
  for (const [a, b, c, d] of [[y0, y0 + 0.025, -w + g, w - g], [y1 - 0.025, y1, -w + g, w - g], [y0, y1, -w + g, -w + g + 0.02], [y0, y1, w - g - 0.02, w - g], [low, top, -w, -w + 0.018], [low, top, w - 0.018, w]]) s.box(-0.026, 0.026, a, b, c, d, '#1d1e20', 0, 3);
  return s.geometry();
}

// The views, in order; `s` is the seconds since the view began. `fov` is the height of the picture in degrees, and a narrow
// screen opens it until `wide` degrees fit across; `tall` is the view for a picture that is higher than wide.
const VIEWS = [
  { fov: 34, wide: 30, at: s => [-9.5 - s * 0.35, 1.5 + s * 0.12, 31 - s * 0.7], to: s => [-0.6, 2.5, 4 - s * 0.5],
    tall: { wide: 27, at: s => [-5.4 - s * 0.16, 1.6 + s * 0.08, 27 - s * 0.6], to: s => [-0.5, 2.9 + s * 0.03, 8 - s * 0.3] } }, // the front, from beside the track
  { fov: 40, wide: 36, at: s => [-38 + s * 1.3, 17 + s * 0.35, -96 + s * 2.2], to: s => [4, 1, -22 + s * 1.6] }, // from over the houses, along the train
  { fov: 46, wide: 34, at: s => [-4.6, 2.1 + s * 0.05, -14 - s * 1.5], to: s => [-0.9, 2.5, -2 - s * 1.5] }, // close along the side
  { fov: 58, wide: 42, inside: true, at: s => [1.0, 2.86 + Math.sin(s * 9.1) * 0.0025 + Math.sin(s * 3.7) * 0.004, 0.3], to: s => [DOOR.wall, 2.5 + Math.sin(s * 2.9) * 0.006, 0.02 + Math.sin(s * 1.3) * 0.02] }, // inside at the doors
];
export const INSIDE = VIEWS.findIndex(v => v.inside);
/** The view at `ms`, and how long it has run in seconds. */
export const viewAt = ms => { const s = Math.max(0, ms) / 1000; return [Math.floor(s / VIEW_S) % VIEWS.length, s % VIEW_S]; };

const NOISE = /* glsl */`
float rlHash( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float rlNoise( vec2 p, float wrap ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); float a = mod( i.y, wrap ), b = mod( i.y + 1.0, wrap );
  return mix( mix( rlHash( vec2( i.x, a ) ), rlHash( vec2( i.x + 1.0, a ) ), f.x ), mix( rlHash( vec2( i.x, b ) ), rlHash( vec2( i.x + 1.0, b ) ), f.x ), f.y ); }`;
/** The haze before the change to screen colours, so that far things take the colour of the sky behind them. `haze`: its colour, linear (three.js gives its own fog colour for the screen). */
const hazeFirst = (sh, haze) => { sh.uniforms.rlHaze = haze; sh.fragmentShader = sh.fragmentShader.replace('#include <fog_fragment>', '').replace('#include <tonemapping_fragment>', '#ifdef USE_FOG\ngl_FragColor.rgb = mix( gl_FragColor.rgb, rlHaze, smoothstep( fogNear, fogFar, vFogDepth ) );\n#endif\n#include <tonemapping_fragment>').replace('#include <common>', '#include <common>\nuniform vec3 rlHaze;'); };

/**
 * The ride on a canvas of its own. Resolves when everything is on the graphics chip and each view was drawn once.
 * `light`: { dark, trees: 'summer' | 'autumn' | 'winter', cloud: 0 (a clear sky, the default) to 1 (overcast) }; `calm`: one still picture.
 */
export async function createRideLoop({ THREE, canvas, width, height, dpr = 1, light = {}, calm = false }) {
  const P = PALETTE[light.dark ? 'dark' : 'day'], share = cloud => Math.min(1, Math.max(0, cloud ?? 0)), under = (colour, cloudy) => new THREE.Color(colour).lerp(new THREE.Color(cloudy), grey * 0.85), season = SEASON[light.trees] ?? SEASON.winter, random = seeded(20270102);
  let grey = share(light.cloud), grown = grey; // grown: the cloud that the sky goes to (relight)
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 0.1, 1600), haze = under(P.haze, P.grey[1]), sunAt = new THREE.Vector3(...P.sunAt).normalize();
  const FAR = { near: 70, far: 460 }; scene.fog = new THREE.Fog(haze.clone(), FAR.near, FAR.far);
  const hemi = new THREE.HemisphereLight(under(P.sky, P.grey[2]), P.ground, P.hemi * (1 + 0.2 * grey)), sun = new THREE.DirectionalLight(P.sun, P.sunI * (1 - 0.85 * grey)); scene.add(hemi); sun.position.copy(sunAt); scene.add(sun);
  const mist = { value: haze.clone() }, night = { value: P.night }, white = { value: 0 }, beam = { value: 0 }, sky = { clear: { value: 0 }, plain: { value: new THREE.Color(...P.light) }, top: { value: under(P.top, P.grey[0]) }, low: { value: under(P.low, P.grey[1]) }, grey: { value: grey }, sunAt: { value: sunAt }, sunCol: { value: new THREE.Color(P.sun) }, night, white };

  function cloudy(to) {
    grey = sky.grey.value = to; haze.copy(under(P.haze, P.grey[1])); scene.fog.color.copy(haze); hemi.color.copy(under(P.sky, P.grey[2])); hemi.intensity = P.hemi * (1 + 0.2 * grey);
    sun.intensity = P.sunI * (1 - 0.85 * grey); sky.top.value.copy(under(P.top, P.grey[0])); sky.low.value.copy(under(P.low, P.grey[1]));
  }

  /** A drawn sheet as a texture. */
  const sheet = (w, h, draw, options = {}) => {
    const c = typeof OffscreenCanvas === 'undefined' ? canvas.ownerDocument.createElement('canvas') : new OffscreenCanvas(w, h); c.width = w; c.height = h;
    draw(c.getContext('2d', { willReadFrequently: true })); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return Object.assign(t, options);
  };
  const add = (mesh, name) => { mesh.name = name; mesh.frustumCulled = false; scene.add(mesh); return mesh; };
  const instanced = (geometry, material, n, name) => add(new THREE.InstancedMesh(geometry, material, n), name);

  // ---- the sky ----
  const dome = add(new THREE.Mesh(new THREE.SphereGeometry(1000, 24, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: sky,
    vertexShader: 'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
    fragmentShader: `uniform vec3 top, low, sunAt, sunCol, plain; uniform float night, white, clear, grey; varying vec3 vDir; ${NOISE}
      float fbm( vec2 p ) { return rlNoise( p, 4096.0 ) * 0.55 + rlNoise( p * 2.3, 4096.0 ) * 0.28 + rlNoise( p * 5.1, 4096.0 ) * 0.17; }
      void main() {
        vec3 d = normalize( vDir ); float h = max( d.y, 0.0 ), s = max( dot( d, sunAt ), 0.0 );
        vec3 c = mix( low, top, 1.0 - exp( -h * 3.2 ) );
        c += sunCol * ( pow( s, 6.0 ) * 0.16 + pow( s, 900.0 ) * 2.5 ) * ( 1.0 - night * 0.8 ) * ( 1.0 - grey );
        c += vec3( 0.34, 0.17, 0.08 ) * night * ( 1.0 - grey * 0.6 ) * exp( -h * 11.0 ) * 0.5;
        vec2 q = d.xz / ( h + 0.16 ) * 1.5 + 40.0; float cloud = smoothstep( 0.5 - 0.22 * grey, 0.82, fbm( q + vec2( fbm( q * 0.7 ), 0.0 ) ) ) * smoothstep( 0.02, 0.22, h );
        c = mix( c, mix( mix( vec3( 0.95, 0.93, 0.9 ) + sunCol * pow( s, 3.0 ) * 0.3, top * 0.72, grey ), low * 0.55, night ), cloud * 0.62 );
        if ( night > 0.0 ) { // stars: at most one in a cell, at its own place in it and of its own brightness, fewer near the horizon
          vec2 p = d.xz / ( 1.0 + h ) * 38.0, cell = floor( p ), spot = 0.15 + 0.7 * vec2( rlHash( cell + 3.1 ), rlHash( cell + 17.7 ) ); float wide = max( 0.02, length( fwidth( d.xz / ( 1.0 + h ) ) ) * 38.0 * 0.75 ), lit = rlHash( cell + 41.3 );
          float here = step( rlHash( cell ), 0.5 * smoothstep( 0.06, 0.55, h ) ) * ( 1.0 - smoothstep( wide * 0.4, wide, length( p - cell - spot ) ) );
          c += night * here * mix( 0.12, 1.1, lit * lit * lit ) * mix( vec3( 1.0, 0.9, 0.78 ), vec3( 0.8, 0.9, 1.0 ), rlHash( cell + 9.4 ) ) * ( 1.0 - cloud ) * ( 1.0 - grey );
        }
        gl_FragColor = vec4( mix( c, plain, white ), 1.0 );
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor *= 1.0 - clear; // the canvas lets the page behind it through
      }`,
  })), 'sky'); dome.renderOrder = -1;

  // ---- the land: one material for all of it and for the inside of the car ----
  const train = { front: LOCO_M / 2, back: -LOCO_M / 2 - COACHES * COACH_M }, slope = sunAt.x / sunAt.y; // the shadow falls away from the sun
  const plain = new THREE.MeshLambertMaterial({ vertexColors: true });
  plain.onBeforeCompile = sh => {
    hazeFirst(sh, mist); sh.uniforms.rlNight = night; sh.uniforms.rlWhite = beam; sh.uniforms.rlGrey = sky.grey;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 fin; varying vec2 vFin; varying vec3 vOwn, vOn;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvFin = fin; vOwn = position; vOn = ( modelMatrix * instanceMatrix * vec4( position, 1.0 ) ).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform float rlNight, rlWhite, rlGrey; varying vec2 vFin; varying vec3 vOwn, vOn; ${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float rlNear = 1.0 - smoothstep( 25.0, 120.0, length( vViewPosition ) );
        if ( vFin.y > 0.5 && vFin.y < 2.5 ) {
          float big = rlNoise( vOwn.xz * 0.125, ${PERIOD / 8}.0 ), fine = rlNoise( vOwn.xz * 3.0, ${PERIOD * 3}.0 ), mid = rlNoise( vOwn.xz, ${PERIOD}.0 );
          diffuseColor.rgb *= 0.74 + 0.3 * big + 0.22 * mid + ( fine - 0.5 ) * 0.5 * rlNear + ( rlNoise( vOwn.xz * 15.0, ${PERIOD * 15}.0 ) - 0.5 ) * 0.55 * ( 1.0 - smoothstep( 4.0, 22.0, length( vViewPosition ) ) );
        }
        if ( vFin.y > 1.5 && vFin.y < 2.5 ) { // sleepers, softer with the distance
          float off = min( abs( vOwn.x ), abs( vOwn.x - ${TRACK.toFixed(2)} ) ), tie = smoothstep( 0.0, 0.06, 0.13 - abs( fract( vOwn.z / 0.6 ) - 0.5 ) * 0.6 );
          diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.13, 0.1, 0.08 ), step( off, 1.3 ) * mix( 0.3, tie * 0.8, rlNear ) );
        }`)
      // the train's shadow on what lies under it and beside it, worked out from the train's box
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        float rlUnder = ( 1.0 - smoothstep( 1.2, 2.2, abs( vOn.x ) ) ), rlAlong = smoothstep( ${(train.back - 0.6).toFixed(2)}, ${(train.back + 0.6).toFixed(2)}, vOn.z ) * ( 1.0 - smoothstep( ${(train.front - 0.6).toFixed(2)}, ${(train.front + 0.6).toFixed(2)}, vOn.z ) );
        float rlX = vOn.x + ${slope.toFixed(4)} * max( 0.0, 1.1 - vOn.y ), rlX2 = vOn.x + ${slope.toFixed(4)} * max( 0.0, 4.3 - vOn.y ); // along the ray to the sun, at the floor and at the roof
        float rlShade = ( 1.0 - 0.7 * rlGrey ) * ( 1.0 - smoothstep( 1.4, 1.7, max( min( rlX, rlX2 ), -max( rlX, rlX2 ) ) ) ) * rlAlong * ( 1.0 - step( 4.3, vOn.y ) ) * step( vFin.x, 0.001 );
        reflectedLight.directDiffuse *= 1.0 - rlShade; reflectedLight.indirectDiffuse *= 1.0 - 0.72 * rlUnder * rlAlong * step( vOn.y, 0.6 ) * step( vFin.x, 0.001 );
        // after dark: light from the train's windows beside it, from its lamps ahead, and under each lamp of the street
        float rlSide = exp( -max( 0.0, abs( vOn.x ) - 1.5 ) * 0.3 ) * smoothstep( ${train.back.toFixed(1)}, ${(train.back + 6).toFixed(1)}, vOn.z ) * ( 1.0 - smoothstep( ${(-LOCO_M / 2 - 5).toFixed(1)}, ${(-LOCO_M / 2).toFixed(1)}, vOn.z ) );
        float rlGo = vOn.z - ${train.front.toFixed(1)}, rlAhead = smoothstep( 0.0, 5.0, rlGo ) * exp( -rlGo * 0.028 ) * exp( -vOn.x * vOn.x / pow( 1.6 + max( rlGo, 0.0 ) * 0.16, 2.0 ) );
        vec2 rlPost = vec2( vOwn.x + 18.1, mod( vOwn.z, 40.0 ) - 20.0 ); float rlPool = exp( -dot( rlPost, rlPost ) * 0.016 ) * ( 1.0 - smoothstep( 4.0, 7.0, vOwn.y ) );
        reflectedLight.directDiffuse += diffuseColor.rgb * rlNight * ( vec3( 1.0, 0.76, 0.46 ) * ( rlSide * 0.5 + rlPool * 1.1 ) + vec3( 1.0, 0.93, 0.8 ) * rlAhead * 1.6 );
        if ( vFin.y > 2.5 ) { // inside the car: its own lamps along the ceiling, and the light that comes in at the doors
          float up = dot( normal, ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz ), high = smoothstep( 1.2, 3.5, vOwn.y ), corner = smoothstep( 0.0, 0.5, 3.5 - vOwn.y ) * 0.35 + 0.65;
          vec3 lamp = vec3( 1.0, 0.93, 0.82 ) * ( up > 0.5 ? 0.5 : up < -0.5 ? 0.62 : mix( 0.42, 0.95, high ) * corner );
          float spill = exp( -( vOn.x + 1.45 ) * 1.1 ) * exp( -vOn.z * vOn.z / 1.69 ) * max( up, 0.0 );
          reflectedLight.directDiffuse = diffuseColor.rgb * ( lamp * 0.92 + vec3( 0.75, 0.85, 1.0 ) * spill * ( 0.5 * ( 1.0 - rlNight ) + rlWhite * 1.8 ) + rlWhite * 0.1 ); reflectedLight.indirectDiffuse = vec3( 0.0 );
        }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * vFin.x * mix( 0.3, 1.7, rlNight );');
  };
  plain.customProgramCacheKey = () => 'ride-land';
  const soil = ground(THREE, season); things(THREE, soil, random);
  const wood = new THREE.MeshBasicMaterial({ map: sheet(1024, 512, g => paintTrees(g, season, seeded(7)), { anisotropy: 4 }), vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.35, alphaToCoverage: true,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); // a leaf's clear edge decides its samples, and must not make the page show through the canvas
  wood.onBeforeCompile = sh => hazeFirst(sh, mist); wood.customProgramCacheKey = () => 'ride-trees';
  const strips = [instanced(soil.geometry(), plain, COPIES.length, 'land'), instanced(trees(THREE, random, P.tree, season.tones), wood, COPIES.length, 'trees')], at = new THREE.Matrix4();
  for (const m of strips) COPIES.forEach((k, i) => m.setMatrixAt(i, at.makeTranslation(0, 0, k * PERIOD)));

  // ---- the train ----
  const shell = new THREE.MeshStandardMaterial({ map: sheet(SHEET.w, SHEET.h, paintTrain, { anisotropy: 8 }), vertexColors: true, roughness: 0.42, metalness: 0.25 });
  shell.onBeforeCompile = sh => {
    hazeFirst(sh, mist); Object.assign(sh.uniforms, { rlNight: night, rlTop: sky.top, rlLow: sky.low, rlSoil: { value: new THREE.Color(season.grass).multiplyScalar(light.dark ? 0.08 : 0.55) } });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 fin; attribute float own; varying vec3 vFin;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFin = fin.xyz;')
      .replace('#include <uv_vertex>', `#include <uv_vertex>\nvMapUv.x += fin.w * own * ${NUMBER_STEP.toFixed(6)};`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float rlNight; uniform vec3 rlTop, rlLow, rlSoil; varying vec3 vFin;')
      .replace('#include <map_fragment>', '#include <map_fragment>\nfloat rlGlass = clamp( ( 1.0 - sampledDiffuseColor.a ) / 0.6, 0.0, 1.0 );\ndiffuseColor.a = 1.0;') // the sheet's glass is partly clear
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix( roughnessFactor, 0.12, vFin.y * rlGlass );')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        totalEmissiveRadiance += vec3( 1.0, 0.78, 0.48 ) * rlGlass * max( vFin.x * mix( 0.1, 0.9, rlNight ), vFin.z );
        vec3 rlEye = normalize( vViewPosition ), rlUp = ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz; float rlUpward = dot( reflect( -rlEye, normal ), rlUp ), rlEdge = pow( 1.0 - max( dot( rlEye, normal ), 0.0 ), 3.0 );
        vec3 rlSeen = mix( rlSoil, mix( rlLow, rlTop, clamp( rlUpward * 1.4, 0.0, 1.0 ) ), smoothstep( -0.05, 0.12, rlUpward ) ); // the sky and the land in the metal and the glass
        totalEmissiveRadiance += rlSeen * mix( 0.07 + 0.3 * rlEdge, 0.2 + 0.7 * rlEdge, vFin.y * rlGlass );`);
  };
  shell.customProgramCacheKey = () => 'ride-train';
  const model = buildTrainModel(THREE), cars = [{ kind: 'loco', z: 0 }, ...Array.from({ length: COACHES }, (_, i) => ({ kind: i === COACHES - 1 ? 'cab' : 'coach', z: -LOCO_M / 2 - COACH_M * (i + 0.5) }))], parts = { loco: [], coach: [], cab: [], bogie: [], leaf: [], pantograph: [] };
  cars.forEach(({ kind, z }, i) => {
    const put = (k, m, n = 0) => parts[k].push([m, n]), move = (dz, turn = 0) => new THREE.Matrix4().makeRotationY(turn).setPosition(0, 0, dz);
    put(kind, move(z), (i + 3) % NUMBERS[kind].length); if (kind === 'loco') { put('pantograph', new THREE.Matrix4().makeScale(1, 1.28, 1).setPosition(0, 4.28, z)); return; }
    for (const e of [-1, 1]) put('bogie', move(z + e * 9.07)); // the bogies' places: as in trains-math.js
    for (const l of LEAVES) for (const turn of [0, Math.PI]) put('leaf', move(z + l.z, turn));
  });
  const outside = [], inner = [];
  for (const [kind, list] of Object.entries(parts)) {
    model[kind].setAttribute('own', new THREE.InstancedBufferAttribute(new Float32Array(list.map(p => p[1])), 1));
    const m = instanced(model[kind], shell, list.length, `train_${kind}`); list.forEach((p, i) => m.setMatrixAt(i, p[0])); outside.push(m);
  }
  // the lamps at its front, and the street's: a soft glow each
  const lamps = LAMPS.loco.head.map(([x, y, z, share = 1]) => [x, y, z + 0.1, share * (light.dark ? 1 : 0.5)]), street = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({
    map: sheet(64, 64, g => { const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.18, 'rgba(255,255,255,.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); }),
    size: 3.4, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true, fog: false,
  }));
  const front = new THREE.Points(new THREE.BufferGeometry(), street.material);
  const points = (p, list, colour) => { const c = new THREE.Color(colour); p.geometry.setAttribute('position', new THREE.Float32BufferAttribute(list.flatMap(l => l.slice(0, 3)), 3)); p.geometry.setAttribute('color', new THREE.Float32BufferAttribute(list.flatMap(l => [c.r * l[3], c.g * l[3], c.b * l[3]]), 3)); };
  points(front, lamps, '#fff0cf'); points(street, COPIES.flatMap(k => [20, 60, 100, 140, 180, 220].map(z => [-18.1, 6.3, k * PERIOD + z, P.night * 0.8])), '#ffc987');
  outside.push(add(front, 'lamps')); strips.push(add(street, 'street_lamps')); street.visible = light.dark === true;
  // the inside of the car, and its two door leaves
  const leaves = instanced(leaf(THREE), plain, 2, 'doors'); inner.push(instanced(inside(THREE), plain, 1, 'car_inside'), leaves); inner[0].setMatrixAt(0, at.identity());
  function openDoors(by) { for (const [i, m] of [-1, 1].entries()) leaves.setMatrixAt(i, at.makeRotationY(i * Math.PI).setPosition(DOOR.wall - 0.06, 0, m * (DOOR.half / 2 + by * (DOOR.half - 0.03)))); leaves.instanceMatrix.needsUpdate = true; }

  // ---- a picture ----
  const target = new THREE.Vector3();
  function resize(w, h, ratio = dpr) {
    dpr = ratio; renderer.setPixelRatio(ratio); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); stale = true;
  }
  /** One picture: view `v` after `s` seconds of it, the land `metres` on, and of the arrival, each 0 to 1: the plain light outside, how clear it is, the doors, the way out through them. */
  function picture(v, s, metres, { bright = 0, clear = 0, open = 0, walk = 0 } = {}) {
    const view = camera.aspect < 1 ? { ...VIEWS[v], ...VIEWS[v].tall } : VIEWS[v], half = Math.tan(view.wide * Math.PI / 360) / camera.aspect; camera.fov = Math.min(84, Math.max(view.fov, Math.atan(half) * 360 / Math.PI)); camera.updateProjectionMatrix();
    camera.position.set(...view.at(s)); target.set(...view.to(s));
    if (walk) { const { x, y, z } = camera.position; camera.position.set(mix(x, DOOR.wall - 0.5, walk), y, mix(z, 0, walk)); target.x = DOOR.wall - 3 * walk; target.y = mix(target.y, y, walk); }
    camera.lookAt(target); dome.position.copy(camera.position);
    for (const m of strips) { m.position.z = -(metres % PERIOD); m.visible = !clear && (m !== street || light.dark === true); } // behind full light there is nothing left to see
    for (const m of outside) m.visible = !view.inside; for (const m of inner) m.visible = !!view.inside;
    white.value = bright; sky.clear.value = clear; beam.value = bright * (light.dark ? 0.2 : 1 - 0.5 * clear); mist.value.copy(haze).lerp(sky.plain.value, bright); scene.fog.near = mix(FAR.near, 3.4, Math.min(1, bright * 1.6) ** 0.5); scene.fog.far = mix(FAR.far, 5, bright ** 0.35);
    if (open !== opened) openDoors(opened = open);
    renderer.render(scene, camera);
  }
  let stale = true, opened = -1, last = 0, leaving = false, stop = null; // stop: { from (ms), go: when the place behind the canvas may show (ms, null: not yet), done() }
  const clock = () => last - (leaving ? LAG * 1000 : 0); // of the land, in ms
  function draw(ms) {
    const step = Math.max(0, ms - last) / 2000; last = ms; if (grey !== grown) cloudy(grey + Math.min(step, Math.max(-step, grown - grey))); // from clear to overcast in 2 s
    if (calm) { if (stale) { stale = false; picture(0, 3, 30); } return; }
    if (leaving && !stop && ms < LEAVE_S * 1000) { const { metres, ...how } = departure(ms); picture(INSIDE, ms / 1000, metres, how); return; }
    if (leaving) ms -= LAG * 1000;
    if (!stop) { picture(...viewAt(leaving ? ms - (LEAVE_S - LAG) * 1000 : ms), gone(ms)); return; }
    const t = (ms - stop.from) / 1000, late = stop.go === null ? Infinity : Math.max(0, (stop.go - stop.from) / 1000 - CLEAR[0]), seen = Math.max(0, t - late); // late: how long the plain light stood in the windows
    const part = ([a, b]) => smooth(a, b, t), after = ([a, b]) => smooth(a, b, seen);
    picture(INSIDE, t, gone(ms, stop.from), { bright: part(LIGHT), clear: after(CLEAR), open: after(OPEN), walk: after(WALK) });
    if (seen >= ARRIVE_S) stop.done();
  }
  /** Another cloud cover, 0 to 1: at once before the first picture, over 2 s in front of a visitor. */
  function relight({ cloud }) { grown = share(cloud); if (calm || !last) { cloudy(grown); stale = true; } }
  /** Before the first picture: the ride begins at open doors with the page behind the canvas outside them, and they close on it. */
  function depart() { leaving = !calm; }
  /** The train brakes and the land outside goes to plain light, which stays in the windows until arrive(). */
  function brake() { if (!calm && !stop) { stop = { from: clock(), go: null }; stop.opened = new Promise(done => { stop.done = done; }); } }
  /** The train brakes, if it has not yet, the land outside goes to plain light and then clear, so that the page behind the canvas shows through the windows, the doors open and the eye goes out. At the end the whole canvas is clear. `draw` has to go on until then. */
  function arrive() {
    if (calm) return Promise.resolve(); // the still picture stays
    brake(); stop.go ??= clock();
    return stop.opened;
  }
  /** Back to before the first picture. The canvas keeps its size: a smaller one made Chrome on Windows take 340 MB more (D3D, measured), not less. */
  function rest() { stop = null; leaving = false; last = 0; stale = true; }
  function dispose() {
    scene.traverse(o => { o.geometry?.dispose(); for (const k of [o.material].flat()) { k?.map?.dispose(); k?.dispose(); } o.dispose?.(); });
    renderer.dispose();
  }

  resize(width, height, dpr); openDoors(0);
  for (const m of [shell, wood, street.material]) renderer.initTexture(m.map);
  for (const m of [...outside, ...inner]) m.visible = true;
  await renderer.compileAsync(scene, camera);
  VIEWS.forEach((_, v) => picture(v, 0, 0));
  stale = true; draw(0);
  return { draw, resize, relight, depart, brake, arrive, rest, dispose, info: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, programs: renderer.info.programs.length }) };
}
