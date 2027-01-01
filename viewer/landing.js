// Where a walk begins that comes down from a view above (app.setMode): on ground a person can walk to, never on a roof.
// A place someone chose, or a building the view points at: the way to its entrance (viewer/paths.json, on the campus),
// else the paving nearest it. A share link, a stop of the train or a room says its own spot and height and does not ask here.
import * as THREE from 'three';
import { goalsFor, approach } from './route-math.js';
import { inRing, isDeck, openGroundNear, roofed } from './rooms-math.js';
import { nearestPlace } from './places.js';

const UNDER = 1.2; // metres over the camera's storey that still count as its floor (player.js teleport reads from there)
const PAVED = /pav|walk|path|plaza|platform|terrace|steps/i; // materials of the campus and the town
const WALK = /walk|paver|terrace|^SW_concrete_(base|worn_base|[\da-f]{6})$/i; // what a street's sidewalk is made of
const CLOSE_M = 40; // metres from its street: a house farther back has a drive of its own
const BRIDGE = /road|asphalt|walk|lane|bridge|SW_coat/i, ROOF = /roof|rubber/i; // the top of a bridge is a way, not a roof (a roof can be of asphalt, or have a walkway's mats)
const SEEN_M = 24; // metres: from no farther away than this
const STEP_M = 2, FAR_M = 60, BEARINGS = 24, SEE_M = 3.5;

export function createLanding(app) {
  const { world, camera } = app;
  const _eye = new THREE.Vector3(), _to = new THREE.Vector3();
  let chosen = null; // the last place a move went to
  app.on('place', ({ place }) => { chosen = place; if (!app.away) app.route.loadGraph(); }); // the paths are in by the end of the flight
  app.on('away', () => { chosen = null; });
  const volumes = () => app.away ? [] : app.rooms?.volumes ?? [];

  /** The place the orbit view circles because someone chose it, or null once they have moved on. */
  function here(at) { return chosen && chosen.kind !== 'room' && Math.hypot(chosen.x - at.x, chosen.z - at.z) < 2 ? chosen : null; }
  /** Whether (x, z) under height `y` (null: from the sky) is the top of a building. A bridge, a deck's level or a storey of a building with rooms is not. */
  function onRoof(x, z, y, { decks = true } = {}) {
    const top = world.topAt(x, z)?.mat ?? ''; if (decks && isDeck(world.topAt(x, z)) || BRIDGE.test(top) && !ROOF.test(top)) return false;
    const all = world.groundsAt(x, z), under = all.filter(h => y === null || h <= y + UNDER);
    return roofed(under) && !(under.length < all.length && volumes().some(v => inRing(v.ring, x, z)));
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
  /** A spot from which the building at (x, z) can be seen: on the side the camera looks at, if there is one with room. */
  function beside(x, z, floor) {
    const below = Number.isFinite(floor) ? floor + 2 : Infinity;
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
  /**
   * Where to stand for a walk that would begin at (x, z) under height `y`: { x, z, face }, or null: right there. Ask when
   * the tiles there are in.
   */
  function spot(x, z, y) {
    const { graph } = app.route, asked = here({ x, z }); if (asked?.foot) return before(asked);
    const roof = onRoof(x, z, y, { decks: !asked });
    const place = asked ?? (roof ? nearestPlace(app.places.filter(p => p.kind !== 'landmark' && p.kind !== 'intersection'), x, z, 0)?.place : null);
    if (!roof && place?.kind !== 'building') return null; // a lot, a field, a green, the open ground: in it
    const way = place && graph && !app.away ? approach(graph, goalsFor(graph, place), place, camera.position) : null;
    return way && !onRoof(way.x, way.z, null) ? way : roof ? beside(x, z, place?.floor) : null;
  }
  return { here, spot };
}
