// Bloomfield, with Montclair State University's Bloomfield campus: a town of its own in the campus's scene (away.js), in the
// campus's frame, 7 km south of it. It comes in squares of the map (viewer/bloomfield.json, tools/town/bloomfield): while the
// film of the train plays (ride-film.js) what the visitor sees on arrival and the far country, then the others, the nearest first.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { FINE, beginWith, campusReady, eyeFrom, heightsOf, inLines, inOrder, levelOf, offSquare, plainGround, sharing, unpacking } from './bloomfield-math.js';
import { compileGently, compileReady } from './compile.js';
import { readLists } from './far-lists.js';
import { fetchBytes } from './fetching.js';
import { createLoan, placesIn } from './loan.js';
import { keptFiles } from './offline.js';
import { sliceFor } from './pace.js';
import { createRideFilm } from './ride-film.js';
import { ALONG, ARRIVAL, HOME, SCENES } from './ride-scenes.js';
import { STOPS } from './ride-math.js';
import { bringSquares, createSquares, ROUND } from './town-squares.js';
import { planTown, TOWN_STATIONS } from './town-trains.js';
import { parseTracks } from './trains-math.js';
import { farRows } from './trees-math.js';
import { wordsIn } from './words.js';

const BASE = './models/bloomfield/', LINES = 4, TOGETHER = 4; // LINES: files on their way at the same time
const HOME_MS = 5, RUSH_MS = 50; // ms of work between two pictures for the campus on its way back: while the film plays, and behind the still picture at its end
const REACH = 1800; // m from the town to the end of its own far country (tools/town/far.py)
const HOLD_MS = 3000; // a trip waits no longer than this, all in all, for tiles of the campus

