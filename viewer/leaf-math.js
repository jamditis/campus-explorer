// The leaf pictures of the grown trees, drawn in code: one atlas of sprays for all species, with smaller pictures (mip
// levels) that keep the share of the picture the leaves cover, so that a crown gets neither thin nor full with distance.
// Pure and the same every time; leaves.js makes the texture of it.
import { random } from './weather-math.js';

const TAU = Math.PI * 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k;

/** The atlas: LINES rows of CELLS pictures of CELL pixels, LEVELS sizes of it (in the smallest a picture has 4 x 4 pixels). */
export const CELL = 128, CELLS = 4, LINES = 6, LEVELS = 6;
const FINE = 3; // a picture is drawn this many times finer and averaged down
export const CUT = 0.5; // a pixel shows a leaf where the picture's alpha is over this (the material's alphaTest)
/** The card a spray is drawn on: a kite with its foot on the twig, in shares of the cell (u across, v along the twig). It bends on the line between its sides. */
export const KITE = [[0.5, 0], [0.99, 0.56], [0.5, 1], [0.01, 0.56]];

/**
 * One half of each blade, from where its stalk ends (0, 0) to its tip (0, 1), to scale: 1 is the length of the leaf. Drawn from
 * what the leaves look like, not traced from one of this campus: UNVERIFIED.
 */
const HALF = {
  // red maple: three lobes with teeth, two small ones at the foot
  redmaple: [[0.09, -0.04], [0.24, -0.02], [0.33, 0.05], [0.26, 0.13], [0.30, 0.22], [0.42, 0.33], [0.44, 0.42], [0.55, 0.60], [0.40, 0.58], [0.34, 0.63], [0.26, 0.54], [0.17, 0.48], [0.17, 0.58], [0.25, 0.70], [0.16, 0.74], [0.12, 0.86]],
  // sugar maple: five lobes, deep and round between them
  sugarmaple: [[0.10, -0.05], [0.23, -0.06], [0.40, 0.03], [0.32, 0.12], [0.30, 0.20], [0.43, 0.24], [0.49, 0.36], [0.60, 0.56], [0.46, 0.53], [0.39, 0.60], [0.31, 0.50], [0.19, 0.42], [0.15, 0.52], [0.18, 0.63], [0.28, 0.74], [0.16, 0.77], [0.10, 0.88]],
  // pin and red oak: narrow lobes with points, cut nearly to the rib
  oak: [[0.04, 0.10], [0.19, 0.10], [0.31, 0.15], [0.20, 0.20], [0.08, 0.27], [0.08, 0.34], [0.24, 0.37], [0.40, 0.42], [0.42, 0.51], [0.26, 0.51], [0.10, 0.55], [0.09, 0.62], [0.22, 0.70], [0.34, 0.80], [0.20, 0.81], [0.10, 0.83], [0.09, 0.91]],
  // London plane: broad, with shallow lobes
  plane: [[0.12, -0.08], [0.32, -0.05], [0.47, 0.07], [0.43, 0.17], [0.48, 0.25], [0.62, 0.38], [0.68, 0.55], [0.52, 0.57], [0.40, 0.54], [0.35, 0.62], [0.36, 0.74], [0.21, 0.80], [0.11, 0.92]],
  // tulip tree: two lobes to a side, the tip cut off
  tulip: [[0.10, -0.02], [0.30, 0.00], [0.47, 0.15], [0.53, 0.31], [0.42, 0.42], [0.34, 0.50], [0.38, 0.66], [0.45, 0.90], [0.27, 0.90], [0.10, 0.84], [0.00, 0.80]],
  // sweetgum: a star of five
  sweetgum: [[0.08, 0.10], [0.25, 0.08], [0.42, 0.06], [0.33, 0.21], [0.21, 0.35], [0.36, 0.46], [0.56, 0.66], [0.33, 0.60], [0.13, 0.56], [0.11, 0.74]],
  beech: oval(0.29, 0.9, 0.8), cherry: oval(0.25, 0.78, 0.95), leaflet: oval(0.24, 1, 0.6),
};
/** Half an oval blade: `w` its half width, `low` under 1 moves the widest part toward the stalk, `full` under 1 makes it fuller. */
function oval(w, low, full) { return Array.from({ length: 7 }, (_, i) => { const y = (i + 1) / 8; return [w * Math.sin(Math.PI * y ** low) ** full, y]; }); }

/**
 * How a spray of each kind is set: `leaf` which blade, `size` its length (share of the cell), `node` from leaf to leaf along a twig,
 * `pair` two facing each other or one by one, `out` the angle to the twig, degrees, `stalk`, `tuft` the leaves only toward the
 * twig's end and spread like a star, `bare` the share of a twig without leaves, `lean` how much a leaf turns out of the picture's plane, `side` the side twigs: [where on the
 * main twig, angle, length]. UNVERIFIED, set by eye beside photographs of the campus.
 */
