// Pure maths of the small map (viewer/map-draw.js): its colours, how much of the ground it shows, world <-> map, what lies
// outside it, and which names fit. No three, no DOM.

/**
 * The map's colours by day and by night, each chosen for itself. No red: that is the visitor's arrow (style.css `.hud-arrow`).
 * By day a light map with dark blocks, streets in white with an edge; by night a dark one with light streets.
 */
export const COLOURS = {
  day: {
    ground: '#eef0f2', campus: '#e3e7eb', green: ['#cfe0c4', '#bdd3b1', '#c3dbc6'], water: '#8cc0de', road: '#ffffff', main: '#ffd166', edge: '#737c87', walk: '#ffffff', walkEdge: '#aab2bb',
    rail: '#5f6670', other: '#c5ccd4', own: '#73859c', text: '#1c1d1f', halo: '#ffffff', icon: '#2b4a6b', iconInk: '#ffffff', warm: '255,126,28',
  },
  night: {
    ground: '#141920', campus: '#1c242e', green: ['#1d3a2d', '#183226', '#234637'], water: '#2d6e99', road: '#c3ccd8', main: '#dcb455', edge: '#0a0d11', walk: '#66727f', walkEdge: null,
    rail: '#8793a1', other: '#33404f', own: '#6f839c', text: '#ffffff', halo: '#0a0d11', icon: '#dfe7f0', iconInk: '#141920', warm: '255,158,66',
  },
};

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

/** The angle that turns the map so that `heading` (radians from the map's north, clockwise) points up; with `still`, north stays up. */
export const turnOf = (heading, still) => (still ? 0 : -heading);

/** Where a thing at map point (u, v) is shown: there, or for one outside at the rim of the round map on the way to it from the visitor, with `out` and the `angle` to it. */
export function atRim([u, v], { w, h, ox, oy }, margin) {
  const cx = w / 2, cy = h / 2, r = Math.min(w, h) / 2 - margin;
  if (Math.hypot(u - cx, v - cy) <= r) return { u, v, out: false, angle: 0 };
  // the ray from the visitor's own place to the circle
  const dx = u - ox, dy = v - oy, fx = ox - cx, fy = oy - cy, a = dx * dx + dy * dy, b = 2 * (fx * dx + fy * dy), c = fx * fx + fy * fy - r * r;
  const t = (-b + Math.sqrt(Math.max(0, b * b - 4 * a * c))) / (2 * a);
  return { u: ox + dx * t, v: oy + dy * t, out: true, angle: Math.atan2(dy, dx) };
}
/** Whether the box [x0, y0, x1, y1] lies whole in the round map, `margin` from its rim. */
export function inRound([x0, y0, x1, y1], { w, h }, margin = 0) {
  const r = Math.min(w, h) / 2 - margin;
  return Math.hypot(Math.max(Math.abs(x0 - w / 2), Math.abs(x1 - w / 2)), Math.max(Math.abs(y0 - h / 2), Math.abs(y1 - h / 2))) <= r;
}

/** Whether (x, z) lies in the outline `ring` ([[x, z], ...]). */
export function within(ring, x, z) {
  let yes = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[i], [bx, bz] = ring[j];
    if (az > z !== bz > z && x < (bx - ax) * (z - az) / (bz - az) + ax) yes = !yes;
  }
  return yes;
}
/** Metres from (x, z) to the piece from a to b. */
export function pieceAway([ax, az], [bx, bz], x, z) {
  const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(ax + dx * t - x, az + dz * t - z);
}
/** Metres from (x, z) to the walls of the outline `ring`, 0 inside it. */
export const wallAway = (ring, x, z) => (within(ring, x, z) ? 0 : Math.min(...ring.map((p, i) => pieceAway(p, ring[(i + 1) % ring.length], x, z))));

/** The box [x0, z0, x1, z1] round the outline `ring`, and metres from (x, z) to a box, 0 inside it. */
export const boxOf = ring => ring.reduce(([a, b, c, d], [x, z]) => [Math.min(a, x), Math.min(b, z), Math.max(c, x), Math.max(d, z)], [Infinity, Infinity, -Infinity, -Infinity]);
export const boxAway = ([x0, z0, x1, z1], x, z) => Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(z0 - z, 0, z - z1));

const BESIDE = 6; // metres from a building's point to its outline, when the point is just outside
/** The outline of each place that has one, as [{ p, ring }]: the one its point lies in, or for a building the nearest within BESIDE that no place's point lies in. */
export function outlines(places, rings) {
  const boxes = new Map(rings.map(r => [r, boxOf(r)])), near = (r, p, far = 0) => boxAway(boxes.get(r), p.x, p.z) <= far; // a town has thousands of pairs, and nearly all are far apart
  const found = places.map(p => ({ p, ring: rings.find(r => near(r, p) && within(r, p.x, p.z)) })), taken = new Set(found.map(f => f.ring));
  for (const f of found) {
    if (f.ring || f.p.kind !== 'building') continue;
    let best = BESIDE;
    for (const r of rings) { const d = taken.has(r) || !near(r, f.p, BESIDE) ? Infinity : wallAway(r, f.p.x, f.p.z); if (d < best) { best = d; f.ring = r; } }
  }
  return found.filter(f => f.ring);
}

/** A set of taken boxes: `take(...boxes)`, each [x0, y0, x1, y1], keeps them and is true where nothing else stands in any of them. */
export function room(taken = []) {
  return { take(...boxes) {
    if (boxes.some(([x0, y0, x1, y1]) => taken.some(b => x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]))) return false;
    taken.push(...boxes); return true;
  } };
}

const KINDS = [
  ['train', null, p => p.kind === 'station'], ['book', /library/i], ['church', /church/i], ['school', /\bschool$/i], ['park', null, p => p.kind === 'landmark' && (p.tags?.leisure === 'park' || p.tags?.alt_name === 'park')], ['stage', /theat|auditorium|arts center/i],
  ['ball', /stadium|\bfield\b|arena|recreation|panzer|gymnasium|courts/i, p => p.kind === 'sports'], ['food', /diner|kitchen|dante|student center$/i],
];
/** What picture stands for a place, or null: most halls have none. */
export const iconOf = p => KINDS.find(([, words, own]) => own?.(p) || words?.test(p.name))?.[0] ?? null;
