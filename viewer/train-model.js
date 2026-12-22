// The shapes of an NJ Transit train for viewer/trains.js, built in code: a multilevel coach, its cab car, a dual-power
// size locomotive, a bogie, a door leaf and a pantograph. A car's own frame: +z toward the end away from New York, +y up from
// the top of the rails, metres. The silver body, black window bands and blue, purple and orange stripes follow NJ
// Transit's own look, drawn from memory with no logo or lettering; sizes are the maker's (just under 10 ft wide, 14 ft 6 in high),
// the places of windows, doors and louvres UNVERIFIED. Every wall is one sheet cut into cells and coloured cell by
// cell, so no stripe or window lies on top of another surface and flickers far away.

const C = {
  silver: '#cfd3d6', pale: '#e4e6e7', roof: '#8d9296', black: '#17191c', glass: '#222c35', dark: '#26282a', inside: '#cdbf9f',
  orange: '#ee7f1d', purple: '#7b2d83', blue: '#1b4c9c', yellow: '#e3b61f', steel: '#6f7376', ballast: '#8a8178', rust: '#5a4b40', door: '#b4b9bd',
};
export const BODY = { half: 1.49, coachEnd: 12.8, locoEnd: 10.75, doorSlide: 0.66 };
/** Where the leading and trailing lamps are: [x, y, z] in the car's own frame. */
export const LAMPS = {
  loco: [[-0.95, 1.62, 10.79], [0.95, 1.62, 10.79], [0, 3.86, 9.72]],
  cab: [[-1.02, 1.5, -12.84], [1.02, 1.5, -12.84], [0, 3.86, -12.84]],
};
const DOORS = [-10.3, 10.3], DOOR = { half: 0.65, y0: 1.2, y1: 3.24, deep: 0.3 };
/** The door leaves of a coach: middle of each, and the way it slides open (along z). The build gives them for the +x side. */
export const LEAVES = DOORS.flatMap(z => [-1, 1].map(way => ({ z: z + way * DOOR.half / 2, way })));

