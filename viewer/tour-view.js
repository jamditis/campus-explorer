// Where the tour looks at a stop from (viewer/tour.js loads it when a tour that asks for it starts): before the side of the building that
// faces its street, as far off as its size asks for, low, and where nothing stands between.
import * as THREE from 'three';
import { goalsFor } from './route-math.js';
import { BASE_FOV } from './shot-math.js';

const DEG = Math.PI / 180;
const SOUTHWEST = 225; // for a place without a side, and as the campus's tour looks
const RISES = [16, 22, 29, 37], TURNS = [0, 20, -20, 40, -40]; // degrees: over the middle of the place, and off its side
const LOW_RAYS = [[-0.5, -0.5], [0, -0.5], [0.5, -0.5], [-0.25, -0.8], [0.25, -0.8]]; // shares of half the picture, for what stands before the place
// shares of the distance, and what it costs to come nearer. An upright picture is taken from farther off, so more stands before the place: it may lose the sides of the place to come before that
const WIDE = { shares: [1, 0.8], price: 4, rays: LOW_RAYS }, UPRIGHT = { shares: [1, 0.8, 0.65, 0.5], price: 2, rays: [...LOW_RAYS, [-0.6, -0.75], [0.6, -0.75]] };
const CLOSE = 0.5, CROWN = 0.4; // a crown within this share of the way to the place is large in the picture; and how much it counts beside a wall
const WALL_M = 3; // metres over the ground: a building, no step or car
const LEAST_M = 30, MOST_M = 150, STEEPLE = 2.5; // metres; and how many times its radius a place counts as high at the most (a mast)

// Stops whose own spot shows more than the rule finds, chosen by looking: `at`, what the camera turns round; the `side` it stands on in the middle of its turn
// (degrees from north), its `rise` (degrees) and how `far` off (m)
export const SPOTS = {
  'Bloomfield station': { at: [-212, 46, 7465], side: 74, rise: 20, far: 34 }, // before the garage, over the street
  'Six Points': { at: [-21, 41, 7395], side: 218, rise: 24, far: 58 }, // over the roofs that a lower camera flies through on its way
  'Seibert Hall': { at: [72, 46, 7188.8], side: 235, rise: 25, far: 60 }, // the whole house with both doors, past the trees before its front
  'Bloomfield Public Library': { at: [-44.3, 43.5, 7040.2], side: 98, rise: 12, far: 14 }, // on the plaza, before its trees
  'Bloomfield Town Green': { at: [49, 43, 7010], side: 50, rise: 9, far: 70 }, // from over the street beside it, where no crown is close
  'Bloomfield High School': { at: [6, 51, 6738], side: 90, rise: 15, far: 76 }, // its front with the name, from before the church
  'Red Hawk Deck': { at: [-286.4, 134, 8.3], side: 204, rise: 22, far: 114 }, // as the rule finds it: the first stop, and working it out kept the camera waiting for 3 to 7 s
  'Memorial Auditorium': { at: [64.3, 149, -101.1], side: 305, rise: 18, far: 82 }, // its round front, over the lawn
  'NJ Transit Deck': { at: [-44, 116, -1054], side: 5, rise: 12, far: 95 }, // the clock tower, the station and the tracks with it, from over the platform
};
// The same for an upright picture, as on a phone, which cuts the sides: the entrance stays in it during the whole turn
export const UPRIGHT_SPOTS = {
  'Alexander Kasser Theater': { at: [-216, 134, 27], side: 104, rise: 17, far: 100 }, // with its whole name
  'Memorial Auditorium': { at: [60, 147, -95], side: 312, rise: 16, far: 95 },
  'Montclair State University Ice Arena': { at: [-102.5, 114, -642.5], side: 205, rise: 14, far: 85 }, // less of its white roof
  'Bloomfield Municipal Building': { at: [156, 45, 7590], side: 318, rise: 18, far: 58 }, // past the corner of the post office
  'Bloomfield High School': { at: [-12, 50, 6713], side: 93, rise: 16, far: 125 }, // the old building with its steps
};