const SPRAY = {
  redmaple: { leaf: 'redmaple', size: 0.145, node: 0.112, pair: true, out: 60, stalk: 0.055, bare: 0.2, lean: 1, side: [[0.06, 52, 0.56], [0.27, 50, 0.48], [0.50, 44, 0.34], [0.70, 36, 0.18]] },
  sugarmaple: { leaf: 'sugarmaple', size: 0.15, node: 0.116, pair: true, out: 60, stalk: 0.055, bare: 0.2, lean: 0.95, side: [[0.06, 52, 0.56], [0.27, 50, 0.48], [0.50, 44, 0.34], [0.70, 36, 0.18]] },
  oak: { leaf: 'oak', size: 0.155, node: 0.056, pair: false, out: 60, stalk: 0.02, tuft: 0.72, lean: 0.95, side: [[0.06, 50, 0.56], [0.24, 46, 0.48], [0.42, 46, 0.38], [0.62, 38, 0.25]] },
  beech: { leaf: 'beech', size: 0.122, node: 0.058, pair: false, out: 52, stalk: 0.010, lean: 0.9, side: [[0.04, 43, 0.58], [0.19, 48, 0.50], [0.35, 46, 0.42], [0.51, 44, 0.31], [0.66, 39, 0.19]] },
  plane: { leaf: 'plane', size: 0.17, node: 0.118, pair: false, out: 62, stalk: 0.055, lean: 0.95, side: [[0.06, 50, 0.56], [0.28, 47, 0.46], [0.52, 42, 0.32]] },
  tulip: { leaf: 'tulip', size: 0.145, node: 0.092, pair: false, out: 62, stalk: 0.065, lean: 1, side: [[0.06, 50, 0.56], [0.26, 47, 0.47], [0.48, 42, 0.34], [0.68, 36, 0.18]] },
  sweetgum: { leaf: 'sweetgum', size: 0.17, node: 0.076, pair: false, out: 60, stalk: 0.05, lean: 0.95, side: [[0.06, 50, 0.55], [0.26, 47, 0.46], [0.47, 42, 0.34], [0.66, 36, 0.18]] },
  cherry: { leaf: 'cherry', size: 0.15, node: 0.064, pair: false, out: 50, stalk: 0.02, lean: 0.95, side: [[0.04, 40, 0.58], [0.20, 44, 0.50], [0.38, 42, 0.40], [0.56, 38, 0.26]] },
};

// ---- the drawing board: one spray, FINE times finer than its picture ----
const N = CELL * FINE;
const board = () => ({ on: new Uint8Array(N * N), tone: new Uint8Array(N * N), tx: new Int8Array(N * N), ty: new Int8Array(N * N) });
const cross = new Float64Array(64);
/** Call `f(index, x, y)` for each fine pixel inside the polygon `P` (x, y, x, y ... in fine pixels). */
function fill(P, f) {
  let lo = Infinity, hi = -Infinity; for (let i = 1; i < P.length; i += 2) { lo = Math.min(lo, P[i]); hi = Math.max(hi, P[i]); }
  for (let y = Math.max(0, Math.ceil(lo - 0.5)), end = Math.min(N - 1, Math.floor(hi - 0.5)); y <= end; y++) {
    let n = 0; const at = y + 0.5;
    for (let i = 0, j = P.length - 2; i < P.length; j = i, i += 2) if ((P[i + 1] > at) !== (P[j + 1] > at)) {
      let v = P[i] + (at - P[i + 1]) / (P[j + 1] - P[i + 1]) * (P[j] - P[i]), k = n++; for (; k > 0 && cross[k - 1] > v; k--) cross[k] = cross[k - 1]; cross[k] = v;
    }
    for (let k = 0; k + 1 < n; k += 2) for (let x = Math.max(0, Math.ceil(cross[k] - 0.5)), e = Math.min(N - 1, Math.floor(cross[k + 1] - 0.5)); x <= e; x++) f(y * N + x, x + 0.5, at);
  }
}
const TWIG = 0; // the tone that says wood
/**
 * Draw one leaf: its stalk's end at `x`, `y` (shares of the cell), `a` the way it points (0 up, positive to the right), `s` its
 * length, `tx`, `ty` how far it leans to the side and up (-1..1), `tone` its light and dark (1 the mean). It throws a shade on
 * what lies under it. The two halves of a blade are folded up along the rib, so that one is lighter than the other.
 */
