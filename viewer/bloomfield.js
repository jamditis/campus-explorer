// Bloomfield, with Montclair State University's Bloomfield campus: a town of its own in the campus's scene (away.js), in the
// campus's frame, 7 km south of it. It comes in squares of the map (viewer/bloomfield.json, tools/town/bloomfield): while the
// film of the train plays (ride-film.js) what the visitor sees on arrival and the far country, then the others, the nearest first.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { FINE, beginWith, bringRest, campusReady, eyeFrom, inLines, inOrder, levelOf, plainGround, sharing, unpacking } from './bloomfield-math.js';
import { compileGently, compileReady, unseen } from './compile.js';
import { readLists } from './far-lists.js';
import { fetchBytes } from './fetching.js';
import { sliceFor } from './pace.js';
import { createRideFilm } from './ride-film.js';
import { ALONG, HOME, SCENES } from './ride-scenes.js';
import { createSmallRooms } from './smallrooms.js';
import { planTown, TOWN_STATIONS } from './town-trains.js';
import { parseTracks } from './trains-math.js';

const BASE = './models/bloomfield/', LINES = 4, TOGETHER = 4, IDLE_MS = 100; // LINES: files on their way at the same time
const HOME_MS = 5, RUSH_MS = 50; // ms of work between two pictures for the campus on its way back: while the film plays, and behind the still picture at its end
const HOLD_MS = 3000; // a trip waits no longer than this, all in all, for tiles of the campus

