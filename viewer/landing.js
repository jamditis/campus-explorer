// Where a walker stands who is put down somewhere: by a press on the small map, by a search, by a view from above, by a link, by
// follow me. One rule (`spot`) for all: open ground is taken as it is; a building without rooms leads to the public walk before
// it, seen from there; a spot that is shut in by walls counts as a building. A place someone chose: before its front door, where one is
// known; else, on the campus, the way to its entrance.
import * as THREE from 'three';
import { goalsFor, approach } from './route-math.js';
import { FAN, glance, SEE_M, shutIn, shutInSteps, WALKS_M, walksNear } from './landing-math.js';
import { inBlock, inRing, inVolume, isDeck, keepAim, openGroundNear, roofed, standY } from './rooms-math.js';

const UNDER = 1.2; // metres over the camera's storey that still count as its floor (player.js teleport reads from there)
const PAVED = /pav|walk|path|plaza|platform|terrace|steps/i; // materials of the campus and the town
const WALK = /walk|paver|terrace|^SW_concrete_(base|worn_base|[\da-f]{6})$/i; // what a street's sidewalk is made of
const CLOSE_M = 40; // metres from its street: a house farther back has a drive of its own
const BRIDGE = /road|asphalt|walk|lane|bridge|SW_coat/i, ROOF = /roof|rubber/i; // the top of a bridge is a way, not a roof (a roof can be of asphalt, or have a walkway's mats)
const WAY = /platform|station|track|ballast|walk_squares/i; // a station's floors, stairs and tracks, and a sidewalk: a way that goes on under what is over it
const NEAR_M = 3.3; // metres: before an address on a narrow walk a little less will do, so that the eye stays on its own front
const SEEN_M = 24; // metres: from no farther away than this
const STEP_M = 2, FAR_M = 60, BEARINGS = 24;
const LOOKED = 90; // spots on the walks that are looked at before the nearest open ground is taken
const WAIT_MS = 4000; // a fetch that hangs gives no sign of it; 51 KB need about 1 s on a line of 400 kbit/s
const EYE = 1.65, LOW_M = 5; // metres: the eye over the ground; an awning or a porch no higher than this over it hides the view
const PIECE_MS = 10; // milliseconds of searching between two chances for a picture: a yard without a way out takes 0.3 s on a desktop
const NUDGE = 0.05; // metres: a ray straight down on the line between two squares can miss both
const DOOR_M = [9, 7, 11, 6, 13], DOOR_TURNS = [0, 0.35, -0.35]; // metres before a known door, and radians to a side of the way it faces (20 degrees)
const BACK_M = [18, 15, 12, 9, 7], BACK_TURNS = [0, 0.3, -0.3, 0.6, -0.6]; // metres from a door that somebody who comes by train sees first, and radians to a side
const NEAR_DOOR_M = 12; // nearer than this a walk's end (route-math.js approach) shows the door and little of the building; so does one in an arcade or under a roof, however far
const CLEAR_M = 4; // metres: no wall nearer than this between a visitor and the door

/** What the search `steps` (a generator) finds, in pieces of PIECE_MS: the page draws and hears the visitor between them. */
async function inPieces(steps) {
  for (let from = performance.now(); ;) {
    const { done, value } = steps.next(); if (done) return value;
    if (performance.now() - from > PIECE_MS) { await new Promise(r => setTimeout(r)); from = performance.now(); }
  }
}