function leaf(b, half, x, y, a, s, tx, ty, tone) {
  const c = Math.cos(a), k = Math.sin(a), t = Math.min(0.95, Math.hypot(tx, ty)), nx = t ? tx / Math.hypot(tx, ty) : 0, ny = t ? ty / Math.hypot(tx, ty) : 0, flat = 1 - Math.sqrt(1 - t * t); // a leaf that leans looks narrower that way
  const place = (dx, dy, grow, P = []) => {
    const put = (u, v) => { const px = (u * c + v * k) * s * grow, py = (-u * k + v * c) * s * grow, d = (px * nx + py * ny) * flat; P.push((x + px - d * nx + dx) * N, (y + py - d * ny + dy) * N); };
    put(0, 0); for (const [u, v] of half) put(u, v); if (half.at(-1)[0]) put(0, 1); for (let i = half.length - 1; i >= 0; i--) put(-half[i][0], half[i][1]);
    return P;
  };
  fill(place(0.04 * s, -0.11 * s, 1.08), i => { if (b.on[i] && b.tone[i] !== TWIG) b.tone[i] = Math.max(8, b.tone[i] * 0.6); });
  const X = x * N, Y = y * N, S = s * N, ex = c * 0.42, ey = -k * 0.42;
  fill(place(0, 0, 1), (i, px, py) => {
    const u = ((px - X) * c - (py - Y) * k) / S, v = ((px - X) * k + (py - Y) * c) / S, side = Math.sign(u);
    const rib = Math.exp(-(((u * S) / 1.6) ** 2)), vein = 0.05 * Math.cos((v - Math.abs(u) * 0.7) * 40);
    b.on[i] = 1; b.tone[i] = clamp(Math.round(127 * tone * (0.86 + 0.2 * v + vein + 0.25 * rib)), 16, 255);
    b.tx[i] = Math.round(clamp(tx - side * ex, -1, 1) * 127); b.ty[i] = Math.round(clamp(ty - side * ey, -1, 1) * 127);
  });
}
/** A line from one point to another (shares of the cell), `w0` and `w1` fine pixels wide: wood, or needles with a `tone` and a lean. */
function line(b, x0, y0, x1, y1, w0, w1, tone = 0, tx = 0, ty = 0) {
  const l = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (y1 - y0) / l / 2, uy = (x0 - x1) / l / 2, T = tone ? clamp(Math.round(127 * tone), 16, 255) : TWIG;
  fill([x0 * N - ux * w0, y0 * N - uy * w0, x0 * N + ux * w0, y0 * N + uy * w0, x1 * N + ux * w1, y1 * N + uy * w1, x1 * N - ux * w1, y1 * N - uy * w1], i => { b.on[i] = 1; b.tone[i] = T; b.tx[i] = Math.round(tx * 127); b.ty[i] = Math.round(ty * 127); });
}
/** How deep a point lies in the kite: 0 on its edge, below 0 outside. */
export function inKite(x, y) {
  let d = Infinity; for (let i = 0; i < 4; i++) { const [ax, ay] = KITE[i], [bx, by] = KITE[(i + 1) % 4], l = Math.hypot(bx - ax, by - ay); d = Math.min(d, ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / l); }
  return d;
}

/**
 * The side twigs of a bough, the picture of a large card: some long and some short, so that the card has no straight edge, each with its own lean, and the
 * nearer to the eye the lighter (`order`): a flat card casts no shade on itself, and without it the card would look like one large leaf.
 */
function sprigs(rnd, n, short) {
  const g = () => rnd() + rnd() - 1;
  return Array.from({ length: n }, (_, i) => {
    const y = 0.02 + 0.80 * i / n + 0.02 * g(), a = (i % 2 ? 1 : -1) * lerp(1.12, 0.48, i / n) * (1 + 0.16 * g()); let l = 0; while (inKite(0.5 + Math.sin(a) * l, y + Math.cos(a) * l) > 0.01) l += 0.02;
    return { side: true, x: 0.5, y, a, l: l * lerp(short, 1, rnd()), light: lerp(0.4, 1.55, (i * 0.618034 + 0.3) % 1), lean: [0.7 * g(), 0.7 * g()], order: (i * 0.618034 + 0.3) % 1 };
  });
}
/**
 * A spray of broad leaves: twigs, and on them the leaves from the foot to the ends, so that the outer ones lie on top. `fine` under 1:
 * a bough with leaves as much smaller as the card is larger, sprig over sprig.
 */