/** The side a place shows to its street, degrees from north: to `foot`, the point of the street before it, or to where its mapped entrances lie. Null when nothing says so. */
export function sideOf(place, graph = null) {
  const to = (x, z) => { const dx = x - place.x, dz = z - place.z, far = Math.hypot(dx, dz) || 1; return [dx / far, dz / far]; };
  const ways = place.foot ? [to(place.foot.x, place.foot.z)] : graph ? goalsFor(graph, place).filter(o => o.mapped).map(o => to(graph.x[o.node], graph.z[o.node])) : [];
  const x = ways.reduce((n, w) => n + w[0], 0), z = ways.reduce((n, w) => n + w[1], 0);
  return ways.length && Math.hypot(x, z) > ways.length * 0.3 ? (Math.atan2(x, -z) / DEG + 360) % 360 : null;
}

/** A first guess at the view of a stop, for a place whose ground is not in yet: as far off as from the south-west, but from its own side. */
export function roughView(app, place, sweep = 0) {
  const { position, target } = app.placePose(place, 'southwest'), side = sideOf(place, app.route.graph); if (side === null) return { position, target };
  const flat = Math.hypot(position.x - target.x, position.z - target.z), b = (side + sweep / 2) * DEG;
  return { position: new THREE.Vector3(target.x + Math.sin(b) * flat, position.y, target.z - Math.cos(b) * flat), target };
}

/** How far off (m) a place of radius `r` and height `high` fills a picture of this shape. An upright picture cuts the sides of a wide one. */
export function distanceFor(r, high, aspect) {
  const up = Math.tan(BASE_FOV / 2 * DEG), across = up * Math.min(1.6, Math.max(0.6, aspect));
  return Math.min(MOST_M, Math.max(LEAST_M, r * 0.6 + Math.max(1.15 * r / across, 0.7 * high / up)));
}

/** How far along `dir` from `p` a tree of `trees` ({ c, s }: middle and half-size) begins: 0 in one, Infinity without one. */
function treeAt(trees, p, dir) {
  let best = Infinity;
  for (const { c, s } of trees) {
    const ox = (p.x - c.x) / s.x, oy = (p.y - c.y) / s.y, oz = (p.z - c.z) / s.z, dx = dir.x / s.x, dy = dir.y / s.y, dz = dir.z / s.z;
    const k = ox * ox + oy * oy + oz * oz - 1; if (k <= 0) return 0;
    const a = dx * dx + dy * dy + dz * dz, b = ox * dx + oy * dy + oz * dz, root = b * b - a * k, t = root < 0 ? -1 : (-b - Math.sqrt(root)) / a;
    if (t > 0 && t < best) best = t;
  }
  return best;
}

/**
 * The view of `place` at the start of a stop that turns the camera by `sweep` degrees round it: { position, target }. Null where its ground is not in yet.
 * It is worked out in pieces, so that the page goes on.
 */