/** `away`: another place in the campus's scene (away.js). */
export function createBloomfield(app, { away }) {
  const film = createRideFilm(app);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  let meta = null, line = null, trip = 0, busy = false, back = null, halt = null; // trip: a new number ends what still loads; back: the view that the visitor came from; halt: while the film home plays no more squares come in

  const urlOf = ({ file, sha256 }) => `${BASE}${file}?v=${sha256.slice(0, 12)}`, pause = () => new Promise(r => setTimeout(r, 16)), soon = () => new Promise(r => setTimeout(r));
  /** A wait for the next picture that gives the ms it took, and goes on until no tile of the campus whose bytes are here is being unpacked: the film's next scene needs them, and both at once hold a picture up. */
  const clearing = () => {
    let left = HOLD_MS;
    return async () => { for (let first = true; ; first = false) { const from = performance.now(); await pause(); const took = performance.now() - from; if (!first) left -= took; if (app.away || left <= 0 || !unpacking(app.world.tiles)) return took; } };
  };
  /** Jobs behind a film, one by one, with their share of the time. */
  const behind = () => inOrder(sharing(clearing(), sliceFor));
  async function unpack(data, { file }) { const { scene, parser } = await loader.parseAsync(data, BASE); await readLists(scene, parser); scene.name = file.replace('.glb', ''); return scene; }

  const plain = new Map(); // square's file: the plain ground in its place, in the lawn of the far country
  function lay(square, lawn) {
    const { position, index } = plainGround(meta.ground, square), g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    g.setIndex(index); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, lawn); mesh.name = 'plain ground'; plain.set(square.file, mesh); app.scene.add(mesh);
  }
  function lift(file) { const mesh = plain.get(file); if (mesh) { mesh.removeFromParent(); mesh.geometry.dispose(); plain.delete(file); } }

  // What only a near eye sees of each square (gutters, chimney pots) is a file of its own: a computer loads it as the visitor comes near, a phone never does.
  const fine = new Map(); let asked = 0, looked = 0; // square's file: { root } once it is in, { wait } after a download that failed; asked: how many are on their way
  app.townFine = { get loading() { return asked > 0; } };
  app.on('frame', () => { const now = performance.now(); if (app.away === 'bloomfield' && !busy && now - looked > 250) { looked = now; closeUp(now); } });
  function closeUp(now) {
    const eye = app.camera.position, land = levelOf(meta.ground, eye.x, eye.z), lite = app.world.profile === 'lite'; let changed = false;
    for (const s of meta.squares) {
      if (!s.near) continue;
      const f = fine.get(s.file), far = lite ? Infinity : eyeFrom(s, eye, land);
      if (f?.root) { const on = far < (f.root.visible ? FINE.keep : FINE.show); if (f.root.visible !== on) { f.root.visible = on; changed = true; } } else if (far < FINE.ask && !plain.has(s.file) && !(f && !(f.wait < now)) && asked < 2) bringFine(s, trip);
    }
    if (changed) { app.look.invalidateShadows(); app.invalidate(); }
  }
  async function bringFine(s, my) {
    fine.set(s.file, {}); asked++;
    try {
      const root = await unpack(await fetchBytes(urlOf(s.near)), s.near); if (my !== trip) return;
      root.visible = false; away.trim(root); fine.set(s.file, { root }); looked = 0;
    } catch (e) { console.warn(e); if (my === trip) fine.set(s.file, { wait: performance.now() + 15000 }); } finally { asked--; }
  }

  app.on('trains:there', () => { if (app.away === 'bloomfield') app.trains?.visit(line); }); // they came after the visitor

  const bytes = (url, how) => fetchBytes(url, how).catch(() => fetchBytes(url, how)); // a download that fails is tried once more
  const json = async (f, how) => JSON.parse(new TextDecoder().decode(await bytes(`./viewer/${f}.json`, how)));
  /** The town's own data, once: where its squares lie, and its trains. */
  const know = how => (known ??= read(how).catch(e => { known = null; throw e; })); let known = null, rooms = null, listing = null;
  /** The rooms behind its doors. The town does not wait for their list: until it is in, the doors stay shut. After a failure the next visit asks again. */
  const small = () => (rooms ? null : (listing ??= json('smallrooms').then(list => { rooms = app.smallRooms = createSmallRooms(app, 'bloomfield', list); }).catch(e => { listing = null; console.warn(e); })));
  async function read(how) {
    const [town, service] = await Promise.all(['bloomfield', 'bloomfield-trains'].map(f => json(f, how))), { routes } = parseTracks(town); // its trains (trains.js visit)
    meta = town; line = { routes, service, stations: TOWN_STATIONS, plan: (timetable, news) => planTown(timetable, { routes }, news) };
  }

  /**
   * Everything that the visitor sees on arrival, loaded while the campus is still shown: `ready` settles when it can be entered, `roots` holds the dressed
   * squares, and `drop()` ends the load and lets go of what came. Files come side by side; each is unpacked by itself, with pauses, so that the film goes on.
   */
  function prepare({ arrive, begin }) {
    const stop = new AbortController(), how = { signal: stop.signal }, load = { roots: [], spawn: null, rest: [] }; const compiled = new Set(); // the kinds of materials whose shaders this trip has built; they go with the town
    const inTurn = behind(), alone = job => inTurn(() => { stop.signal.throwIfAborted(); return job(); });
    load.ready = (async () => {
      const data = know(how); small(); data.catch(() => {}); await campusReady(app); await data; stop.signal.throwIfAborted(); // the start card's button can come before the campus is in
      app.world.rest(true);
      load.spawn = arrive ? meta.platform : meta.spawn;
      const { first, rest } = begin ? beginWith(meta.squares, begin) : beginWith(meta.squares, load.spawn, load.spawn.lookAt), files = [meta.far, ...first]; load.rest = rest;
      const kit = away.props.load(inTurn); // it goes on when the visitor turns back: the next trip has it
      await inLines(files, LINES, async f => {
        const file = await bytes(urlOf(f), how);
        await kit; const root = await alone(() => unpack(file, f)); load.roots.push(root); // the squares say where the kit's things stand
        await away.dress(root, alone); await alone(() => compileGently(app.renderer, app.parts.toCompile(root), app.camera, app.scene, { into: app.look.drawTarget, known: compiled, pause: async () => { await pause(); stop.signal.throwIfAborted(); } }));
      });
    })();
    load.drop = () => { stop.abort(); return load.ready.catch(() => {}).then(() => load.roots.splice(0).forEach(away.drop)); };
    return load;
  }

  /** From the campus to the town; `arrive`: by train, onto the platform; `shots`: the ride's scenes (ride-scenes.js); `scenes`: a campus button, which plays those of the campus station; `at` and `stand`: begin round that spot, where `stand` puts the visitor (a link's view, what the search found). */
  async function go({ arrive = false, scenes = false, shots = scenes ? SCENES.msu : null, at: begin = null, stand = null } = {}) {
    if (busy || app.away) return;
    busy = true; const my = ++trip, from = back = viewNow();
    app.follow?.stop?.(); app.route?.clear?.(); document.exitPointerLock?.();
    film.ahead('Bloomfield'); // the first picture of a long wait comes before the town's files
    const load = prepare({ arrive, begin }), { roots } = load;
    try {
      const went = await film.play({ shots: shots ?? [], more: ALONG.campus, ready: load.ready, name: 'Bloomfield' });
      film.hold(); if (!went) { load.drop(); await restore(from); return; }
      await load.ready; const { spawn, rest } = load;
      await away.enter({ id: 'bloomfield', ...meta, spawn, level: (x, z) => levelOf(meta.ground, x, z), placed: () => app.trains?.visit(line), stand }, roots);
      let lawn; roots[0].parent.traverse(o => { if (o.material?.name === 'far_green') lawn = o.material; });
      for (const square of rest) lay(square, lawn);
      shaders.clear(); for (const root of roots) { unseen(app.parts.toCompile(root), shaders); await compileReady(app.renderer, app.parts.toCompile(root), app.camera, app.scene, { into: app.look.drawTarget }); } // for the town's lamps
      await away.props.ready();
      app.say('Bloomfield.');
      follow(rest, my); app.world.stow();
    } catch (e) {
      console.warn(e); app.toast('Bloomfield did not load. Try again.');
      if (app.away) home(); else load.drop();
      await restore(from);
    } finally { app.world.rest(false); busy = false; await film.end(); }
  }
  const shaders = new Set(); // what the squares that stand asked for (compile.js unseen)
  /** A square that comes while the visitor is there: dressed, and with the shaders that none before it had, so that no picture waits for them. */
  async function dress(root, turn) {
    await away.dress(root, turn); let built;
    await turn(() => { const list = unseen(app.parts.toCompile(root), shaders); if (list.size) built = compileReady(app.renderer, list, app.camera, app.scene, { into: app.look.drawTarget }); }); await built;
  }
  /** The other squares, each in the place of its plain ground. */
  function follow(rest, my) {
    let n = 0; const plant = () => apart(async () => { await halt; if (my === trip) away.plant(); }); // the trees, lamps and props of TOGETHER squares in one go: that counts all that stand
    return bringRest(rest, {
      lines: LINES, held: () => halt, wanted: () => my === trip,
      load: f => fetchBytes(urlOf(f)), unpack, dress, drop: away.drop, add: (root, f) => { away.add(root); lift(f.file); if (++n % TOGETHER === 0) plant(); }, apart,
    }).then(plant);
  }
  const apart = inOrder(sharing(() => picture())); // the work on the squares for a visitor who walks: one job after each picture, and small ones together
  /** The next picture, or IDLE_MS when none is drawn (a still view, a hidden tab). */
  const picture = () => new Promise(done => { const on = () => { clearTimeout(timer); app.off('drawn', on); done(); }, timer = setTimeout(on, IDLE_MS); app.on('drawn', on); });
  function home(stop = { ...back.at, face: { x: back.at.x, z: back.at.z - 1 } }) { [...plain.keys()].forEach(lift); fine.clear(); app.trains?.visit(null); away.leave(stop); }
  /** Back to the campus: to the view that the visitor came from, which is still in memory, by train to `stop` (ride-math.js STOPS), or to the spot `at`, where `stand` puts the visitor. A train and a campus button (`scenes`) play the scenes of the way home. */
  async function leave(stop, stand = null, at = null, { scenes = !!stop } = {}) {
    if (busy || app.away !== 'bloomfield') return;
    busy = true; document.exitPointerLock?.(); const from = viewNow(), spot = stop ?? at; let resume;
    let rush = false; halt = new Promise(r => { resume = r; }); // the line and the page are for the way home: each square that comes in holds the picture, and the town goes when the film ends. "Go back" brings the rest
    try {
      film.ahead('Montclair');
      const campus = app.world.unstow(inOrder(sharing(() => (rush ? soon() : pause()), () => (rush ? RUSH_MS : HOME_MS)))), ready = spot ? app.world.early(spot.x, spot.z) : Promise.resolve(), day = () => line.plan(line.service.timetables[0], {}); campus.catch(() => {}); // told below
      const went = await film.play({ shots: scenes ? HOME : [], more: ALONG.town, day, ready, name: 'Montclair' });
      film.hold(); if (!went) { app.world.stow(); await restore(from); return; }
      rush = true; // the film is over, or the visitor has skipped it: what is left comes at once
      try { await Promise.all([ready, campus]); } catch (e) { console.warn(e); app.toast('Montclair did not load. Try again.'); app.world.stow(); await restore(from); return; }
      film.hold(); trip++; home(stop); await (stop ? away.land(stop) : stand ? stand() : restore(back));
      if (!stop) app.say('Montclair.'); // at a station its name is said (away.land)
    } finally { halt = null; resume?.(); busy = false; await film.end(); }
  }
  function viewNow() { return { mode: app.state.mode, eye: app.camera.position.clone(), look: app.camera.quaternion.clone(), aim: app.controls.target.clone(), at: app.player.position.clone() }; }
  async function restore({ mode, eye, look, aim, at }) {
    app.camera.position.copy(eye); app.camera.quaternion.copy(look); app.camera.updateMatrixWorld(); // the walker and the flyer look where the camera does
    await app.setMode(mode, mode === 'walk' ? { at: { x: at.x, y: at.y, z: at.z } } : undefined);
    if (mode === 'orbit') { app.camera.position.copy(eye); app.controls.target.copy(aim); app.controls.update(); }
    app.invalidate();
  }
  return { go, leave, know, get busy() { return busy; }, get rooms() { return rooms; } };
}