function* broad(b, name, rnd, fine = 1, dense = 1) {
  const S = SPRAY[name], half = HALF[S.leaf], g = () => rnd() + rnd() - 1, RAD = Math.PI / 180, leaves = [], bough = fine < 1, node = S.node * (bough ? fine * 1.12 / dense : 1);
  const twigs = [{ x: 0.5, y: 0, a: 0.06 * g(), l: 0.84, order: 0.5 }];
  if (bough) twigs.push(...sprigs(rnd, 16, 0.5));
  else for (const [at, ang, len] of S.side) for (const s of [-1, 1]) twigs.push({ side: true, x: 0.5, y: clamp(at + 0.04 * g() + (S.pair ? 0 : s * 0.03), 0.01, 0.9), a: s * ang * RAD * (1 + 0.12 * g()), l: len * (0.9 + 0.16 * rnd()) });
  for (const t of twigs) { // each bends up a little
    const n = Math.max(2, Math.round(t.l / node)), from = S.tuft ? 1 - S.tuft : S.bare ?? 0.16; let { x, y, a } = t, turn = rnd() < 0.5 ? 1 : -1, w = 4.4; // a line under one pixel wide would break into dashes
    for (let i = 1; i <= n; i++) {
      const s = t.l / n, u = i / n, nx = x + Math.sin(a) * s, ny = y + Math.cos(a) * s; if (inKite(nx, ny) > 0.02 || !t.side) line(b, x, y, nx, ny, w, w * 0.95); w = Math.max(3.1, w * 0.95); x = nx; y = ny; a -= 0.05 * a;
      if (u < from) continue;
      for (const side of i === n ? [0, 1, -1] : S.pair ? [1, -1] : [turn = -turn]) {
        const star = S.tuft ? 1 - 0.75 * (u - from) / S.tuft : 1, way = a + side * S.out * RAD * (0.45 + 0.55 * star) * (i === n ? 0.8 : 1) * (1 + 0.3 * g()), px = x + Math.sin(way) * S.stalk * fine, py = y + Math.cos(way) * S.stalk * fine;
        const size = S.size * fine * (0.78 + 0.44 * rnd()) * (0.92 + 0.16 * (1 - u));
        const mx = px + Math.sin(way) * size * 0.5, my = py + Math.cos(way) * size * 0.5, room = inKite(mx, my);
        if (room < size * 0.12) continue;
        leaves.push({ x, y, px, py, way, size: Math.min(size, room * 2.6), t, top: bough ? t.order + 0.4 * u : Math.hypot(mx - 0.5, my) + 0.1 * g() });
      }
    }
    yield;
  }
  leaves.sort((p, q) => p.top - q.top);
  for (const { x, y, px, py, way, size, t: { light = 1, lean: [u, v] = [0, 0] } } of leaves) {
    const l = S.lean * Math.sqrt(rnd()), r = rnd() * TAU;
    line(b, x, y, px, py, 1.6, 1.3); leaf(b, half, px, py, way, size, clamp(l * Math.cos(r) + u, -1, 1), clamp(l * Math.sin(r) + v, -1, 1), (0.5 + rnd()) * light);
    yield;
  }
}
/** Honey locust: feathers of small leaflets, two rows on each. */
function* feathers(b, rnd, fine = 1, dense = 1) {
  const g = () => rnd() + rnd() - 1, half = HALF.leaflet, all = [];
  const twigs = fine < 1 ? [{ x: 0.5, y: 0, a: 0, l: 0.8 }, ...sprigs(rnd, 11, 0.5)] : [[0.5, 0, 0, 0.72], [0.5, 0.14, -0.88, 0.48], [0.5, 0.20, 0.88, 0.45], [0.5, 0.40, -0.72, 0.36], [0.5, 0.46, 0.72, 0.32]].map(([x, y, a, l]) => ({ x, y, a, l }));
  for (const { x: x0, y: y0, a, l, light = 1, lean: [u] = [0] } of twigs) {
    line(b, x0, y0, x0 + Math.sin(a) * l, y0 + Math.cos(a) * l, 4, 3);
    for (let i = 1, n = Math.max(1, Math.round(l * dense / 0.125 / fine)); i <= n; i++) for (const s of i === n ? [-1, 0, 1] : [-1, 1]) all.push([x0 + Math.sin(a) * l * i / n, y0 + Math.cos(a) * l * i / n, a + s * (i === n ? 0.6 : 1.0) + 0.25 * g(), 0.19 * fine * (0.8 + 0.4 * rnd()), light, u]);
  }
  for (const [x, y, a, len, light, u] of all) {
    const n = 9, tone = (0.75 + 0.5 * rnd()) * light, lean = clamp(0.6 * g() + u, -0.9, 0.9); let px = x, py = y, w = a;
    for (let i = 1; i <= n; i++) {
      const s = len / n, qx = px + Math.sin(w) * s, qy = py + Math.cos(w) * s; if (inKite(qx, qy) < 0.012) break;
      line(b, px, py, qx, qy, 1.0, 1.0, 0.9); px = qx; py = qy; w += 0.03 * g();
      for (const side of [-1, 1]) leaf(b, half, px, py, w + side * 1.05, 0.036 * fine * (0.8 + 0.3 * rnd()) * (i === n ? 0.8 : 1), clamp(lean + side * 0.35, -1, 1), 0.3 * g(), tone * (0.85 + 0.3 * rnd()));
    }
    yield;
  }
}
/**
 * White pine: a brush of long needles on the end of every shoot, like the hairs of a paintbrush pressed down, with the sky between one brush and the next. A brush that reached down
 * its shoot would close to a feather, and a bough of them to a fern. `fine`: more and shorter ones.
 */
