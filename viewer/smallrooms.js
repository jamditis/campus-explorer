// The small rooms of Montclair and Bloomfield: a room behind a door, or a place outdoors with things on it. Each is a small model of its own (models/rooms/, tools/town/rooms.py),
// which comes when a walker is near its door and goes when they have left. Its door stays shut until the room stands
// (doors.js free). While it stands, its volume has the light of an interior (glass-look.js setInteriors).
// A place outdoors with things on it, such as a bench (`open`), is one of them without a door and without that light. What is marked
// to move in a room (nodes MOVE_* with extras `move`, a door's own and `seconds`, `rest`) does so for a walker inside.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { loadInto } from './bitmap.js';
import { compileReady } from './compile.js';
import { doorFrom, leafMove } from './doors-math.js';
import { fetchBytes, retryWait } from './fetching.js';
import { createAsker } from './pace.js';
import { inVolume } from './rooms-math.js';
import { parseSmallRooms, roomsFor, wayAt } from './smallrooms-math.js';

const BASE = './models/rooms/', ART = './models/kit/art/'; // the rooms; the pictures on their walls
const MOVE_FPS = 15; // pictures a second for what moves in a room, in a still view
const STILL = 0.5; // with reduced motion: how far along its way everything stands

/** `json`: viewer/smallrooms.json, the rooms of both campuses. A walker meets those of the place they are in. */
export function createSmallRooms(app, json) {
  const rooms = parseSmallRooms(json), here = new Map(); // id -> { stop } on its way, { root, room, movers } when it stands
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), calm = matchMedia('(prefers-reduced-motion: reduce)'), _m = new THREE.Matrix4();
  const lost = new Map(); // id -> { fails, at }: a room whose download failed, and when it is asked for again
  let t = 0;

  const where = () => app.away ?? 'montclair', ofHere = e => e.place === where();
  const walker = () => (app.state.mode === 'walk' && app.player.placed ? app.player.position : null);
  function check() {
    if (!walker() && [...here.values()].some(ofHere)) return; // a look from above in between: what stands stays
    const want = roomsFor(rooms, where(), walker(), here);
    for (const id of [...here.keys()]) if (!want.has(id)) drop(id);
    for (const r of rooms) if (want.has(r.id) && !here.has(r.id) && !(performance.now() < lost.get(r.id)?.at)) bring(r);
  }
  function bring(room) { const entry = { stop: new AbortController(), place: room.place }; here.set(room.id, entry); entry.done = load(room, entry); }
  async function load(room, entry) {
    const { stop } = entry;
    let root = null;
    try {
      const bytes = await fetchBytes(`${BASE}${room.file}?v=${room.sha256.slice(0, 12)}`, { signal: stop.signal });
      ({ scene: root } = await loader.parseAsync(bytes, BASE)); stop.signal.throwIfAborted();
      root.name = `room_${room.id}`; await Promise.all((room.pictures ?? []).map(p => hang(root, p, stop.signal))); stop.signal.throwIfAborted(); root.updateMatrixWorld(true);
      await app.look.decorateApart(root, job => app.world.inTurn(() => { stop.signal.throwIfAborted(); return job(); }), { here: true }); await compileReady(app.renderer, root, app.camera, app.scene, { into: app.look.drawTarget }); await app.world.sendGuest(root, () => !stop.signal.aborted); stop.signal.throwIfAborted();
    } catch (e) {
      if (root) discard(root);
      if (stop.signal.aborted) return;
      const fails = (lost.get(room.id)?.fails ?? 0) + 1; console.warn(e); here.delete(room.id); lost.set(room.id, { fails, at: performance.now() + retryWait(fails) }); // with a step after that
      return;
    }
    lost.delete(room.id); Object.assign(entry, { root, room, movers: moversOf(root) });
    app.scene.add(root); app.world.addGuest(root); light(); move(entry);
    app.doors.free(room.id, true); app.look.invalidateShadows(); app.invalidate();
    await app.world.inTurn(() => { if (here.get(room.id) === entry) app.emit('room', { id: room.id, root, card: room.card }); }); // its card is painted for the next picture
  }
  /** A picture on a wall of a room; a phone gets its smaller file. */
  async function hang(root, p, signal) {
    const { file, sha256 } = (app.world.profile === 'lite' && p.small) || p, map = new THREE.Texture(); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(...p.size), new THREE.MeshStandardMaterial({ name: 'room_picture', map, roughness: 0.8, metalness: 0 })), x = new THREE.Vector3(...p.across), y = new THREE.Vector3(...p.up);
    mesh.name = `picture_${file.replace(/\.\w+$/, '')}`; mesh.userData.picture = map; mesh.receiveShadow = true; mesh.matrixAutoUpdate = false;
    mesh.matrix.makeBasis(x, y, new THREE.Vector3().crossVectors(x, y)).setPosition(...p.at); root.add(mesh);
    await loadInto(map, `${ART}${file}?v=${sha256.slice(0, 12)}`, { first: true, signal });
  }
  /** Before a visitor is put at `p` by a link or a reload: when that is in a room, the room stands first, or there is no floor for them. */
  async function wait(p) {
    const room = rooms.find(r => ofHere(r) && !r.open && inVolume(r, p.x, p.y, p.z)); if (!room) return;
    if (!here.has(room.id)) bring(room);
    await here.get(room.id).done;
  }
  function drop(id) {
    const { stop, root } = here.get(id); here.delete(id); stop.abort();
    if (!root) return;
    app.doors.free(id, false); root.traverse(o => { if (o.isMesh) app.world.removeSolid(o); });
    app.emit('room', { id, root: null }); app.scene.remove(root); discard(root); light(); app.look.invalidateShadows(); app.invalidate();
  }
  function discard(root) {
    app.look.forget(root);
    root.traverse(o => { if (o.isMesh) { o.userData.picture?.dispose(); o.geometry.dispose(); for (const m of [].concat(o.material)) m.dispose(); } });
  }
  /** The rooms that stand have an interior's light, beside the campus's own. `app.interiors`: all of both, for the sound too. */
  function light() { app.look.setInteriors(app.interiors = [...(app.rooms?.volumes ?? []).filter(v => !v.small), ...[...here.values()].filter(e => e.root && !e.room.open).map(e => e.room)]); }

  function moversOf(root) {
    const out = [];
    root.traverse(o => {
      const way = o.userData.move, how = doorFrom(way); if (!how || !(way.seconds > 0)) return;
      o.matrixAutoUpdate = false; out.push({ o, how, way, base: o.matrixWorld.clone(), parentInv: o.parent.matrixWorld.clone().invert() });
    });
    return out;
  }
  /** Puts the moving parts where they are now. True when one of them has moved. */
  function move({ movers }) {
    let moved = false;
    for (const mover of movers) {
      const { o, how, way, base, parentInv } = mover, k = calm.matches ? STILL : wayAt(t, way); if (k === mover.k) continue;
      mover.k = k; moved = true; _m.fromArray(leafMove(how, k));
      o.matrix.copy(parentInv).multiply(_m).multiply(base); app.world.refit(o); // what a walker meets goes along
    }
    return moved;
  }
  const ask = createAsker(() => app.redraw(), MOVE_FPS);
  function step(dt, now) {
    if (!here.size || calm.matches) return;
    const { x, y, z } = app.camera.position;
    let moved = false; const rests = app.rests(); // at rest the parts stand where they are, all together
    if (!rests) for (const e of here.values()) if (e.movers?.length && inVolume(e.room, x, y, z, 1)) { t += dt; moved = move(e) || moved; }
    ask(now, moved);
  }

  app.on('camera', check); app.on('mode', check); app.on('away', check); app.on('frame', ({ dt, time }) => step(dt, time));
  check();
  return { rooms, wait, has: id => !!here.get(id)?.root, get standing() { return [...here.values()].filter(e => e.root).map(({ root, room }) => ({ id: room.id, root, card: room.card })); } };
}