export function createLanding(app) {
  const { world, camera } = app;
  const _eye = new THREE.Vector3(), _to = new THREE.Vector3();
  let chosen = null; // the last place a move went to
  /** The walking paths of the place that is shown (route.js): in, or null. `bring` asks for them, and is done when they are in, did not come, or let a visitor wait for WAIT_MS. */
  const graph = () => app.route.graph;
  const bring = () => { let t; return Promise.race([app.route.loadGraph(), new Promise(r => { t = setTimeout(r, WAIT_MS); })]).finally(() => clearTimeout(t)); };
  app.on('place', ({ place }) => { chosen = place; bring(); }); // the paths are in by the end of the flight
  app.on('mode', ({ mode }) => { if (mode === 'walk') bring(); });
  app.on('away', () => { chosen = null; });
  const volumes = () => app.away ? [] : app.rooms?.volumes ?? [];

  /** The place the orbit view circles because someone chose it, or null once they have moved on. */
  function here(at) { return chosen && chosen.kind !== 'room' && Math.hypot(chosen.x - at.x, chosen.z - at.z) < 2 ? chosen : null; }
  /** Whether (x, z) under height `y` (null: from the sky) is the top of a building. A bridge, a deck's level or a storey of a building with rooms is not. */
  function onRoof(x, z, y, { decks = true } = {}) {
    const top = world.topAt(x, z)?.mat ?? ''; if (decks && isDeck(world.topAt(x, z)) || BRIDGE.test(top) && !ROOF.test(top)) return false;
    const all = world.groundsAt(x, z), under = all.filter(h => y === null || h <= y + UNDER);
    const low = ROOF.test(top) && under.length === all.length; // a porch's or a shed's roof, no storey over the ground
    return (roofed(under) || low) && !(under.length < all.length && volumes().some(v => inRing(v.ring, x, z)));
  }
  /**
   * The nearest spot round (x, z), ring by ring, with `clear` metres of open ground between it and the wall and nothing
   * right before the eyes: on paving (`made`: of what), else (`plain`) on any ground. `turn`: how far from the camera's side, radians.
   * `below`: no higher than this, so that a station in a cutting is not seen from the street over it.
   */
  function around(x, z, { clear, turn, far = FAR_M, plain = false, below = Infinity, made = PAVED }) {
    const open = Array(BEARINGS).fill(0), side = Math.atan2(camera.position.x - x, z - camera.position.z); let other = null; // open: metres of open ground up to this ring, for each bearing
    for (let r = STEP_M; r <= far; r += STEP_M) for (let i = 0; i < BEARINGS; i++) {
      const a = i / BEARINGS * 2 * Math.PI; if (Math.abs(Math.atan2(Math.sin(a - side), Math.cos(a - side))) > turn) continue;
      const px = x + Math.sin(a) * r, pz = z - Math.cos(a) * r, lies = world.groundsAt(px, pz);
      open[i] = lies.length && lies[0] <= below && !roofed(lies) ? open[i] + STEP_M : 0; if (open[i] < clear) continue;
      const paved = made.test(world.topAt(px, pz)?.mat); if (!paved && (!plain || other)) continue;
      if (world.raycast(_eye.set(px, lies[0] + 1.6, pz), _to.set(x - px, 0, z - pz).normalize(), SEE_M)) continue;
      if (paved) return { x: px, z: pz };
      other = { x: px, z: pz };
    }
    return other;
  }
  /** The highest ground from which a place with its floor at this height is looked at: a station in a cutting is not seen from the street over it. */
  const storey = floor => (Number.isFinite(floor) ? floor + 2 : Infinity);
  /** A spot from which the building at (x, z) can be seen: on the side the camera looks at, if there is one with room. */
  function beside(x, z, floor) {
    const below = storey(floor);
    const at = around(x, z, { clear: 8, turn: Math.PI / 3, far: 36, below }) ?? around(x, z, { clear: 4, turn: Math.PI, plain: true, below }) ?? openGroundNear(x, z, (px, pz) => world.groundsAt(px, pz));
    return at && { x: at.x, z: at.z, face: { x, z } };
  }
  /**
   * Before what stands on a street (viewer/search.json: `foot`, the point of the street nearest to it), looking at it: on
   * the sidewalk on its side, else at the edge of the street. A street or a corner is its own foot: on the walk beside it.
   */
  function before({ x, z, foot, floor }) {
    const dx = x - foot.x, dz = z - foot.z, far = Math.hypot(dx, dz); if (far > CLOSE_M) return beside(x, z, floor);
    const at = m => ({ x: foot.x + dx / far * m, z: foot.z + dz / far * m }), open = p => { const lies = world.groundsAt(p.x, p.z); return lies.length > 0 && !roofed(lies); };
    if (far < 3) { const walk = around(x, z, { clear: STEP_M, turn: Math.PI, far: 20, made: WALK }); return walk ? { ...walk, face: { x, z } } : open({ x, z }) ? { x, z, face: null } : beside(x, z, floor); }
    let edge = null;
    for (let m = Math.max(2, Math.ceil(far) - SEEN_M); m < far - 1; m++) { // from the middle of the street, or from where the house is in view, to the wall
      const p = at(m); if (!open(p)) { if (edge) break; continue; }
      if (WALK.test(world.topAt(p.x, p.z)?.mat)) return { ...p, face: { x, z } };
      if (m <= 5 || !edge) edge = p;
    }
    return edge ? { ...edge, face: { x, z } } : beside(x, z, floor);
  }
  const ray = (x, y, z, dx, dz, far) => world.raycast(_eye.set(x, y, z), _to.set(dx, 0, dz).normalize(), far, { glass: true })?.distance ?? far; // a shop's window is as near as its wall
  const solid = { ground: (x, z, from) => world.groundAt(x, z, from) ?? world.groundAt(x + NUDGE, z + NUDGE, from), wall: (x, y, z, dx, dz) => ray(x, y, z, dx, dz, 1.3) < 1.3 };
  /** In a room one can go into: of the campus, or one of Bloomfield's that stands. */
  const inRoom = (x, y, z) => volumes().some(v => inVolume(v, x, y + 1, z) && !inBlock(v, x, y, z)) || !!app.smallRooms?.rooms.some(r => !r.open && inVolume(r, x, y + 1, z));
  /** A spot at (x, z) with the building at (bx, bz) before it: { x, z, face, shows }, `shows`: its front is in the picture, or null where a walker sees a wall alone, or stands on or under something. */
  function seen(x, z, bx, bz, { want, below = Infinity } = {}) {
    const lies = world.groundsAt(x, z); if (!lies.length || lies[0] > below || roofed(lies) || onRoof(x, z, null) || world.raycast(_eye.set(x, lies[0] + EYE, z), _to.set(0, 1, 0), LOW_M)) return null;
    const at = Math.atan2(bx - x, z - bz), { turn, clear, front: shows } = glance(t => [-FAN, 0, FAN].map(f => ray(x, lies[0] + EYE, z, Math.sin(at + t + f), -Math.cos(at + t + f), 30)), want); if (clear < Math.min(want ?? SEE_M, SEE_M)) return null;
    return { x, z, shows, face: { x: x + 10 * Math.sin(at + turn), z: z - 10 * Math.cos(at + turn) } };
  }
  /** Whether the first wall from (x, z) toward (bx, bz) is that of the building there: behind it is no more open ground. */
  function first(x, z, bx, bz) {
    const g = world.groundAt(x, z), far = Math.hypot(bx - x, bz - z), ux = (bx - x) / far, uz = (bz - z) / far;
    for (let m = ray(x, g + EYE, z, ux, uz, far) + 1.5; m < far; m += 3) { const lies = world.groundsAt(x + ux * m, z + uz * m); if (lies.length && !roofed(lies) && !onRoof(x + ux * m, z + uz * m, null)) return false; }
    return true;
  }
  /** The nearest spot on a public walk before the building at (x, z), looking at it; with none, open ground near it. `toward`: on this side of it alone. */
  function* front(x, z, { toward = null, reach = WALKS_M, below = Infinity, want } = {}) {
    let other = null, past = null, left = LOOKED;
    for (const w of walksNear(graph(), x, z, { toward, reach })) {
      yield; if (!left--) break; let at = w;
      if (w.road) { // the middle of a street: on to its edge
        const g = world.groundAt(w.x, w.z); if (g === null) continue;
        const ux = (x - w.x) / w.far, uz = (z - w.z) / w.far, on = Math.min(6, ray(w.x, g + EYE, w.z, ux, uz, 12) - SEE_M - 1); if (on > 0) at = { x: w.x + ux * on, z: w.z + uz * on };
      }
      const to = seen(at.x, at.z, x, z, { below, want }); if (!to) continue;
      if (to.shows && first(at.x, at.z, x, z)) return to;
      if (to.shows) other ??= to; else past ??= to;
    }
    return other ?? past;
  }
  /** Open ground round (x, z), without the paths: where one sees more than a wall and can walk away. */
  function* open(x, z, below) {
    const known = new Set();
    for (let r = STEP_M; r <= FAR_M; r += STEP_M) for (let i = 0; i < BEARINGS; i++) {
      yield; const a = i / BEARINGS * 2 * Math.PI, to = seen(x + Math.sin(a) * r, z - Math.cos(a) * r, x, z, { below }); if (to && !(yield* shutInSteps(to.x, world.groundAt(to.x, to.z), to.z, solid, { known }))) return to;
    }
    return null;
  }
  /** Before a building's known door (an entrance with `out` in the town's paths): the spot `from`, where one is set by hand; else a few metres out on the side it faces, on paving where there is a spot. Looking at the door. */
  function* doorway(place) {
    const known = graph()?.entrances.get(place.osm)?.find(e => e.out); if (!known) return null;
    const [x, z] = known.door, [ox, oz] = known.out, below = storey(place.floor); let other = null;
    if (known.from) return { x: known.from[0], z: known.from[1], face: { x, z } }; // trees are no walls to `seen`, so a person chose it
    for (const m of DOOR_M) for (const turn of DOOR_TURNS) {
      yield; const c = Math.cos(turn), s = Math.sin(turn), px = x + (ox * c - oz * s) * m, pz = z + (ox * s + oz * c) * m;
      if (!seen(px, pz, x, z, { below }) || ray(px, world.groundsAt(px, pz)[0] + EYE, pz, x - px, z - pz, m) < Math.min(CLEAR_M, m)) continue;
      const to = { x: px, z: pz, face: { x, z } };
      if (PAVED.test(world.topAt(px, pz)?.mat)) return to; other ??= to;
    }
    return other;
  }
  /**
   * Where to stand for a walk that would begin at (x, z) under height `y` (null: under the sky): a promise of { x, z, face }, or null: right there. Ask when
   * the tiles there are in (player.js teleport, `outside`). `pressed`: a spot on the map or of a phone, not the place that was chosen before and may lie there.
   */
  const spot = (x, z, y = null, how = {}) => inPieces(search(x, z, y, how));
  function* search(x, z, y, { pressed = false } = {}) {
    let there = null; const from = y === null ? null : y + UNDER; if (world.groundAt(x, z, from) === null && world.groundAt(x + NUDGE, z + NUDGE, from) !== null) there = { x: x += NUDGE, z: z += NUDGE, face: null };
    let look = null; const wanted = pressed ? null : here({ x, z });
    if (wanted?.stand) return { ...wanted.stand, face: { x, z } }; // too wide a front for `before`
    if (wanted?.kind === 'building' && graph()) { const to = yield* doorway(wanted); if (to) return to; }
    if (wanted?.foot) { const to = before(wanted); if (to && !to.face) return to; look = to && seen(to.x, to.z, to.face.x, to.face.z, { want: NEAR_M }); if (look?.shows) return look; }
    const floor = world.groundAt(x, z, from); if (floor !== null && inRoom(x, floor, z)) return there;
    const below = storey(wanted?.floor), roof = onRoof(x, z, y, { decks: !wanted });
    if (wanted?.kind === 'building' && !app.away && graph()) { const way = approach(graph(), goalsFor(graph(), wanted), wanted, camera.position); if (way && !onRoof(way.x, way.z, null)) return way; }
    if (y === null && !wanted && volumes().some(v => inRing(v.ring, x, z))) return there; // a stair or lift core of a building with rooms: its top (standY)
    if (!roof && floor !== null && floor <= below && wanted?.kind !== 'building' && !(yield* shutInSteps(x, floor, z, solid))) return there; // a lot, a field, a green, a deck, the open ground: in it
    const way = yield* front(x, z, { below, want: wanted?.foot ? NEAR_M : undefined }); if (look && !way?.shows) return look; // neither shows its front: then the walk of its own street
    return way ?? (yield* open(x, z, below)) ?? (yield* front(x, z, { reach: 2 * WALKS_M, below })) ?? beside(x, z, wanted?.floor);
  }
  /** Whether a walker can stand at (x, y, z), a spot with a height of its own (a link, a stop; null: the top there): on ground near that height, not shut in. */
  function stands(x, y, z) {
    const floor = world.groundAt(x, z, y === null ? null : y + UNDER); return floor !== null && (inRoom(x, floor, z) || !shutIn(x, floor, z, solid, { wide: world.groundsAt(x, z)[0] > floor + 2 ? 2 : 1 }));
  }
  /** Whether (x, y, z), a spot with something over it, is on a public way that passes there: a platform under its roof, a track or a sidewalk under a bridge. Under a house or a hall it is not. */
  function passes(x, y, z) {
    const mat = h => [].concat(h?.object?.material)[0]?.name ?? '', on = world.raycast(_eye.set(x, y + 0.5, z), _to.set(0, -1, 0), 1);
    return (WAY.test(mat(on)) || WAY.test(world.topAt(x, z)?.mat ?? '')) && stands(x, y, z);
  }
  /** Put the walker down for (x, z), a spot somebody pointed at: on a building's own floor where it has one (rooms-math.js standY), else by the rule. Resolves as player.teleport. */
  async function go(x, z) {
    const { player } = app, floor = standY(volumes(), x, z, player.position); let to = null;
    const ok = await player.teleport(x, z, floor, { outside: async () => { if (floor !== null) return null; await bring(); return to = await spot(x, z, null, { pressed: true }); } });
    if (ok && to?.face) player.faceToward(to.face.x, to.face.z);
    if (ok === false) app.toast('Nothing to stand on there');
    return ok;
  }
  /** Some steps back from `to`, a spot at a door (`face`) where only the door is in the picture: out in the open, with the door in sight and its building round it. `to` itself where there is neither. */
  function* backFrom(to, place) {
    const { x, z } = to.face, out = Math.atan2(to.x - x, to.z - z); let other = null;
    for (const m of BACK_M) for (const turn of BACK_TURNS) {
      yield; const px = x + Math.sin(out + turn) * m, pz = z + Math.cos(out + turn) * m; if (!seen(px, pz, x, z)) continue;
      if (ray(px, world.groundsAt(px, pz)[0] + EYE, pz, x - px, z - pz, m) < m - 3) continue;
      if (PAVED.test(world.topAt(px, pz)?.mat)) return { x: px, z: pz, face: { x, z } }; other ??= { x: px, z: pz, face: { x, z } };
    }
    return other ?? (yield* front(place.x, place.z)) ?? to; // a door in an arcade or a passage: a walk from which the front is in view
  }
  /** Where a visitor stands who comes off the train for the place at (x, z): as `spot`, and before a building far enough from its door to see it. */
  const arrival = async (x, z) => { const to = await spot(x, z); return !app.away && to?.face && here({ x, z })?.kind === 'building' && (Math.hypot(to.face.x - to.x, to.face.z - to.z) < NEAR_DOOR_M || !seen(to.x, to.z, to.face.x, to.face.z)?.shows) ? inPieces(backFrom(to, { x, z })) : to; };
  /** Where follow me stands for a fix at (x, z): right there, or before the building there, on the side taken before (`prev.side`) while the other is not much nearer (keepAim). */
  async function aim(x, z, prev = null) {
    const next = await spot(x, z, null, { pressed: true }); if (!next) return { x, z };
    const kept = prev?.side === undefined ? null : await inPieces(front(x, z, { toward: prev.side })), at = keepAim(kept, next, x, z);
    return { ...at, side: Math.atan2(at.x - x, z - at.z) };
  }
  return { here, spot, arrival, stands, passes, go, aim, bring };
}