function* brushes(b, rnd, fine = 1, dense = 1) {
  const g = () => rnd() + rnd() - 1, shoots = [[0.5, 0, 0, 0.84]], ends = [], pairs = Math.round(6 * dense);
  for (let i = 0; i < pairs; i++) for (const s of [-1, 1]) { const at = lerp(0.12, 0.70, (i + 0.3 + 0.25 * s) / pairs) + 0.03 * g(); shoots.push([0.5, at, s * lerp(0.92, 0.55, at) * (1 + 0.14 * g()), lerp(0.56, 0.24, at / 0.7) * (0.9 + 0.2 * rnd())]); }
  for (const [x0, y0, a, l] of shoots) {
    line(b, x0, y0, x0 + Math.sin(a) * l, y0 + Math.cos(a) * l, a ? 2.6 : 4.2, 2); ends.push([x0, y0, a, l]);
    for (let at = l - 0.19 * fine, s = rnd() < 0.5 ? -1 : 1; at > 0.12; at -= 0.17 * fine, s = -s) { // short shoots to its sides
      const x = x0 + Math.sin(a) * at, y = y0 + Math.cos(a) * at, w = a + s * 0.75 * (1 + 0.2 * g()), m = 0.10 * fine; line(b, x, y, x + Math.sin(w) * m, y + Math.cos(w) * m, 2.2, 2); ends.push([x, y, w, m]);
    }
  }
  ends.sort(() => rnd() - 0.5);
  for (const [x0, y0, a, l] of ends) {
    const light = 0.45 + 1.1 * rnd(), from = Math.max(0, l - 0.055 * fine), lean = 0.6 * g(); // each brush has its own light
    for (let i = 0; i < 58; i++) {
      const u = i / 58, at = lerp(from, l, u), x = x0 + Math.sin(a) * at, y = y0 + Math.cos(a) * at, w = a + lerp(1.35, 0.55, u) * g() * 1.2, n = 0.125 * fine * (0.7 + 0.4 * rnd());
      let qx = x + Math.sin(w) * n, qy = y + Math.cos(w) * n; if (inKite(qx, qy) < 0.005) { qx = lerp(x, qx, 0.6); qy = lerp(y, qy, 0.6); if (inKite(qx, qy) < 0.005) continue; }
      line(b, x, y, qx, qy, 1.9, 1.1, light * (0.45 + 1.1 * rnd()), clamp(lean + 0.7 * Math.sin(w), -1, 1), 0.5 * g());
    }
    yield;
  }
}
/** Norway spruce: a fringe of twigs that hang like cords, close set with short needles, each its own length; the picture's foot is where they hang from. */
function* cords(b, rnd, fine = 1, dense = 1) {
  const g = () => rnd() + rnd() - 1, all = [], half = Math.round(6 * dense / fine), short = fine < 1 ? 0.35 : 0.62;
  for (const s of [-1, 1]) line(b, 0.5, 0, 0.5 + s * 0.36, 0.43, 4.6, 3);
  for (let i = -half; i <= half; i++) { const x = 0.5 + i * 0.068 * 6 / half + 0.015 * g(), d = Math.abs(x - 0.5); all.push([x, d * 1.16 + 0.02, 0.10 * g() - 0.25 * (x - 0.5), (1 - d * 0.9 - d * 1.16) * lerp(short, 0.98, rnd())]); }
  all.sort(() => rnd() - 0.5);
  for (const [x0, y0, a0, l] of all) {
    let x = x0, y = y0, a = a0; const n = Math.max(3, Math.round(l / 0.012)), tone = fine < 1 ? 0.45 + 1.1 * rnd() : 0.7 + 0.6 * rnd(), lean = 0.5 * g();
    for (let i = 0; i < n; i++) {
      const qx = x + Math.sin(a) * l / n, qy = y + Math.cos(a) * l / n; if (inKite(qx, qy) < 0.004) break;
      line(b, x, y, qx, qy, 3, 3, tone * 0.8, lean); x = qx; y = qy; a += 0.02 * g();
      const thin = Math.min(1, 1.5 * (1 - i / n) + 0.25);
      for (const s of [-1, 1]) for (let k = 0; k < 2; k++) { const w = a + s * (0.5 + 0.6 * rnd()), m = 0.040 * fine * (0.7 + 0.5 * rnd()) * thin; line(b, x, y, x + Math.sin(w) * m, y + Math.cos(w) * m, 2.6, 1.3, tone * (0.6 + 0.8 * rnd()), clamp(lean + 0.6 * s, -1, 1), 0.4 * g()); }
    }
    yield;
  }
}
/** Red cedar: wiry twigs with small tufts of scaly shoots all along them, each tuft with its own light, so that a card is no single leaf. */
function* plumes(b, rnd, fine = 1, dense = 1) {
  const g = () => rnd() + rnd() - 1, tufts = [], twigs = [[0.5, 0, 0.08 * g(), 0.90]];
  if (fine < 1) twigs.push(...sprigs(rnd, 17, 0.45).map(({ x, y, a, l, light }) => [x, y, a, l, light]));
  else for (let i = 0; i < 6; i++) for (const s of [-1, 1]) twigs.push([0.5, 0.05 + 0.125 * i + 0.04 * g(), s * (0.88 - 0.06 * i) * (1 + 0.18 * g()), (0.60 - 0.07 * i) * (0.78 + 0.30 * rnd())]);
  for (const [x0, y0, a0, l, light = 1] of twigs) {
    const n = Math.max(2, Math.round(l * dense / 0.064 / fine)); let x = x0, y = y0, a = a0;
    for (let i = 1; i <= n; i++) {
      const s = l / n, qx = x + Math.sin(a) * s, qy = y + Math.cos(a) * s; if (inKite(qx, qy) < 0.02) break;
      line(b, x, y, qx, qy, 4, 3); x = qx; y = qy; a += 0.12 * g() - 0.04 * a;
      if (i > n * 0.2) tufts.push([x, y, a + 1.1 * g(), 0.070 * fine * (0.7 + 0.6 * rnd()), Math.hypot(x - 0.5, y) + 0.25 * g(), light]);
    }
  }
  tufts.sort((p, q) => p[4] - q[4]);
  for (const [x, y, a, r, , light] of tufts) { // a tuft: shoots like the fingers of a hand, the upper ones light
    const tone = (0.45 + 1.1 * rnd()) * light, l = 0.75 * Math.sqrt(rnd()), t = rnd() * TAU, tx = l * Math.cos(t), ty = l * Math.sin(t);
    for (let i = 0; i < 13; i++) {
      const w = a + 1.5 * g(), m = r * (0.55 + 0.6 * rnd()), u = 0.35 * r * g(), qx = x + u + Math.sin(w) * m, qy = y + Math.cos(w) * m; if (inKite(qx, qy) < 0.004) continue;
      line(b, x + u * 0.5, y, qx, qy, fine < 1 ? 5 : 6.4, 2.6, tone * (0.7 + 0.6 * rnd()), clamp(tx + 0.4 * Math.sin(w), -1, 1), clamp(ty + 0.3 * g(), -1, 1));
    }
    yield;
  }
}

