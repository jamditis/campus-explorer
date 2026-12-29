// Hidden NJ Transit ride from a station in Montclair (`STOPS`, ride-math.js) to downtown Newark, and back to the stop the
// visitor chooses (ride-home.js); or only as far as Bloomfield (bloomfield.js), and back from its two stations. Loaded after the trains (app.js). Cutscenes of the train (ride-film.js) stand for the way,
// and one place gives way to the other under their black. newark.glb is fetched only when the visitor boards. While Newark is shown,
// the campus waits in the same scene (away.js). Returning disposes Newark.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { boardingTrain, watchedTrain, berths, carDistance, newarkTrain, BOARD_M, STOPS } from './ride-math.js';
import { SCENES } from './ride-scenes.js';
import { rideFilm } from './ride-film.js';
import { createRideHome } from './ride-home.js';
import { carPose, consist, parseTracks } from './trains-math.js';
import { compileReady } from './compile.js';

/** `away`: another place in the campus's scene (away.js). */
export async function createRide(app, { away }) {
  const { THREE } = app;
  let meta;
  try { meta = await (await fetch('./viewer/newark.json')).json(); } catch { return null; }

  const { cars } = consist(), rails = parseTracks({ routes: { newark: { points: meta.track.flat() } } }).routes.newark;
  let newark = null, loading = null, riding = false;

  const button = (id, key, to) => { // the key shows where there is a keyboard (style.css)
    const b = el('button', { type: 'button', id, className: 'ride-board', hidden: true, 'aria-keyshortcuts': key });
    b.innerHTML = `<kbd>${key}</kbd><span>Board to ${to}</span>`; b.addEventListener('click', () => board(to)); return b;
  };
  const prompt = button('ride-board', 'E', 'Newark'), nearer = button('ride-town', 'B', 'Bloomfield');
  const next = el('p', { id: 'ride-next', className: 'ride-board', hidden: true }); // on a platform with no train at it: when the next one comes
  document.body.append(nearer, prompt, next);
  const film = rideFilm(app);
  const home = createRideHome({ stops: STOPS, ride: rideBack });
  document.addEventListener('keydown', e => {
    if (!['KeyE', 'KeyB'].includes(e.code) || prompt.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    e.preventDefault(); board(e.code === 'KeyB' ? 'Bloomfield' : 'Newark');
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
    if (!app.trains || riding) return null;
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) return null;
    const p = app.player.position;
    return boardingTrain(trains(), p.x, p.z, cars);
  }
  /** The train that a visitor can board: beside the walker on the platform, or the one that stands at the station the wide view looks at (Watch). */
  function standing() {
    if (app.state.mode !== 'orbit') return beside(() => app.trains.now, carsOf);
    return !app.trains || app.away || riding || app.view.owner ? null : watchedTrain(app.trains.now, app.controls.target, app.camera.position);
  }
  let places = null, of = null, told = { stop: null, at: 0 };
  /** The walker stands on a platform, no train does: say when the next one comes, looked up again after 5 s. */
  function showNext(wanted) {
    if (of !== app.away) { of = app.away; places = null; } // Bloomfield has stations of its own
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
    prompt.hidden = nearer.hidden = !here || !!app.away; home.beside(here && app.away); showNext(!here);
  }

  /** One trip: `go` ends under the black, and the place that it leads to shows when it is over, however it ends. */
  async function trip(go) {
    riding = true; prompt.hidden = nearer.hidden = true; showNext(false); home.show(false);
    try { await go(); } finally { riding = false; home.show(app.away === 'newark'); check(); }
  }

  async function board(to = 'Newark') {
    const t = riding || app.away ? null : standing();
    if (!t) return;
    const { mode } = app.state, { x, y, z } = app.player.position, eye = app.camera.position.clone(), turn = app.camera.quaternion.clone(), aim = app.controls.target.clone();
    /** Back to where the visitor boarded: the place did not load. */
    const stay = async () => {
      app.camera.position.copy(eye); app.camera.quaternion.copy(turn); app.controls.target.copy(aim);
      if (mode === 'walk') await app.setMode('walk', { at: { x, y, z } });
    };
    await trip(async () => {
      app.follow?.stop?.(); app.route?.clear?.(); document.exitPointerLock?.();
      if (to === 'Bloomfield') { // it covers the page itself, and brings the visitor back here if it does not load
        await film.cover(); await film.play(SCENES[t.at], to);
        if (!await app.toBloomfield({ arrive: true, from: { mode, eye, look: turn, aim, at: { x, y, z } } })) { await stay(); await film.end(); }
        return;
      }
      const load = loadNewark(); load.catch(() => {}); // told below, after the scene
      await film.cover(); await film.play(SCENES[t.at], 'Newark');
      try {
        await load; await enterNewark();
        await compileReady(app.renderer, newark, app.camera, app.scene, { into: app.look.drawTarget }); // or the first picture stands still for its shaders
      } catch (e) {
        console.warn(e); app.toast('The train did not leave. Try again.');
        if (app.away) { leaveNewark(STOPS[t.at]); await away.land(STOPS[t.at]); }
        else await stay();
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
      away.dress(root);
      newark = root;
      return root;
    })().catch(e => { loading = null; throw e; });
    return loading;
  }

  async function enterNewark() {
    const placed = () => app.trains?.visit({ routes: { newark: rails }, trainAt: second => newarkTrain(meta.stand, second) }); // the train back stands at the platform
    await away.enter({ id: 'newark', ...meta, placed }, [newark]);
    app.say('Newark Broad Street station.');
  }

  /** From Newark or Bloomfield to a stop of STOPS, from any place and mode. */
  async function rideBack(stop) {
    if (riding || !app.away) return;
    const to = STOPS[stop];
    if (app.away !== 'newark') { await trip(() => app.toMontclair(to)); return; }
    await trip(async () => {
      document.exitPointerLock?.();
      await film.cover(); await film.play(SCENES.newark, to.name);
      try { leaveNewark(to); await away.land(to); } finally { await film.end(); }
    });
  }

  /** Newark goes, and the campus comes back with the eye at `stop`. */
  function leaveNewark(stop) { app.trains?.visit(null); away.leave(stop); newark = null; loading = null; }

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
      else if (app.away === 'newark') await trip(async () => { leaveNewark(STOPS[where]); await away.land(STOPS[where]); });
    },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
