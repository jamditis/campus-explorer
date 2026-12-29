// Hidden NJ Transit ride from a station in Montclair (`STOPS`, ride-math.js) to downtown Newark, and back to the stop the
// visitor chooses (ride-home.js). Loaded after the trains (app.js). Cutscenes of the train (ride-film.js) stand for the way,
// and one place gives way to the other under their black. newark.glb is fetched only when the visitor boards. While Newark is shown, Montclair's groups
// stay in the same Three.js scene but hidden, and campus-only per-frame work pauses. Returning disposes Newark.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { boardingTrain, watchedTrain, berths, carDistance, newarkTrain, BOARD_M, STOPS } from './ride-math.js';
import { SCENES } from './ride-scenes.js';
import { createRideFilm } from './ride-film.js';
import { createRideHome } from './ride-home.js';
import { carPose, consist, parseTracks } from './trains-math.js';
import { compileReady } from './compile.js';

// what stays in the scene while the campus is hidden; the trees (trees.js) show those of the place that is shown
const KEEP = o => o.isLight || o.type === 'Sky' || /^(night_sky|avatar|newark|wx_|tree_impostors|grown_|far_trees|lamp_glow)/.test(o.name || '');

/** `trees`: the trees of the page (trees.js). */
export async function createRide(app, { trees }) {
  const { THREE } = app;
  let meta;
  try { meta = await (await fetch('./viewer/newark.json')).json(); } catch { return null; }

  const { cars } = consist(), rails = parseTracks({ routes: { newark: { points: meta.track.flat() } } }).routes.newark;
  let newark = null, loading = null, riding = false, held = [];
  let saved = null; // Montclair bounds, limit, spawn, labels, map

  const prompt = el('button', { type: 'button', id: 'ride-board', className: 'ride-board', hidden: true, 'aria-keyshortcuts': 'E' });
  prompt.innerHTML = '<kbd>E</kbd><span>Board to Newark</span>'; // the key shows where there is a keyboard (style.css)
  const next = el('p', { id: 'ride-next', className: 'ride-board', hidden: true }); // on a platform with no train at it: when the next one comes
  document.body.append(prompt, next);
  const film = createRideFilm(app);
  prompt.addEventListener('click', () => board());
  const home = createRideHome({ stops: STOPS, ride: rideBack });
  document.addEventListener('keydown', e => {
    if (e.code !== 'KeyE' || prompt.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    e.preventDefault(); board();
  });

  function carsOf(t) {
    const route = app.trains.tracks.routes[t.route];
    return cars.map(car => {
      const p = carPose(route, t.s, car, {});
      return { x: p.x, z: p.z };
    });
  }
  /** The first of `trains` (a train, or a berth: where one would stand) that the walker is beside, or null. */
  function beside(trains, cars) {
    if (!app.trains || app.away || riding) return null;
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) return null;
    const p = app.player.position;
    return boardingTrain(trains(), p.x, p.z, cars);
  }
  /** The train that a visitor can board: beside the walker on the platform, or the one that stands at the station the wide view looks at (Watch). */
  function standing() {
    if (app.state.mode !== 'orbit') return beside(() => app.trains.now, carsOf);
    return !app.trains || app.away || riding || app.view.owner ? null : watchedTrain(app.trains.now, app.controls.target, app.camera.position);
  }
  let places = null, told = { stop: null, at: 0 };
  /** The walker stands on a platform, no train does: say when the next one comes, looked up again after 5 s. */
  function showNext(wanted) {
    const stop = (wanted && beside(() => places ??= berths(app.trains.tracks.routes, carsOf), b => b.cars)?.at) || null, now = performance.now();
    if (stop === told.stop && now - told.at < 4900) return;
    told = { stop, at: now };
    const text = stop ? app.trains.next(stop) : '';
    if (text !== next.textContent) next.textContent = text;
    next.hidden = !text;
  }
  function check() {
    if (riding) return;
    if (app.away === 'newark') {
      const p = app.player.position;
      home.beside(app.state.mode === 'walk' && app.player.placed && !app.player.busy && app.trains?.now.some(t => t.at && carDistance(carsOf(t), p.x, p.z) < BOARD_M));
      return;
    }
    const here = standing();
    prompt.hidden = !here; showNext(!here);
  }

  /** One trip: `go` ends under the black, and the place that it leads to shows when it is over, however it ends. */
  async function trip(go) {
    riding = true; prompt.hidden = true; showNext(false); home.show(false);
    try { await go(); } finally { riding = false; home.show(app.away === 'newark'); check(); }
  }

  async function board() {
    const t = riding ? null : standing();
    if (!t) return;
    const { mode } = app.state, { x, y, z } = app.player.position, eye = app.camera.position.clone(), turn = app.camera.quaternion.clone(), aim = app.controls.target.clone();
    await trip(async () => {
      app.follow?.stop?.(); app.route?.clear?.(); document.exitPointerLock?.();
      const load = loadNewark(); load.catch(() => {}); // told below, after the scene
      await film.cover(); await film.play(SCENES[t.at], 'Newark');
      try {
        await load; await enterNewark();
        await compileReady(app.renderer, newark, app.camera, app.scene, { into: app.look.drawTarget }); // or the first picture stands still for its shaders
      } catch (e) {
        console.warn(e); app.toast('The train did not leave. Try again.');
        if (app.away) { leaveNewark(STOPS[t.at]); await land(STOPS[t.at]); }
        else {
          app.camera.position.copy(eye); app.camera.quaternion.copy(turn); app.controls.target.copy(aim);
          if (mode === 'walk') await app.setMode('walk', { at: { x, y, z } });
        }
      } finally { await film.end(); }
    });
  }

  function loadNewark() {
    if (newark) return Promise.resolve(newark);
    if (loading) return loading;
    loading = (async () => {
      const got = await fetch('./models/newark/newark.glb');
      if (!got.ok) throw new Error(`newark.glb: ${got.status}`);
      const buf = await got.arrayBuffer();
      const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
      const gltf = await loader.parseAsync(buf, './models/newark/');
      const root = gltf.scene; root.name = 'newark'; root.visible = false;
      trees.prepare(root); // its trees are drawn as those of the campus are: from the file comes only where each stands, how large it is and of what kind
      app.look.decorate(root); // the campus's own materials: textures, wet and snow, the windows' lights
      newark = root;
      return root;
    })().catch(e => { loading = null; throw e; });
    return loading;
  }

  function hideCampus() {
    held = [];
    for (const o of app.scene.children) {
      if (KEEP(o)) continue;
      held.push([o, o.visible]); o.visible = false;
    }
    app.world.holdCampus(true);
  }
  function showCampus() {
    for (const [o, v] of held) o.visible = v;
    held = [];
    app.world.holdCampus(false);
  }

  async function enterNewark() {
    saved = {
      bounds: app.bounds.clone(), limit: app.limit, spawn: app.spawn, home: app.home,
      labels: app.tools?.labels?.visible, map: app.tools?.hud?.map,
    };
    hideCampus();
    newark.visible = true;
    if (!newark.parent) app.scene.add(newark);
    newark.updateMatrixWorld(true);
    app.world.useGuest(newark); app.clocks.add(newark); app.look.visit(newark);
    app.trains?.visit(rails, second => newarkTrain(meta.stand, second)); // the train back stands at the platform
    app.away = 'newark'; document.body.classList.add('in-newark'); trees.visit(newark);
    app.bounds.min.set(...meta.bounds.min); app.bounds.max.set(...meta.bounds.max);
    app.limit = { ...meta.limit };
    app.home = { x: meta.spawn.x, z: meta.spawn.z };
    app.spawn = () => ({ ...meta.spawn, face: meta.spawn.lookAt });
    app.tools?.labels?.setVisible(false);
    app.tools?.hud?.setMap(false);
    app.look.invalidateShadows(); app.invalidate();
    const { x, y, z, lookAt } = meta.spawn; // the platform's floor by its height: from above, its roof is the ground
    await app.setMode('walk', { at: { x, y, z } });
    app.player.faceToward(lookAt.x, lookAt.z);
    app.player.pitch = Math.atan2(lookAt.y - y - 1.65, Math.hypot(lookAt.x - x, lookAt.z - z));
    app.player.refresh();
    app.say('Newark Broad Street station.');
  }

  /** From Newark to a stop of STOPS, from any place and mode. */
  async function rideBack(stop) {
    if (riding || app.away !== 'newark') return;
    const to = STOPS[stop];
    await trip(async () => {
      document.exitPointerLock?.();
      await film.cover(); await film.play(SCENES.newark, to.name);
      try { leaveNewark(to); await land(to); } finally { await film.end(); }
    });
  }

  /** Newark goes, and the campus comes back with the eye at `stop`. */
  function leaveNewark(stop) {
    app.trains?.visit(null); app.look.visit(null); app.clocks.forget(newark); app.world.clearGuest();
    disposeNewark();
    newark = null; loading = null;
    app.away = null; document.body.classList.remove('in-newark');
    if (saved) {
      app.bounds.copy(saved.bounds); app.limit = saved.limit; app.spawn = saved.spawn; app.home = saved.home;
      if (saved.labels) app.tools?.labels?.setVisible(true);
      if (saved.map) app.tools?.hud?.setMap(true);
      saved = null;
    }
    look(stop); showCampus(); trees.leave();
    app.look.invalidateShadows(); app.invalidate();
  }
  /** The eye of a visitor who stands at `stop`, looking along the platform. */
  function look({ x, y, z, face }) {
    const eye = y + 1.65;
    app.camera.position.set(x, eye, z); app.camera.lookAt(face.x, eye, face.z);
  }
  /**
   * The visitor stands at `stop`. The platform's floor is known by its height, not asked for from above, where the canopy lies over it. A phone does not hold the platform
   * yet, only the squares near the visitor: the walk waits for it (player.js teleport), and the eye is there before that, as the place in Newark lies under the campus's ground.
   */
  async function land(stop) {
    const { name, x, y, z } = stop;
    look(stop); await app.setMode('walk', { at: { x, y, z } }); // the walker looks where the camera does
    const p = app.player.position; // where the campus begins, if the platform's files did not come
    if (app.player.placed && Math.hypot(p.x - x, p.z - z) < 2) app.say(`${name} station.`);
  }

  function disposeNewark() {
    if (!newark) return;
    app.look.forget(newark);
    newark.traverse(o => {
      if (!o.isMesh) return;
      o.geometry?.dispose();
      for (const m of [].concat(o.material)) {
        if (!m) continue;
        for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap']) m[k]?.dispose();
        m.dispose();
      }
    });
    app.scene.remove(newark);
  }

  app.on('camera', check);
  app.on('mode', check);
  app.on('frame', check);
  app.on('trains', check); // with no train on the line nothing moves, so no frame comes
  check();

  return {
    get where() { return app.away; },
    get loaded() { return !!newark; },
    /** How far along its track in Newark the middle of the standing train is (ride-film.js). */
    stand: meta.stand,
    board, rideBack, check,
    /** Test hook: stand in Newark, or at a stop in Montclair, without a train or a cutscene. */
    async go(where) {
      if (where === 'newark') await trip(async () => { await loadNewark(); await enterNewark(); });
      else if (app.away === 'newark') await trip(async () => { leaveNewark(STOPS[where]); await land(STOPS[where]); });
    },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