/**
 * The atlas's pictures, row by row: [kind, how it is drawn, the seed, how fine, how dense]. Each kind has two: a spray, and to its right a bough with smaller leaves
 * for the large cards, those of old trees and of a tree some way off, so that a leaf keeps its size.
 */
const PICTURES = [
  ['redmaple', broad, 3], ['redmaple', broad, 8, 0.6, 1.05], ['sugarmaple', broad, 5], ['sugarmaple', broad, 6, 0.6, 1.05],
  ['oak', broad, 2], ['oak', broad, 7, 0.6, 1.35], ['beech', broad, 1], ['beech', broad, 2, 0.6, 1.7],
  ['plane', broad, 4], ['plane', broad, 5, 0.6, 0.75], ['tulip', broad, 3], ['tulip', broad, 4, 0.6, 1],
  ['sweetgum', broad, 2], ['sweetgum', broad, 3, 0.6, 1], ['locust', feathers, 1], ['locust', feathers, 2, 0.6, 1],
  ['cherry', broad, 5], ['cherry', broad, 6, 0.6, 1.25], ['pine', brushes, 1], ['pine', brushes, 2, 0.6, 1.3],
  ['spruce', cords, 1], ['spruce', cords, 2, 0.7, 1.3], ['cedar', plumes, 1], ['cedar', plumes, 2, 0.65, 1.2],
];
/** Where in the atlas the pictures of a kind stand: [column, row] of each. */
export const cellsOf = kind => PICTURES.flatMap(([k], i) => (k === kind ? [[i % CELLS, Math.floor(i / CELLS)]] : []));

