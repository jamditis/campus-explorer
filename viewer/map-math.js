// Pure maths of the drawn small map (viewer/map-draw.js): how much of the ground it shows, world <-> map, what lies outside
// it, and which names fit. No three, no DOM.

/** Metres across the map: a street block on foot, more with the height, and never so much that a hall is a dot. */
export const SPAN = { walk: 200, least: 260, most: 900 };
export function drawnSpan(mode, away, { walk, least, most } = SPAN) {
  if (mode === 'walk') return walk;
  return Math.min(most, Math.max(least, (Number.isFinite(away) ? away : 0) * 0.9));
}

/** The map as a camera: world (x, z) at its anchor (ax, ay: shares of its width and height), `k` pixels a metre, turned by `turn` radians (0: north up). */
export function mapView({ x, z, span, w, h, turn = 0, ax = 0.5, ay = 0.5 }) {
  const k = w / span, c = Math.cos(turn), s = Math.sin(turn), ox = ax * w, oy = ay * h;
  return {
    x, z, k, w, h, turn, ox, oy,
    /** For canvas setTransform: metres to pixels. */
    matrix: [c * k, s * k, -s * k, c * k, ox - (c * x - s * z) * k, oy - (s * x + c * z) * k],
    to(px, pz) { const dx = px - x, dz = pz - z; return [ox + (c * dx - s * dz) * k, oy + (s * dx + c * dz) * k]; },
    from(u, v) { const a = (u - ox) / k, b = (v - oy) / k; return { x: x + c * a + s * b, z: z - s * a + c * b }; },
    /** The world box that holds all of the map. */
    get bounds() {
      const all = [[0, 0], [w, 0], [0, h], [w, h]].map(([u, v]) => this.from(u, v));
      return [Math.min(...all.map(p => p.x)), Math.min(...all.map(p => p.z)), Math.max(...all.map(p => p.x)), Math.max(...all.map(p => p.z))];
    },
  };
}

/** Where a thing at map point (u, v) is shown: there, or for one outside at the rim on the way to it, with `out` and the `angle` to it. `round`: the map is a circle. */
export function atRim([u, v], { w, h, ox, oy }, margin, round = false) {
  const dx = u - ox, dy = v - oy;
  if (round) {
    const cx = w / 2, cy = h / 2, r = Math.min(w, h) / 2 - margin;
    if (Math.hypot(u - cx, v - cy) <= r) return { u, v, out: false, angle: 0 };
    // the ray from the visitor's own place to the circle
    const fx = ox - cx, fy = oy - cy, a = dx * dx + dy * dy, b = 2 * (fx * dx + fy * dy), c = fx * fx + fy * fy - r * r;
    const t = (-b + Math.sqrt(Math.max(0, b * b - 4 * a * c))) / (2 * a);
    return { u: ox + dx * t, v: oy + dy * t, out: true, angle: Math.atan2(dy, dx) };
  }
  if (u >= margin && u <= w - margin && v >= margin && v <= h - margin) return { u, v, out: false, angle: 0 };
  const side = (d, at, far) => (d > 0 ? (far - margin - at) / d : d < 0 ? (margin - at) / d : Infinity);
  const t = Math.min(side(dx, ox, w), side(dy, oy, h));
  return { u: ox + dx * t, v: oy + dy * t, out: true, angle: Math.atan2(dy, dx) };
}

/** A set of taken boxes: `take(...boxes)`, each [x0, y0, x1, y1], keeps them and is true where nothing else stands in any of them. */
export function room(taken = []) {
  return { take(...boxes) {
    if (boxes.some(([x0, y0, x1, y1]) => taken.some(b => x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]))) return false;
    taken.push(...boxes); return true;
  } };
}

const KINDS = [
  ['train', /station/i, p => p.kind === 'station'], ['book', /library/i], ['church', /church|catholic|chapel/i], ['care', /health|clinic|fire head|police/i],
  ['stage', /theat|auditorium|arts center/i], ['ball', /stadium|field\b|arena|recreation|panzer|gymnasium|courts/i, p => p.kind === 'sports'],
  ['food', /diner|kitchen|dante|student center$/i], ['museum', /museum/i], ['parking', /^lot|deck$|carparc/i, p => p.kind === 'parking'],
];
/** What picture stands for a place, or null: most halls have none. */
export const iconOf = p => KINDS.find(([, words, own]) => own?.(p) || words.test(p.name))?.[0] ?? null;