/** `away`: another place in the campus's scene (away.js). */
export function createBloomfield(app, { away }) {
  const film = createRideFilm(app);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).register(parser => wordsIn(parser, () => app.invalidate()));
  let whole = false, quiet = false; // whole: a visitor with data saver on has asked for all of the town, for this visit; quiet: they know that a square did not come, until one does
  let meta = null, line = null, trip = 0, busy = false, back = null, halt = null, more = null, town = null; // town: its squares (town-squares.js) while it is shown; more: fills the lines of the squares that are still to come; trip: a new number ends what still loads; back: the view that the visitor came from; halt: while the film home plays no more squares come in

  const urlOf = ({ file, sha256 }) => `${BASE}${file}?v=${sha256.slice(0, 12)}`, pause = () => new Promise(r => setTimeout(r, 16)), soon = () => new Promise(r => setTimeout(r));
  /** A wait for the next picture that gives the ms it took, and goes on until no tile of the campus whose bytes are here is being unpacked: the film's next scene needs them, and both at once hold a picture up. */
  const clearing = () => {
    let left = HOLD_MS;
    return async () => { for (let first = true; ; first = false) { const from = performance.now(); await pause(); const took = performance.now() - from; if (!first) left -= took; if (app.away || left <= 0 || !unpacking(app.world.tiles)) return took; } };
  };
  /** Jobs behind a film, one by one, with their share of the time. */
  const behind = () => inOrder(sharing(clearing(), sliceFor));
  async function unpack(data, { file }) { const { scene, parser } = await loader.parseAsync(data, BASE); await readLists(scene, parser); scene.name = file.replace('.glb', ''); if (app.world.profile === 'lite') places.set(scene, placesIn(scene)); return scene; }
  const _eye = new THREE.Vector3(), places = new WeakMap(), stood = new Map(); // a file's root -> the places of its points (loan.js), on a phone; square -> { root, loan }, for those that stand
  const keep = (root, f) => { stood.set(f, { root, loan: !f.wide && places.has(root) ? createLoan(root, places.get(root)) : null }); };

  const lawnOf = root => { let lawn = null; root.traverse(o => { if (o.material?.name === 'far_green') lawn = o.material; }); return lawn; };
  const plain = new Map(); // square's file: the plain ground in its place, in the lawn of the far country
  function lay(square, lawn) {
    const { position, index } = plainGround(meta.ground, square), g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    g.setIndex(index); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, lawn); mesh.name = 'plain ground'; plain.set(square.file, mesh); app.scene.add(mesh); app.world.addSolid(mesh); // one can stand on it
  }
  function lift(file) { const mesh = plain.get(file); if (mesh) { app.world.removeSolid(mesh); mesh.removeFromParent(); mesh.geometry.dispose(); plain.delete(file); } }

  // What only a near eye sees of each square (gutters, chimney pots) is a file of its own: a computer loads it as the visitor comes near, a phone never does.
  const fine = new Map(); let asked = 0, looked = 0; // square's file: { root } once it is in, { wait } after a download that failed; asked: how many are on their way
  app.townFine = { get loading() { return asked > 0; } };
  app.on('frame', () => { const now = performance.now(); if (app.away === 'bloomfield' && now - looked > 250) { looked = now; if (!busy) { closeUp(now); lendFar(); atEdge(); } more?.(); } }); // a trip, too, can wait for a square
  let asking = false, lastAsk = '', missed = false; // missed: the device did not keep all that it was asked for
  /**
   * On a phone the squares far from the visitor lend their points: they are drawn as before, and no ray meets them. Only those whose file this device keeps (offline.js), so that they are back
   * at once, also without a network. While a walker waits for another place, the ground they stand on stays too. What was never drawn is in memory once, and stays. The device is asked again when there are more or fewer of them, or the visitor is at another place, and each ten seconds while it does not keep them all: on a first visit the worker stores the files after the town is in, and the cache sends no event.
   */
  function lendFar() {
    if (!town || asking || app.world.profile !== 'lite') return;
    const { x, z } = app.focus(_eye), far = () => town.idle(app.focus(_eye), ...(app.state.mode === 'walk' ? [app.player.position] : [])).filter(f => stood.get(f).loan?.drawn), all = far(), ask = `${all.length} ${Math.round(x / 20)} ${Math.round(z / 20)} ${missed ? Math.floor(performance.now() / 10000) : ''}`; if (!all.length || ask === lastAsk) return;
    lastAsk = ask; asking = true; const here = town;
    keptFiles().then(kept => {
      if (town !== here || busy) return;
      const has = f => kept.has(new URL(urlOf(f), document.baseURI).href); missed = !all.every(has);
      for (const f of far()) if (has(f)) { const { root, loan } = stood.get(f); town.lend(f); app.world.lendGuest(root); loan.lend(); }
    }).catch(e => console.warn(e)).finally(() => { asking = false; });
  }
  let edge = false; // the walker stands at it, and was told
  /** A square whose file has left the device since, and that no network brings, has no ground: one who walks up to it is told. */
  function atEdge() { const P = app.player.position, was = edge; edge = !!town && app.state.mode === 'walk' && town.lostNear(P.x, P.z, 2); if (edge && !was) app.player.sayMissing(); }
  globalThis.addEventListener?.('online', () => { town?.again(); more?.(); });
  /** The points of a square are back, from its `fresh` file. */
  function points(fresh, f) { const { root, loan } = stood.get(f); loan.back(places.get(fresh)); app.world.addGuest(root); app.emit('ground', { seen: true }); } // seen: it looks as before
  app.renderer.domElement.addEventListener('webglcontextlost', () => { // what has left the page cannot go to the chip again: it comes anew, and the rest has to be there first
    if (!town) return; const lawn = [...stood.values()].map(s => lawnOf(s.root)).find(Boolean);
    for (const f of town.fell(f => stood.get(f).loan?.whole ?? true)) { const { root } = stood.get(f); stood.delete(f); away.remove(root); lay(f, lawn); }
    for (const { loan } of stood.values()) loan?.lost();
  });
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

  /** A download that takes back with `onBytes` what came when it fails. */
  const once = (url, { onBytes = () => {}, ...how } = {}) => { let came = 0; return fetchBytes(url, { ...how, onBytes: n => { came += n; onBytes(n); } }).catch(e => { onBytes(-came); throw e; }); };
  const bytes = (url, how) => once(url, how).catch(() => once(url, how)); // a download that fails is tried once more
  const json = async (f, how) => JSON.parse(new TextDecoder().decode(await bytes(`./viewer/${f}.json`, how)));
  /** The town's own data, once: where its squares lie, and its trains. */
  const know = how => (known ??= read(how).catch(e => { known = null; throw e; })); let known = null;
  async function read(how) {
    const [town, service] = await Promise.all(['bloomfield', 'bloomfield-trains'].map(f => json(f, how))), { routes } = parseTracks(town); // its trains (trains.js visit)
    meta = town; meta.far.wide = true; line = { routes, service, stations: TOWN_STATIONS, plan: (timetable, news) => planTown(timetable, { routes }, news) };
  }

  /** The trees of the land round the town, once for the visit: a phone has a share of them. Without them that land is as the canopy map paints it, and the next trip asks again. */
  let wooded = null; // the file whose trees stand
  async function bringWoods(how, alone) {
    const { woods } = meta, f = app.world.profile === 'lite' ? woods?.lite : woods; if (!f || wooded === f.file) return;
    try { const data = await once(urlOf(f), how); await alone(() => away.wood(farRows(data, woods.frame))); wooded = f.file; } catch (e) { if (!how.signal.aborted) console.warn('the trees round the town did not load', e); }
  }

  /**
   * Everything that the visitor sees on arrival, loaded while the campus is still shown: `ready` settles when it can be entered, `roots` holds the dressed
   * squares, `came` the root of each of their entries in the list, and `drop()` ends the load and lets go of what came. Files come side by side; each is unpacked by itself, with pauses, so that the film goes on.
   */
  function prepare({ begin, opens = false }) { // opens: the page opens in the town, and the train over its cover has a worker of its own: no film waits for the page's thread
    const stop = new AbortController(), how = { signal: stop.signal }, load = { roots: [], came: new Map() }; const compiled = new Set(), sent = []; // the kinds of materials whose shaders this trip has built; they go with the town
    const inTurn = opens ? inOrder(sharing(soon, () => RUSH_MS)) : behind(), alone = job => inTurn(() => { stop.signal.throwIfAborted(); return job(); });
    load.ready = (async () => {
      const data = know(how); app.bringSmallRooms(); data.catch(() => {}); await campusReady(app); await data; stop.signal.throwIfAborted(); // the start card's button can come before the campus is in
      app.world.rest(true);
      const { first } = begin ? beginWith(meta.squares, begin) : beginWith(meta.squares, meta.platform, meta.platform.lookAt), spot = begin ?? meta.platform;
      // A trip home can start far from the station, after the town stops requesting squares.
      const station = begin ? meta.squares.filter(f => !f.wide && !first.includes(f) && offSquare(meta.ground, f, meta.platform.x, meta.platform.z) === 0) : [];
      const files = [meta.far, ...first, ...station], total = files.reduce((n, f) => n + f.bytes, 0); let got = 0;
      const needed = f => !f.wide && offSquare(meta.ground, f, spot.x, spot.z) === 0; // where the visitor will stand; any other that fails comes later (follow)
      const kit = away.props.load(inTurn), flying = new Set(), gently = { known: compiled, flying, hidden: () => app.covered, pause: async () => { await (opens ? soon() : pause()); stop.signal.throwIfAborted(); } }; // the kit goes on when the visitor turns back: the next trip has it
      const made = kit.then(() => alone(() => away.props.compile(gently))); made.catch(() => {}); // told below
      const grove = bringWoods(how, alone);
      const left = (f, e, root = null) => { if (needed(f) || stop.signal.aborted) throw e; console.warn(e); if (root) { load.roots.splice(load.roots.indexOf(root), 1); away.drop(root); } };
      const build = async (f, file) => {
        let root = null;
        try {
          await kit; root = await alone(() => unpack(file, f)); load.roots.push(root); // the squares say where the kit's things stand
          await away.dress(root, alone); await alone(() => compileGently(app.renderer, root, app.camera, app.scene, { into: app.look.drawTarget, ...gently }));
          sent.push(app.world.sendGuest(root, () => !stop.signal.aborted));
          load.came.set(f, root);
        } catch (e) { left(f, e, root); }
      };
      const built = []; // beside the downloads: a line that waited for the work on its square would bring nothing meanwhile
      const come = inLines(files, LINES, async f => {
        if (files.indexOf(f) >= LINES) await away.props.here; // all the work waits for the kit, so it has the line first
        try {
          const file = await (needed(f) ? bytes : once)(urlOf(f), { ...how, onBytes: n => { got += n; app.emit('town:bytes', { share: Math.min(1, got / total) }); } });
          const work = build(f, file); work.catch(() => {}); built.push(work);
        } catch (e) { left(f, e); }
      });
      await come.catch(() => {}); await Promise.allSettled(built); await Promise.all([come, ...built]); // all of it has ended before a failure is told, so that drop() finds every root
      if (!load.roots.length) throw new Error('nothing of the town came');
      await grove; await made; await Promise.all([...flying, ...sent]); // every shader asked for is built
    })();
    load.drop = () => { stop.abort(); return load.ready.catch(() => {}).then(() => load.roots.splice(0).forEach(away.drop)); };
    return load;
  }

  /** From the campus to the town. `at` and `stand`: begin round that spot, where `stand` puts the visitor (a link's view, what the search found); `opens`: the page opens there, under its own loading cover and without the film. */
  async function go({ at: begin = null, stand = null, opens = false, shots = SCENES.msu } = {}) {
    if (busy || app.away) return;
    busy = true; const my = ++trip, from = back = viewNow();
    app.follow?.stop?.(); app.route?.clear?.(); document.exitPointerLock?.();
    if (!opens) film.ahead('Bloomfield'); // the first picture of a long wait comes before the town's files
    const load = prepare({ begin, opens }), { roots } = load;
    try {
      const went = opens ? await load.ready.then(() => true) : await film.play({ shots, more: ALONG.campus, ready: load.ready, name: 'Bloomfield' });
      film.hold(); if (!went) { load.drop(); await restore(from); return; }
      await load.ready; const { came } = load, squares = createSquares([meta.far, ...meta.squares], (f, x, z) => offSquare(meta.ground, f, x, z)); for (const [f, root] of came) { keep(root, f); squares.came(f); }
      const placed = () => { // before the visitor stands there: they can wait for a square by name
        town = squares; const lawn = roots.map(lawnOf).find(Boolean) ?? new THREE.MeshStandardMaterial({ color: '#5f7a43', roughness: 1 }); // until the far country is in
        for (const square of squares.left) if (!square.wide) lay(square, lawn);
        app.trains?.visit(line); follow(squares, my);
      };
      const { low, usual } = heightsOf(meta.ground), { min, max } = meta.bounds;
      await away.enter({ id: 'bloomfield', ...meta, bounds: { min: [min[0], low, min[2]], max }, usual, arrival: meta.platform, level: (x, z) => levelOf(meta.ground, x, z), squares, land: { x0: min[0], z0: min[2], x1: max[0], z1: max[2], reach: REACH }, placed, stand, beforeLanding: opens || stand ? null : () => film.arrive(ARRIVAL.bloomfield, 'Bloomfield') }, roots);
      for (const root of roots) await compileReady(app.renderer, root, app.camera, app.scene, { into: app.look.drawTarget }); // for the town's lamps
      await away.props.ready();
      app.say('Bloomfield.');
      app.world.stow();
    } catch (e) {
      console.warn(e); app.toast('Bloomfield did not load. Try again.');
      if (app.away) home(); else load.drop();
      await restore(from);
    } finally { app.world.rest(false); busy = false; more?.(); await film.end(); }
  }
  /** The other squares, each in the place of its plain ground: the nearest to the visitor first, and before them one that somebody waits for, which comes also while the visitor arrives. With data saver on, those round the visitor. */
  function follow(squares, my) {
    let n = 0; const planting = job => apart(async () => { await halt; if (my !== trip) throw new Error('they have left'); return job(); }), plant = () => away.plant(planting).catch(e => { if (my === trip) console.warn(e); }); // the trees, lamps and props of TOGETHER squares in one go: that counts all that stand
    const known = new Set();
    /** Dressed, and its shaders built before it joins the scene: a picture that has to build one stands still for a second or two on some drivers. */
    const ready = async (root, turn) => { await away.dress(root, turn); await compileGently(app.renderer, root, app.camera, app.scene, { into: app.look.drawTarget, known, hidden: () => app.covered, pause: () => turn(() => {}) }); await app.world.sendGuest(root, () => my === trip); };
    more = bringSquares(squares, {
      lines: LINES, held: () => halt, wanted: () => my === trip, eye: () => app.focus(new THREE.Vector3()), reach: () => (busy ? 0 : app.saver && !whole ? ROUND : Infinity),
      load: f => fetchBytes(urlOf(f)), unpack, dress: ready, drop: away.drop, points, missed() { if (!quiet) app.emit('town:missed', {}); quiet = true; }, add: (root, f) => { quiet = false; lift(f.file); keep(root, f); away.add(root); if (f.wide) { const lawn = lawnOf(root); for (const mesh of plain.values()) mesh.material = lawn; } else if (offSquare(meta.ground, f, app.player.position.x, app.player.position.z) === 0) app.settle(); if (++n % TOGETHER === 0) plant(); }, apart, rested() { lastAsk = ''; if (squares.settled) { app.world.bringHorizon(); app.emit('town:complete'); } return plant(); }, // the device has kept more files meanwhile
    });
    squares.onAsk(more);
  }
  const apart = inOrder(sharing(() => app.world.turn())); // the work on the squares for a visitor who walks: one job after each picture, and small ones together
  function home(stop = { ...back.at, face: { x: back.at.x, z: back.at.z - 1 } }) { trip++; more = town = null; whole = quiet = false; lastAsk = ''; stood.clear(); [...plain.keys()].forEach(lift); fine.clear(); app.trains?.visit(null); away.leave(stop); }
  /** Back to the campus: to `stop` (ride-math.js STOPS), or to the spot `at`, where `stand` puts the visitor. */
  async function leave(stop, stand = null, at = null) {
    if (busy || app.away !== 'bloomfield') return;
    if (!stand) stop ??= STOPS.heights;
    busy = true; app.follow?.stop?.(); document.exitPointerLock?.(); const from = viewNow(), spot = stop ?? at; let resume;
    const stay = () => { halt = null; resume?.(); more?.(); app.world.stow(); return restore(from); }; // the walker may stand where a square is still to come: the squares go on first
    let rush = false; halt = new Promise(r => { resume = r; }); // the line and the page are for the way home: each square that comes in holds the picture, and the town goes when the film ends. "Go back" brings the rest
    try {
      film.ahead('Montclair');
      const campus = app.world.unstow(inOrder(sharing(() => (rush ? soon() : pause()), () => (rush ? RUSH_MS : HOME_MS)))), ready = spot ? app.world.early(spot.x, spot.z) : Promise.resolve(); campus.catch(() => {}); // told below
      const went = await film.play({ shots: HOME, more: ALONG.town, day: () => line.plan(line.service.timetables[0], {}), ready, name: 'Montclair' });
      film.hold(); if (!went) { await stay(); return; }
      rush = true; // the film is over, or the visitor has skipped it: what is left comes at once
      try { await Promise.all([ready, campus]); } catch (e) { console.warn(e); app.toast('Montclair did not load. Try again.'); await stay(); return; }
      film.hold(); home(stop);
      if (stop) {
        await film.arrive(stop === STOPS.msu ? ARRIVAL.msu : ARRIVAL.heights, 'Montclair');
        await away.land(stop);
      } else await stand();
      if (!stop) app.say('Montclair.'); // at a station its name is said (away.land)
    } finally { halt = null; resume?.(); busy = false; more?.(); await film.end(); }
  }
  function viewNow() { return { mode: app.state.mode, eye: app.camera.position.clone(), look: app.camera.quaternion.clone(), aim: app.controls.target.clone(), at: app.player.position.clone() }; }
  async function restore({ mode, eye, look, aim, at }) {
    app.camera.position.copy(eye); app.camera.quaternion.copy(look); app.camera.updateMatrixWorld(); // the walker and the flyer look where the camera does
    await app.setMode(mode, mode === 'walk' ? { at: { x: at.x, y: at.y, z: at.z } } : undefined);
    if (mode === 'orbit') { app.camera.position.copy(eye); app.controls.target.copy(aim); app.controls.update(); }
    app.invalidate();
  }
  /** What data saver holds back of the town, for the button in About: { whole, left, share }, bytes and a share of them; null when nothing is. */
  function rest() {
    if (!town || !app.saver || town.settled) return null;
    const sum = list => list.reduce((n, f) => n + f.bytes, 0), left = sum(town.left);
    return { whole, left, share: 1 - left / sum([meta.far, ...meta.squares]) };
  }
  app.townRest = rest; app.loadTown = () => { whole = true; more?.(); };
  return { go, leave, know, get busy() { return busy; } };
}