const STRIP = 48; // the board is read this many rows at a time
const BOUGH = 0.95; // large cards hide more of the dark between them than small ones do: so much darker, a crown has the same light with either (measured for all species at 55 m)
/** All pictures as light as each other: the leaves' mean tone is `light` and on the mean they lean no way, or a crown would change its light with its picture. */
function* even(b, light) {
  let n = 0, u = 0, v = 0, lo = 0.3, hi = 3; const many = new Uint32Array(256), leaf = i => b.on[i] && b.tone[i] !== TWIG, step = N * STRIP;
  for (let from = 0; from < b.on.length; from += step) { for (let i = from; i < from + step; i++) if (leaf(i)) { n++; many[b.tone[i]]++; u += b.tx[i]; v += b.ty[i]; } yield; }
  const sum = k => many.reduce((s, c, t) => s + c * clamp(t * k, 16, 255), 0); for (let i = 0; i < 14; i++) { const k = (lo + hi) / 2; if (sum(k) < 127 * light * n) lo = k; else hi = k; } // the lightest leaves are cut off at 255
  const k = (lo + hi) / 2; u /= n; v /= n;
  for (let from = 0; from < b.on.length; from += step) { for (let i = from; i < from + step; i++) if (leaf(i)) { b.tone[i] = clamp(b.tone[i] * k, 16, 255); b.tx[i] = clamp(b.tx[i] - u, -127, 127); b.ty[i] = clamp(b.ty[i] - v, -127, 127); } yield; }
}
/**
 * A picture `n` pixels square: `a` the share of each pixel that is covered, `leaf` the share that leaves cover, the rest the mean of the leaves in it: a twig between
 * them makes them no darker. A pixel is wood where twigs cover more of it than leaves.
 */
const sheet = n => ({ n, a: new Float32Array(n * n), leaf: new Float32Array(n * n), tone: new Float32Array(n * n), tx: new Float32Array(n * n), ty: new Float32Array(n * n) });
const isWood = (p, i) => p.leaf[i] < p.a[i] / 2;
/** From the board to a picture. */
function* down(b, n) {
  const o = sheet(n), k = N / n;
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      let c = 0, l = 0, t = 0, u = 0, v = 0; for (let j = 0; j < k; j++) for (let i = 0, p = (y * k + j) * N + x * k; i < k; i++, p++) if (b.on[p]) { c++; if (b.tone[p] !== TWIG) { l++; t += b.tone[p]; u += b.tx[p]; v += b.ty[p]; } }
      const i = y * n + x; o.a[i] = c / k / k; o.leaf[i] = l / k / k; if (l) { o.tone[i] = t / l; o.tx[i] = u / l; o.ty[i] = v / l; }
    }
    if (y % (STRIP / k) === 0) yield;
  }
  return o;
}
/** The next smaller picture. */
const half = p => {
  const n = p.n / 2, o = sheet(n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let c = 0, l = 0, t = 0, u = 0, v = 0; for (const j of [0, 1]) for (const i of [0, 1]) { const q = (y * 2 + j) * p.n + x * 2 + i, w = p.leaf[q]; c += p.a[q]; l += w; t += w * p.tone[q]; u += w * p.tx[q]; v += w * p.ty[q]; }
    const i = y * n + x; o.a[i] = c / 4; o.leaf[i] = l / 4; if (l) { o.tone[i] = t / l; o.tx[i] = u / l; o.ty[i] = v / l; }
  }
  return o;
};
const DOTS = []; for (let i = 0; i < 4096; i++) { const u = (i + 0.5) / 4096, v = (i * 0.618034) % 1; if (inKite(u, v) >= 0) DOTS.push(u, v); } // places all over the kite, at every place between the pixels
/** The share of the kite over CUT when a picture's alpha, `e` added, is read as the GPU reads it, between its pixels. */
export function shown(a, n, e = 0) {
  let on = 0; const at = i => clamp(a[i] + e, 0, 1);
  for (let i = 0; i < DOTS.length; i += 2) {
    const x = clamp(DOTS[i] * n - 0.5, 0, n - 1), y = clamp(DOTS[i + 1] * n - 0.5, 0, n - 1), x0 = Math.floor(x), y0 = Math.floor(y), o = y0 * n + x0, dx = x0 < n - 1 ? 1 : 0, dy = y0 < n - 1 ? n : 0;
    if (lerp(lerp(at(o), at(o + dx), x - x0), lerp(at(o + dy), at(o + dy + dx), x - x0), y - y0) > CUT) on++;
  }
  return on / (DOTS.length / 2);
}
/**
 * A smaller picture's alpha. A mean of what is there, cut at one half, would have one smooth line where the leaves of a card thin out: from some way off a
 * crown would look like a few giant leaves. So a pixel is full or empty, and as many are full, evenly scattered, as the leaves cover: what is left over at one goes to the next ones.
 */