export async function frameStop(app, place, sweep = 0) {
  const { world, limit } = app, { r = 20, foot } = place, spot = (app.camera?.aspect < 1 && UPRIGHT_SPOTS[place.name]) || SPOTS[place.name]; let { x, z } = place; // x, z: what the camera turns round
  if (spot) {
    const target = new THREE.Vector3(...spot.at), flat = spot.far * Math.cos(spot.rise * DEG), b = (spot.side + sweep / 2) * DEG;
    return { position: new THREE.Vector3(target.x + Math.sin(b) * flat, target.y + spot.far * Math.sin(spot.rise * DEG), target.z - Math.cos(b) * flat), target };
  }
  await app.landing.bring(); // the paths, for the entrances
  const side = sideOf(place, app.route.graph) ?? SOUTHWEST, at = (bearing, m) => ({ x: x + Math.sin(bearing * DEG) * m, z: z - Math.cos(bearing * DEG) * m });
  const before = at(side, r + 40);
  // the ground under it and before it, by name: a phone's small ring leaves it for the flight, and then the camera arrives at a guess and moves again
  if (!world.isReady(x, z) || !world.isReady(before.x, before.z)) { world.prioritize(before.x, before.z); world.prioritize(x, z); return null; }
  await world.warm(x, z, r + 10); await world.warm(before.x, before.z, 60);
  let face = r * 0.9; // from there to the front
  if (foot && place.floor !== undefined) { // a long church has its middle far behind its front: from the street to the first wall, and a little in
    const deep = Math.hypot(foot.x - x, foot.z - z); let m = deep; while (m > 0 && !(world.topAt(at(side, m).x, at(side, m).z)?.y > place.floor + WALL_M)) m--;
    if (m > 0) { face = Math.min(m, r * 0.5); ({ x, z } = at(side, m - face)); }
  }
  const step = Math.max(1.5, r / 6); let top = -Infinity, low = place.floor ?? Infinity;
  for (let dx = -r; dx <= r; dx += step) for (let dz = -r; dz <= r; dz += step) {
    if (Math.hypot(dx, dz) > r) continue;
    const y = world.topAt(x + dx, z + dz)?.y; if (y === undefined) continue;
    top = Math.max(top, y); if (place.floor === undefined) low = Math.min(low, world.groundsAt(x + dx, z + dz).at(-1) ?? y);
  }
  if (top < low || !isFinite(low)) return null;
  const high = Math.min(top - low, r * STEEPLE), far = distanceFor(r, high, app.camera.aspect), target = new THREE.Vector3(x, low + high * 0.45, z);
  const trees = (app.treesNear?.(x, z, far + 20) ?? []), eye = new THREE.Vector3(), to = new THREE.Vector3(), dir = new THREE.Vector3();
  const from = (bearing, rise, m) => { const flat = at(bearing, m * Math.cos(rise * DEG)); return new THREE.Vector3(flat.x, target.y + m * Math.sin(rise * DEG), flat.z); };
  const shape = app.camera.aspect < 1 ? UPRIGHT : WIDE, lens = app.camera.clone(); lens.fov = BASE_FOV; lens.updateProjectionMatrix();
  /** The share of the picture's lower half from `p` that a roof, a wall or the crown of a tree close to the camera takes. */
  const filled = p => {
    lens.position.copy(p); lens.lookAt(target); lens.updateMatrixWorld(); const reach = p.distanceTo(target) - face - 3;
    let n = 0;
    for (const [a, b] of shape.rays) {
      dir.set(a, b, 0.5).unproject(lens).sub(p).normalize(); const hit = world.raycast(p, dir, reach);
      n += hit && p.y + dir.y * hit.distance > low + WALL_M ? 1 : treeAt(trees, p, dir) < reach * CLOSE ? CROWN : 0;
    }
    return n / shape.rays.length;
  };
  /** The share of the place's front that something hides from `p`. */
  const hidden = (p, bearing) => {
    let n = 0; eye.copy(p); const near = at(bearing, face + 0.5), ax = Math.cos(bearing * DEG), az = Math.sin(bearing * DEG);
    for (const across of [-0.6, 0, 0.6]) for (const up of [0.2, 0.5, 0.85]) {
      to.set(near.x + ax * r * across, low + Math.max(2, high * up), near.z + az * r * across); const m = to.distanceTo(eye) - 2; dir.copy(to).sub(eye).normalize();
      if (world.raycast(eye, dir, m) || treeAt(trees, eye, dir) < m) n++;
    }
    return n / 9;
  };
  // the camera looks from the whole arc, and a tree can stand before its middle only; the middle and the ends first: most of the bad ones go there
  const ends = sweep ? [0.5, 0.25, 0, -0.25, -0.5].map(a => a * sweep) : [0], order = sweep ? [2, 0, 4, 1, 3] : [0];
  // every way to look with what it costs by itself, the cheapest first: once that alone is dearer than the best one found, none that follows can be better
  const ways = RISES.flatMap((rise, i) => shape.shares.flatMap(near => TURNS.map(turn => ({ rise, near, turn, asked: Math.abs(turn) / 40 + i * 0.7 + (1 - near) * shape.price })))).sort((a, b) => a.asked - b.asked);
  let best = null;
  for (const { rise, near, turn, asked } of ways) {
    if (best && asked >= best.cost) break;
    const eyes = ends.map(a => from(side + turn + a, rise, far * near));
    if (limit && eyes.some(p => p.x < limit.x0 || p.x > limit.x1 || p.z < limit.z0 || p.z > limit.z1)) continue;
    let worst = 0, most = 0, cost = asked; // the moment of the turn in which the place is seen worst counts
    for (const k of order) { worst = Math.max(worst, hidden(eyes[k], side + turn + ends[k])); most = Math.max(most, filled(eyes[k])); cost = asked + worst * 4 + most * 6; if (best && cost >= best.cost) break; }
    if (!best || cost < best.cost) best = { cost, position: eyes[0] };
    await new Promise(done => setTimeout(done)); // one at a time: a phone draws between two
  }
  return best && { position: best.position, target };
}
