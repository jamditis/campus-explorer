// Hidden NJ Transit ride from a station in Montclair (`STOPS`, ride-math.js) to downtown Newark, and back to the stop the
// visitor chooses (ride-home.js). Loaded after the trains (app.js). newark.glb is fetched only when the visitor boards. While Newark is shown, Montclair's groups
// stay in the same Three.js scene but hidden, and campus-only per-frame work pauses. Returning disposes Newark.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { boardingTrain, berths, nearReturn, ridePose, easeRide, RIDE_S, STOPS } from './ride-math.js';
import { createRideHome } from './ride-home.js';
import { carPose, consist, pointAt } from './trains-math.js';
import { buildTrainModel } from './train-model.js';
import { paintTrain, SHEET } from './train-paint.js';
import { canvasTexture } from './canvas-texture.js';

// what stays in the scene while the campus is hidden; the trees (trees.js) show those of the place that is shown
const KEEP = o => o.isLight || o.type === 'Sky' || /^(night_sky|avatar|newark|newark_return|wx_|tree_impostors|grown_|far_trees)/.test(o.name || '');

/** `trees`: the trees of the page (trees.js). */
export async function createRide(app, { trees }) {
  const { THREE } = app;
  let meta;
  try { meta = await (await fetch('./viewer/newark.json')).json(); } catch { return null; }

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const { cars } = consist();
  let newark = null, loading = null, riding = false, skip = false, held = [];
  let saved = null; // Montclair bounds, limit, spawn, labels, map
  let returnTrain = null;

  const prompt = el('button', { type: 'button', id: 'ride-board', className: 'ride-board', hidden: true });
  const card = el('div', { id: 'ride-card', className: 'ride-card', hidden: true });
  const cardText = el('p'), skipBtn = el('button', { type: 'button' });
  skipBtn.textContent = 'Skip';
  const next = el('p', { id: 'ride-next', className: 'ride-board', hidden: true }); // on a platform with no train at it: when the next one comes
  card.append(cardText, skipBtn);
  document.body.append(prompt, next, card);
  skipBtn.addEventListener('click', () => { skip = true; });
  prompt.addEventListener('click', () => board());
  const home = createRideHome({ stops: STOPS, ride: rideBack });
  document.addEventListener('keydown', e => {
    if (riding && e.key === 'Escape') { skip = true; return; }
    if (e.key !== 'Enter' && e.key !== ' ') return;
    if (prompt.hidden || e.target.closest?.('input, textarea, select, [contenteditable], dialog, button')) return;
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
  const standing = () => beside(() => app.trains.now, carsOf);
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
  function showPrompt(text) {
    if (!text) { prompt.hidden = true; return; }
    prompt.hidden = false; prompt.textContent = text;
  }

  function check() {
    if (riding) return;
    if (app.away === 'newark') {
      const p = app.player.position;
      home.beside(app.state.mode === 'walk' && app.player.placed && !app.player.busy && nearReturn(p.x, p.z, meta.returnBoarding));
      return;
    }
    const here = standing();
    showPrompt(here ? 'Board the train to Newark' : ''); showNext(!here);
  }

  /** One ride, with its card on the screen until it is over, however it ends. */
  async function trip(to, go) {
    riding = true; skip = false; showPrompt(''); showNext(false); home.show(false);
    card.hidden = false; cardText.textContent = `Riding to ${to}`; skipBtn.textContent = 'Skip';
    try { await go(); } finally { riding = false; card.hidden = true; home.show(app.away === 'newark'); check(); }
  }

  async function board() {
    const t = riding ? null : standing();
    if (!t) return;
    await trip('Newark', async () => {
      const { x, y, z } = app.player.position, eye = app.camera.position.clone(), turn = app.camera.quaternion.clone();
      app.follow?.stop?.(); app.route?.clear?.();
      const load = loadNewark(); load.catch(() => {}); // told below, after the ride
      await playRide(t);
      try { await load; await enterNewark(); } catch (e) {
        console.warn(e); app.toast('The train to Newark did not get there. You are back on the platform: try again.');
        if (app.away) await leaveNewark(STOPS[t.at]);
        else { app.camera.position.copy(eye); app.camera.quaternion.copy(turn); await app.setMode('walk', { at: { x, y, z } }); }
      }
    });
  }

  function playRide(t) {
    if (calm) return Promise.resolve();
    const route = app.trains.tracks.routes[t.route];
    // toward New York: inbound routes run that way; outbound, ride back along the line
    const towardNy = t.route.startsWith('in') ? 1 : -1;
    const s0 = t.s, s1 = t.s + towardNy * 420;
    const at = s => { const p = []; pointAt(route, s, p); const q = []; pointAt(route, s + towardNy * 8, q);
      return { x: p[0], y: p[1], z: p[2], yaw: Math.atan2(q[0] - p[0], q[2] - p[2]) }; };
    return animateRide(u => ridePose(u, s0, s1, at));
  }

  function animateRide(poseAt) {
    return new Promise(done => {
      const t0 = performance.now();
      if (app.state.mode !== 'orbit') app.setMode('orbit');
      const tick = now => {
        if (skip) { done(); return; }
        const u = easeRide((now - t0) / (RIDE_S * 1000));
        const p = poseAt(u);
        app.camera.position.set(p.x, p.y, p.z);
        app.controls.target.set(p.tx, p.ty, p.tz);
        app.controls.update(); app.invalidate();
        if (u >= 1) done(); else requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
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
      // the rest keeps the export's own materials: campus decorate expects tile categories
      root.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = o.receiveShadow = true;
        for (const m of [].concat(o.material)) if (m?.map) m.map.anisotropy = 4;
      });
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
    app.world.useGuest(newark);
    app.away = 'newark'; document.body.classList.add('in-newark'); trees.visit(newark, meta.sunk);
    app.bounds.min.set(...meta.bounds.min); app.bounds.max.set(...meta.bounds.max);
    app.limit = { ...meta.limit };
    app.home = { x: meta.spawn.x, z: meta.spawn.z };
    app.spawn = () => ({ x: meta.spawn.x, z: meta.spawn.z, face: meta.spawn.lookAt });
    app.tools?.labels?.setVisible(false);
    app.tools?.hud?.setMap(false);
    placeReturnTrain();
    app.look.invalidateShadows(); app.invalidate();
    const g = app.world.groundAt(meta.spawn.x, meta.spawn.z) ?? meta.spawn.y;
    await app.setMode('walk', { at: { x: meta.spawn.x, y: g, z: meta.spawn.z } });
    app.player.faceToward(meta.spawn.lookAt.x, meta.spawn.lookAt.z);
    const eye = (app.world.groundAt(meta.spawn.x, meta.spawn.z) ?? meta.spawn.y) + 1.65;
    app.player.pitch = Math.atan2(meta.spawn.lookAt.y - eye, Math.hypot(meta.spawn.lookAt.x - meta.spawn.x, meta.spawn.lookAt.z - meta.spawn.z));
    app.player.refresh();
    app.say('Downtown Newark. The button Back to Montclair, or B, takes you home.');
  }

  function placeReturnTrain() {
    if (returnTrain) { app.scene.add(returnTrain); return; }
    const group = new THREE.Group(); group.name = 'newark_return';
    const scale = app.world.profile === 'lite' ? 0.5 : 1;
    const map = canvasTexture(SHEET.w * scale, g => { g.scale(scale, scale); paintTrain(g); }, SHEET.h * scale);
    map.colorSpace = THREE.SRGBColorSpace;
    const material = new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness: 0.42, metalness: 0.25 });
    const model = buildTrainModel(THREE);
    const y = meta.returnBoarding.y, x = meta.returnBoarding.x - 4, z0 = meta.returnBoarding.z;
    // a short standing train on Broad Street, along the street (north-south)
    const parts = [
      { kind: 'cab', z: z0 + 13 },
      { kind: 'coach', z: z0 - 13 },
    ];
    for (const p of parts) {
      const mesh = new THREE.Mesh(model[p.kind], material);
      mesh.position.set(x, y, p.z); mesh.rotation.y = 0;
      mesh.castShadow = mesh.receiveShadow = true; group.add(mesh);
    }
    returnTrain = group; app.scene.add(group);
    group.updateMatrixWorld(true);
    group.traverse(o => { if (o.isMesh) app.world.addSolid(o); });
  }

  /** From Newark to a stop of STOPS, from any place and mode. */
  async function rideBack(stop) {
    if (riding || app.away !== 'newark') return;
    await trip(STOPS[stop].name, async () => {
      if (!calm) {
        const z0 = meta.returnBoarding.z, z1 = z0 + 280;
        await animateRide(u => {
          const z = z0 + (z1 - z0) * u;
          return { x: meta.returnBoarding.x + 4, y: meta.returnBoarding.y + 3.4, z, tx: meta.returnBoarding.x, ty: meta.returnBoarding.y + 2, tz: z + 18 };
        });
      }
      await leaveNewark(STOPS[stop]);
    });
  }

  /** Newark goes, the campus comes back, and the visitor stands at `stop`. */
  async function leaveNewark({ name, x, y, z, face }) {
    if (returnTrain) {
      returnTrain.traverse(o => { if (o.isMesh) app.world.removeSolid(o); });
      app.scene.remove(returnTrain);
    }
    app.world.clearGuest();
    disposeNewark();
    newark = null; loading = null;
    app.away = null; document.body.classList.remove('in-newark');
    if (saved) {
      app.bounds.copy(saved.bounds); app.limit = saved.limit; app.spawn = saved.spawn; app.home = saved.home;
      if (saved.labels) app.tools?.labels?.setVisible(true);
      if (saved.map) app.tools?.hud?.setMap(true);
      saved = null;
    }
    // Onto the platform. Its floor is known by its height, not asked for from above, where the canopy lies over it. A phone does not hold the platform yet, only the
    // squares near the visitor: the walk waits for it (player.js teleport), and the eye is there before that, as the place in Newark lies under the campus's ground.
    const eye = y + 1.65;
    app.camera.position.set(x, eye, z); app.camera.lookAt(face.x, eye, face.z);
    showCampus(); trees.leave();
    app.look.invalidateShadows(); app.invalidate();
    await app.setMode('walk', { at: { x, y, z } }); // the walker looks where the camera does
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
    if (returnTrain) {
      returnTrain.traverse(o => {
        if (!o.isMesh) return;
        o.geometry?.dispose();
        for (const m of [].concat(o.material)) { m.map?.dispose(); m.dispose(); }
      });
      returnTrain = null;
    }
  }

  app.on('camera', check);
  app.on('mode', check);
  app.on('frame', check);
  app.on('trains', check); // with no train on the line nothing moves, so no frame comes
  check();

  return {
    get where() { return app.away; },
    get loaded() { return !!newark; },
    board, rideBack, check,
    /** Test hook: stand in Newark, or at a stop in Montclair, without waiting for a train. */
    async go(where) {
      if (where === 'newark') await trip('Newark', async () => { await loadNewark(); await enterNewark(); });
      else if (app.away === 'newark') await trip(STOPS[where].name, () => leaveNewark(STOPS[where]));
    },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