export function scatter(a, n) {
  const b = Float32Array.from(a), out = new Float32Array(n * n);
  for (let y = 0; y < n; y++) for (let j = 0; j < n; j++) {
    const way = y % 2 ? -1 : 1, x = way > 0 ? j : n - 1 - j, i = y * n + x, on = b[i] > 0.5 ? 1 : 0, e = (b[i] - on) / 16; out[i] = on;
    const give = (dx, dy, w) => { const u = x + dx, v = y + dy; if (u >= 0 && u < n && v < n && a[v * n + u] > 0) b[v * n + u] += e * w; }; give(way, 0, 7); give(-way, 1, 3); give(0, 1, 5); give(way, 1, 1);
  }
  return out;
}
/** Raise or lower a picture's alpha until as much of it shows as of the kind's first one: a crown is as full by its boughs as by its sprays, from near and from far. */
export function keep(a, n, share) {
  let lo = -0.5, hi = 0.5; for (let i = 0; i < 9; i++) { const e = (lo + hi) / 2; if (shown(a, n, e) < share) lo = e; else hi = e; }
  return a.map(v => clamp(v + (lo + hi) / 2, 0, 1));
}
/** A smaller picture's light and dark, and how its leaves lean: each as far from the mean as in the first one, or a crown some way off would be flat. */
function lively(p, first) {
  const spread = (q, key) => { let n = 0, m = 0, v = 0; for (let i = 0; i < q.a.length; i++) if (q.a[i] > 0.25 && !isWood(q, i)) { n++; m += q[key][i]; v += q[key][i] ** 2; } m /= n; return [m, Math.sqrt(Math.max(1, v / n - m * m))]; };
  for (const key of ['tone', 'tx', 'ty']) { const [m, s] = spread(p, key), k = Math.min(2.5, spread(first, key)[1] / s); for (let i = 0; i < p.a.length; i++) if (p.leaf[i]) p[key][i] = key === 'tone' ? clamp(m + (p.tone[i] - m) * k, 16, 255) : clamp(p[key][i] * k, -127, 127); }
}
/** Colour for the pixels with no leaf in them, from the smaller pictures, or the edges of the leaves would darken when read between pixels. */
function spread(levels) {
  for (let l = levels.length - 2; l >= 0; l--) { const p = levels[l], q = levels[l + 1]; for (let i = 0; i < p.a.length; i++) if (!p.leaf[i]) { const j = Math.floor(Math.floor(i / p.n) / 2) * q.n + Math.floor((i % p.n) / 2); p.tone[i] = q.tone[j]; p.tx[i] = q.tx[j]; p.ty[i] = q.ty[j]; } }
}
/**
 * Draw the atlas. A generator: it stops after every leaf or so, a few milliseconds. Returns { width, height, levels, share }: `levels` its sizes, the largest first, each
 * a Uint8Array of RGBA rows from the bottom up. Red and green: how a leaf leans to the side and up (128 not at all). Blue: its light and
 * dark (128 the mean; under 12 wood). Alpha: over CUT there is a leaf. `share`: by kind, how much of the kite the leaves of each picture cover as drawn; all are brought to the first.
 */
export function* leafAtlas() {
  const width = CELL * CELLS, height = CELL * LINES, levels = Array.from({ length: LEVELS }, (_, l) => new Uint8Array((width >> l) * (height >> l) * 4)), share = {}, b = board();
  for (const [at, [kind, draw, seed, fine, dense]] of PICTURES.entries()) {
    b.on.fill(0); yield* draw(b, ...(draw === broad ? [kind] : []), random(seed * 7919 + kind.length), fine, dense);
    yield* even(b, fine ? BOUGH : 1); const pics = [yield* down(b, CELL)]; yield; while (pics.length < LEVELS) pics.push(half(pics.at(-1)));
    (share[kind] ??= []).push(shown(pics[0].a, CELL)); yield;
    for (const p of pics.slice(1)) lively(p, pics[0]); yield;
    spread(pics); // the smallest has no empty pixel, or the leaves' mean does for it
    for (const [l, p] of pics.entries()) {
      const alpha = l || share[kind].length > 1 ? keep(l > 1 ? scatter(p.a, p.n) : p.a, p.n, share[kind][0]) : p.a, w = width >> l, x0 = (at % CELLS) * p.n, y0 = Math.floor(at / CELLS) * p.n; yield;
      for (let y = 0; y < p.n; y++) for (let x = 0; x < p.n; x++) {
        const i = y * p.n + x, o = ((y0 + y) * w + x0 + x) * 4;
        levels[l][o] = Math.round(128 + clamp(p.tx[i], -127, 127)); levels[l][o + 1] = Math.round(128 + clamp(p.ty[i], -127, 127)); levels[l][o + 2] = p.a[i] && isWood(p, i) ? 0 : Math.round(p.tone[i]); levels[l][o + 3] = Math.round(255 * alpha[i]);
      }
    }
    yield;
  }
  return { width, height, levels, share };
}