export function buildTrainModel(THREE) {
  const _c = new THREE.Color(), _u = new THREE.Vector3(), _w = new THREE.Vector3(), _n = new THREE.Vector3();

  /** How bright a window is at a height, 0.45 to 1: lamps in the ceiling of each deck, seats below. */
  const lamplight = y => 0.45 + 0.55 * Math.min(1, Math.max(0, y < 1.8 ? (y - 0.86) / 0.66 : (y - 2.1) / 1.1));

  /** A mesh in the making: flat quads with a colour, and `fin` = [glow after dark, gloss (glass), always lit]. */
  function sheet() {
    const pos = [], nor = [], col = [], fin = [];
    const quad = (a, b, c, d, colour, f = [0, 0, 0]) => { // counter-clockwise seen from outside
      _u.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]); _w.set(d[0] - b[0], d[1] - b[1], d[2] - b[2]);
      _n.crossVectors(_u, _w).normalize(); _c.set(colour);
      for (const p of [a, b, c, a, c, d]) { pos.push(...p); nor.push(_n.x, _n.y, _n.z); col.push(_c.r, _c.g, _c.b); fin.push(f[0] * lamplight(p[1]), f[1], f[2]); }
    };
    const box = (x0, x1, y0, y1, z0, z1, colour, f) => {
      quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], colour, f); quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], colour, f);
      quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], colour, f); quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], colour, f);
      quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], colour, f); quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], colour, f);
    };
    const wheel = (x, y, z, r, half, colour) => {
      const n = 12, at = k => [y + Math.sin(k / n * Math.PI * 2) * r, z + Math.cos(k / n * Math.PI * 2) * r];
      for (let k = 0; k < n; k++) {
        const [y0, z0] = at(k), [y1, z1] = at(k + 1);
        quad([x + half, y0, z0], [x - half, y0, z0], [x - half, y1, z1], [x + half, y1, z1], colour);
        for (const s of [-1, 1]) { const a = [x + s * half, y, z], b = [x + s * half, y0, z0], c = [x + s * half, y1, z1]; if (s < 0) quad(a, b, c, a, colour); else quad(a, c, b, a, colour); }
      }
    };
    const geometry = () => {
      const g = new THREE.BufferGeometry();
      for (const [name, list] of Object.entries({ position: pos, normal: nor, color: col, fin })) g.setAttribute(name, new THREE.Float32BufferAttribute(list, 3));
      return g;
    };
    return { quad, box, wheel, geometry };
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
   * Both side walls and the roof as one sheet: rows between the heights `ys`, columns between the cuts `zs` (a number,
   * or a function of the height for a slanted cut). `paint(z, y)` of a cell's middle gives its colour, [colour, fin],
   * or null for no wall there.
   */
  function shell(s, profile, ys, zs, paint) {
    const z = (cut, y) => (typeof cut === 'function' ? cut(y) : cut);
    for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < zs.length - 1; i++) {
      const y0 = ys[j], y1 = ys[j + 1], ym = (y0 + y1) / 2, got = paint((z(zs[i], ym) + z(zs[i + 1], ym)) / 2, ym);
      if (!got) continue;
      const [colour, f] = Array.isArray(got) ? got : [got], x0 = widthAt(profile, y0), x1 = widthAt(profile, y1);
      const a0 = z(zs[i], y0), b0 = z(zs[i + 1], y0), a1 = z(zs[i], y1), b1 = z(zs[i + 1], y1);
      s.quad([x0, y0, b0], [x0, y0, a0], [x1, y1, a1], [x1, y1, b1], colour, f);
      s.quad([-x0, y0, a0], [-x0, y0, b0], [-x1, y1, b1], [-x1, y1, a1], colour, f);
    }
  }
  /** An end wall: rows across the profile at z(y), facing `way` along z; `paint(x, y)` as in shell, columns between `xs` (fractions of the half-width). */
  function endWall(s, profile, ys, xs, zAt, way, paint) {
    for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < xs.length - 1; i++) {
      const y0 = ys[j], y1 = ys[j + 1], w0 = widthAt(profile, y0), w1 = widthAt(profile, y1), got = paint((xs[i] + xs[i + 1]) / 2, (y0 + y1) / 2);
      if (!got) continue;
      const [colour, f] = Array.isArray(got) ? got : [got];
      const p = [[xs[i] * w0, y0, zAt(y0)], [xs[i + 1] * w0, y0, zAt(y0)], [xs[i + 1] * w1, y1, zAt(y1)], [xs[i] * w1, y1, zAt(y1)]];
      if (way > 0) s.quad(p[0], p[1], p[2], p[3], colour, f); else s.quad(p[1], p[0], p[3], p[2], colour, f);
    }
  }
  const inBand = (y, [a, b]) => y > a && y < b;
  const stripe = (y, at) => (y > at && y < at + 0.36 ? [C.orange, C.purple, C.blue][Math.floor((y - at) / 0.12)] : null);
  const GLASS = [C.glass, [1, 1, 0]];

  // ---- the coach: two decks between the bogies, one level over them where the doors are ----
  function coach(cab) {
    const s = sheet(), end = BODY.coachEnd, mid = 6.75;
    const profile = [[1.4, 0.36], [1.49, 0.48], [1.49, 3.34], [1.43, 3.78], [1.18, 4.15], [0.65, 4.36], [0, 4.42]];
    const lower = [0.86, 1.52], upper = [2.5, 3.24], S = 1.86;
    const ys = [0.36, 0.48, 0.78, lower[0], 1, DOOR.y0, lower[1], 1.6, S, S + 0.12, S + 0.24, S + 0.36, 2.42, upper[0], upper[1], 3.34, 3.78, 4.15, 4.36, 4.42];
    const panes = []; // a pane every 1.56 m between the bogies on both decks, one wide one beside each door
    for (let i = 0; i < 8; i++) panes.push([-6.24 + i * 1.56 + 0.09, -6.24 + (i + 1) * 1.56 - 0.09]);
    const wide = [[-9.3, -7.4], [7.4, 9.3]];
    const zs = [...new Set([-end, end, -mid, mid, ...panes.flat(), ...wide.flat(), ...DOORS.flatMap(z => [z - DOOR.half, z + DOOR.half])])].sort((a, b) => a - b);
    const over = (z, list) => list.some(([a, b]) => z > a && z < b);
    const isDoor = z => DOORS.some(d => Math.abs(z - d) < DOOR.half);
    shell(s, profile, ys, zs, (z, y) => {
      const low = Math.abs(z) < mid;
      if (!low && y < 1) return null;
      if (isDoor(z) && y > DOOR.y0 && y < DOOR.y1) return null;
      if (y > 3.78) return C.roof;
      if (y > 3.34) return C.silver;
      if (low && y > 0.78 && y < 1.6) return inBand(y, lower) && over(z, panes) ? GLASS : C.black;
      const line = stripe(y, S); if (line) return line;
      if (y > 2.42 && y < 3.34) return inBand(y, upper) && (over(z, panes) || over(z, wide)) ? GLASS : C.black;
      return y < 0.78 ? C.steel : C.pale;
    });
    // the doorways: a lit vestibule set back in the wall; the leaves (LEAVES) slide over them
    const x = BODY.half, xi = x - DOOR.deep, lit = [1, 0, 0.35];
    for (const d of DOORS) {
      const z0 = d - DOOR.half, z1 = d + DOOR.half, { y0, y1 } = DOOR;
      for (const m of [1, -1]) {
        const q = (a, b, c, e, colour, f) => (m > 0 ? s.quad(a, b, c, e, colour, f) : s.quad(...[b, a, e, c].map(p => [-p[0], p[1], p[2]]), colour, f));
        q([xi, y0, z1], [xi, y0, z0], [xi, y1, z0], [xi, y1, z1], C.inside, lit);
        q([x, y0, z1], [x, y0, z0], [xi, y0, z0], [xi, y0, z1], C.yellow, [0.4, 0, 0.1]);
        q([xi, y1, z1], [xi, y1, z0], [x, y1, z0], [x, y1, z1], C.silver, lit);
        q([xi, y0, z1], [xi, y1, z1], [x, y1, z1], [x, y0, z1], C.silver, lit);
        q([x, y0, z0], [x, y1, z0], [xi, y1, z0], [xi, y0, z0], C.silver, lit);
      }
    }
    // underside: the low floor between the bogies, its bulkheads and the high floor over them
    s.quad([-1.4, 0.36, -mid], [1.4, 0.36, -mid], [1.4, 0.36, mid], [-1.4, 0.36, mid], C.dark);
    for (const m of [-1, 1]) {
      const z = m * mid, e = m * end, a = [-1.49, 0.36, z], b = [1.49, 0.36, z], c = [1.49, 1, z], d = [-1.49, 1, z];
      if (m > 0) { s.quad(a, b, c, d, C.dark); s.quad([-1.49, 1, z], [1.49, 1, z], [1.49, 1, e], [-1.49, 1, e], C.dark); }
      else { s.quad(b, a, d, c, C.dark); s.quad([-1.49, 1, e], [1.49, 1, e], [1.49, 1, z], [-1.49, 1, z], C.dark); }
    }
    const endYs = ys.filter(y => y >= 1), plain = [-1, 1];
    endWall(s, profile, endYs, plain, () => end, 1, () => C.silver);
    s.box(-0.55, 0.55, 1.05, 3.3, end - 0.02, end + 0.15, C.black); // the gangway bellows between two cars
    if (!cab) { endWall(s, profile, endYs, plain, () => -end, -1, () => C.silver); s.box(-0.55, 0.55, 1.05, 3.3, -end - 0.15, -end + 0.02, C.black); }
    else {
      // the cab car's front: a black mask with two windows and the door between them, the stripes round the corner
      endWall(s, profile, endYs, [-1, -0.92, -0.32, -0.24, 0.24, 0.32, 0.92, 1], () => -end, -1, (u, y) => {
        if (y > 3.34) return C.silver;
        const line = stripe(y, S); if (line) return line;
        if (y > 2.42) return inBand(y, upper) && (Math.abs(u) < 0.24 || inBand(Math.abs(u), [0.32, 0.92])) ? [C.glass, [0.25, 1, 0]] : C.black;
        return Math.abs(u) < 0.28 ? C.silver : C.pale;
      });
      s.box(-1.3, 1.3, 0.5, 1.02, -end - 0.12, -end + 0.5, C.dark); // pilot and coupler pocket
      s.box(-0.18, 0.18, 0.72, 0.98, -end - 0.5, -end - 0.1, C.dark);
    }
    return s.geometry();
  }

  // ---- the locomotive: a cab with a raked windscreen at each end, louvres and roof gear between ----
  function loco() {
    const s = sheet(), end = BODY.locoEnd;
    const profile = [[1.3, 0.95], [1.47, 1.05], [1.47, 3.2], [1.34, 3.66], [0.95, 4.02], [0, 4.14]];
    const nose = y => (y < 2.2 ? end : y < 3.66 ? end - (y - 2.2) * 0.62 : end - 0.905 - (y - 3.66) * 1.9); // the front's z at a height
    const S = 1.24, glass = [2.36, 3.2];
    const ys = [0.95, 1.05, S, S + 0.12, S + 0.24, S + 0.36, 2.2, glass[0], 2.6, 3.08, glass[1], 3.66, 4.02, 4.14];
    const slant = z => y => z + (y - 2.2) * 0.75, back = z => y => -z - (y - 2.2) * 0.75;
    const bands = [5.1, 5.55, 6, 6.45]; // the three stripes that sweep up behind each cab
    const zs = [y => -nose(y), -9.1, -8.2, ...bands.map(back).reverse(), -3.6, -1.6, -1.2, 1.2, 1.6, 3.6, ...bands.map(slant), 8.2, 9.1, nose];
    shell(s, profile, ys, zs, (z, y) => {
      if (y > 3.2) return y > 3.66 ? C.roof : C.black;
      const k = Math.abs(z) - (y - 2.2) * 0.75; // along the slanted cuts
      for (let i = 0; i < 3; i++) if (k > bands[i] && k < bands[i + 1]) return [C.blue, C.purple, C.orange][i];
      if (Math.abs(z) > 8.2 && Math.abs(z) < 9.1 && y > glass[0] && y < 3.08) return [C.glass, [0.25, 1, 0]];
      if (Math.abs(z) > 8.2 && y > glass[0]) return C.black;
      if (Math.abs(z) < 3.6 && !inBand(Math.abs(z), [1.2, 1.6]) && y > 2.6) return C.steel; // louvres
      const line = Math.abs(z) < 5.1 ? stripe(y, S) : null; if (line) return line;
      return y < 1.05 ? C.dark : C.pale;
    });
    for (const m of [1, -1]) {
      endWall(s, profile, ys, [-1, -0.9, -0.05, 0.05, 0.9, 1], y => m * nose(y), m, (u, y) => {
        if (y > 3.66) return C.roof;
        if (y > 2.2) return inBand(y, glass) && inBand(Math.abs(u), [0.05, 0.9]) ? [C.glass, [0.2, 1, 0]] : C.black;
        const line = stripe(y, S); if (line) return line;
        return y < 1.05 ? C.dark : C.pale;
      });
      const a = m * (end - 0.55), b = m * (end + 0.1);
      s.box(-1.25, 1.25, 0.3, 0.97, Math.min(a, b), Math.max(a, b), C.black); // pilot
      s.box(-0.18, 0.18, 0.72, 0.98, Math.min(b, b + m * 0.3), Math.max(b, b + m * 0.3), C.dark);
    }
    s.quad([-1.3, 0.95, -end], [1.3, 0.95, -end], [1.3, 0.95, end], [-1.3, 0.95, end], C.dark);
    s.box(-1.35, 1.35, 0.3, 0.97, -3.9, 3.9, C.dark); // tank and battery boxes
    s.box(-0.85, 0.85, 4, 4.32, -4.6, -0.8, C.steel); s.box(-0.7, 0.7, 4, 4.26, 0.2, 2.6, C.steel); // roof gear
    s.box(-0.7, 0.7, 4.05, 4.3, 5.1, 7, C.dark); // the pantograph's base
    return s.geometry();
  }

  function bogie() {
    const s = sheet();
    for (const m of [-1, 1]) { s.box(m * 1.02 - 0.09, m * 1.02 + 0.09, 0.42, 0.78, -1.75, 1.75, C.dark); for (const z of [-1.3, 1.3]) s.wheel(m * 0.75, 0.45, z, 0.45, 0.065, C.steel); }
    s.box(-0.95, 0.95, 0.5, 0.72, -0.3, 0.3, C.dark);
    for (const z of [-1.3, 1.3]) s.box(-0.7, 0.7, 0.38, 0.52, z - 0.07, z + 0.07, C.dark);
    return s.geometry();
  }

  /** One door leaf for the +x side, its middle at z 0; turned half round for the other side. */
  function leaf() {
    const s = sheet(), x0 = BODY.half + 0.005, x1 = x0 + 0.035, h = DOOR.half / 2, { y0, y1 } = DOOR;
    s.box(x0, x1 - 0.002, y0, y1, -h, h, C.black);
    const ys = [y0, 2.05, 3.02, y1], zs = [-h, -0.19, 0.19, h];
    for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) s.quad([x1, ys[j], zs[i + 1]], [x1, ys[j], zs[i]], [x1, ys[j + 1], zs[i]], [x1, ys[j + 1], zs[i + 1]], i === 1 && j === 1 ? C.glass : C.door, i === 1 && j === 1 ? [0.9, 1, 0] : [0, 0, 0]);
    return s.geometry();
  }

  /** A pantograph with its base at y 0 and its head at y 1, to be scaled to the wire's height; over z 6 of the locomotive. */
  function pantograph() {
    const s = sheet(), bar = (a, b, r) => { // a square bar between two points of the x = const plane
      const dy = b[1] - a[1], dz = b[2] - a[2], l = Math.hypot(dy, dz), ny = -dz / l * r, nz = dy / l * r;
      const p = (q, sx, k) => [q[0] + sx * r, q[1] + k * ny, q[2] + k * nz];
      s.quad(p(a, 1, -1), p(a, 1, 1), p(b, 1, 1), p(b, 1, -1), C.steel); s.quad(p(a, -1, 1), p(a, -1, -1), p(b, -1, -1), p(b, -1, 1), C.steel);
      s.quad(p(a, -1, 1), p(b, -1, 1), p(b, 1, 1), p(a, 1, 1), C.steel); s.quad(p(a, 1, -1), p(b, 1, -1), p(b, -1, -1), p(a, -1, -1), C.steel);
    };
    bar([0, 0, 5.3], [0, 0.48, 6.7], 0.05); for (const x of [-0.35, 0.35]) bar([x * 0.4, 0.48, 6.7], [x, 0.97, 5.75], 0.03);
    s.box(-0.85, 0.85, 0.96, 1, 5.6, 5.68, C.dark); s.box(-0.85, 0.85, 0.96, 1, 5.88, 5.96, C.dark);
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

  return { track, loco: loco(), coach: coach(false), cab: coach(true), bogie: bogie(), leaf: leaf(), pantograph: pantograph() };
}
