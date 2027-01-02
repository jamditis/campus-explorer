// The room round the walker and the entrance doors. A few rays to its walls and ceiling give the size of the room; sound.js
// takes from `room()` how much the walls dull what is outside. The walker's own steps make no sound; Screech calls when they
// jump. Loaded by sound.js with the first start.
import { echoSeconds, muffled, roomSize } from './sound-math.js';
import { LEVELS, clipGain, fromAfar } from './sound-levels.js';
import { volumeAt } from './rooms-math.js';

const LOOK_MS = 400, REACH = 25;
const RINGS_S = 1.4, FAR_M = 22; // a room that rings this long lets a far door be heard, so many metres off
const LATE_MS = 200; // after this a call would come when the jump is over
const OPEN = { indoors: false, roof: false, muffled: 0, area: 0, walls: 0, door: 0 };

export function createSoundWalk(app, bus) {
  const { ctx } = bus, { Vector3 } = app.THREE;

  // ---- the room ----
  let last = OPEN, lookedAt = 0;
  const UP = new Vector3(0, 1, 0), DOWN = new Vector3(0, -1, 0), eye = new Vector3(), way = new Vector3(), near = { builtOnly: true }, panes = { builtOnly: true, glass: true };
  const material = hit => (hit ? [].concat(hit.object.material)[0]?.name ?? '' : undefined);
  /** The room round the visitor: open air unless the walker stands under a roof or in a building with rooms. */
  function room(force = false) {
    const now = performance.now(); far(now); if (!force && now - lookedAt < LOOK_MS) return last;
    lookedAt = now; last = OPEN;
    const p = app.camera.position, walking = app.state.mode === 'walk' && app.player.placed;
    const indoors = volumeAt(app.interiors ?? [], p) >= 0;
    if (walking || indoors) {
      eye.copy(p); const above = app.world.raycast(eye, UP, 30, indoors ? panes : near), top = above?.distance ?? null;
      if (indoors || top != null) {
        const met = Array.from({ length: 8 }, (_, i) => app.world.raycast(eye, way.set(Math.cos(i * Math.PI / 4 + 0.3), 0, Math.sin(i * Math.PI / 4 + 0.3)), REACH, indoors ? panes : near));
        const hits = met.map(h => h?.distance ?? null), floor = app.world.raycast(eye, DOWN, 3, near);
        const known = hits.filter(h => h != null).sort((a, b) => a - b), mid = known[known.length >> 1] ?? 8;
        const { area, closed } = roomSize(indoors ? hits.map(h => h ?? mid) : hits); // glass gives a ray no wall: as far as the others
        const door = app.doors?.openNear(p, 9) ?? 0, state = { indoors, roof: top != null, walls: closed, door };
        const seconds = echoSeconds({ area, height: (top ?? 8) + (floor?.distance ?? 1.7), up: material(above), down: material(floor), walls: met.map(material) });
        last = { ...state, muffled: muffled(state), area, seconds };
      }
    }
    return last;
  }

  // ---- in a hall that rings, a door shuts far off now and then: it lets the walker hear how large the place is ----
  let next = performance.now() + 8000;
  function far(now) {
    if (!bus.playing || !last.indoors || last.seconds < RINGS_S || now < next) return;
    next = now + 25000 + 35000 * Math.random();
    shut(FAR_M, false);
  }

  // ---- the doors ----
  function shut(far, opening) {
    return bus.clip('door').then(k => {
      const half = k.takes.length / 2, [start, seconds] = k.takes[Math.floor(Math.random() * half) + (opening ? 0 : half)]; // the first half opens, the second shuts
      const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = k.buf; g.gain.value = clipGain(fromAfar(LEVELS.door, far) - (opening ? 7 : 0)); // it opens softly and falls shut
      src.connect(g).connect(bus.inside); src.start(0, start, seconds); src.onended = () => { src.disconnect(); g.disconnect(); };
    }, e => console.warn('sound:', e));
  }
  app.on('door', ({ at, opening }) => {
    const c = app.camera.position, far = Math.hypot(at.x - c.x, at.y - c.y, at.z - c.z);
    if (bus.playing && far <= 30) shut(far, opening);
  });

  // ---- Screech's try at a hawk's call: once for a jump, in third person, never over the last one ----
  let now = null; // the call that is asked for or that plays, with `stop`
  const call = () => bus.clip('screech'), ready = () => { if (app.walker === 'screech' && app.state.mode === 'walk' && app.state.view === 'third') call().catch(e => console.warn('sound:', e)); };
  app.on('walker', ready); app.on('mode', ready); ready();
  // They float on a held breath, and the screech with it: it comes out with the air.
  app.on('glide', ({ on }) => { if (on) now?.stop(); else screech(); });
  app.on('jump', screech);
  function screech() {
    if (!bus.playing || now || app.walker !== 'screech' || app.state.mode !== 'walk' || app.state.view !== 'third') return;
    const over = () => { if (now === me) now = null; }, me = now = { stop: over }, asked = performance.now();
    call().then(({ buf, takes }) => {
      if (now !== me || !bus.playing || performance.now() - asked > LATE_MS) { over(); return; } // they hold their breath, or are down again
      const [start, seconds] = takes[Math.floor(Math.random() * takes.length)], src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = buf;
      g.gain.value = clipGain(fromAfar(LEVELS.screech, app.camera.position.distanceTo(app.player.avatar.position)));
      src.connect(g).connect(bus.inside); src.start(0, start, seconds); src.onended = () => { over(); src.disconnect(); g.disconnect(); };
      me.stop = () => { over(); g.gain.setTargetAtTime(0, ctx.currentTime, 0.03); src.stop(ctx.currentTime + 0.15); };
    }).catch(e => { over(); console.warn('sound:', e); });
  }

  return { room, get last() { return last; } };
}
