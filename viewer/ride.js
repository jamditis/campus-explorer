// Hidden NJ Transit ride from Montclair State University station to downtown Newark, and back. Loaded after the
// trains (app.js). newark.glb is fetched only when the visitor boards. While Newark is shown, Montclair's groups
// stay in the same Three.js scene but hidden, and campus-only per-frame work pauses. Returning disposes Newark.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { boardingTrain, nearReturn, ridePose, easeRide, RIDE_S, LANDING } from './ride-math.js';
import { carPose, consist, pointAt } from './trains-math.js';
import { buildTrainModel } from './train-model.js';
import { paintTrain, SHEET } from './train-paint.js';
import { canvasTexture } from './canvas-texture.js';

const KEY = 'campus-newark-ride';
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
  card.append(cardText, skipBtn);
  document.body.append(prompt, card);
  skipBtn.addEventListener('click', () => { skip = true; });
  prompt.addEventListener('click', () => board());
  document.addEventListener('keydown', e => {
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
  function standing() {
    if (!app.trains || app.away || riding) return null;
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) return null;
    const p = app.player.position;
    return boardingTrain(app.trains.now, p.x, p.z, carsOf);
  }
  function showPrompt(text) {
    if (!text) { prompt.hidden = true; return; }
    prompt.hidden = false; prompt.textContent = text;
  }

  function check() {
    if (riding) return;
    if (app.away === 'newark') {
      const p = app.player.position;
      const near = app.state.mode === 'walk' && app.player.placed && !app.player.busy
        && nearReturn(p.x, p.z, meta.returnBoarding);
      showPrompt(near ? 'Board the train to Montclair State' : '');
      return;
    }
    showPrompt(standing() ? 'Board the train to Newark' : '');
  }

  async function board() {
    if (riding) return;
    if (app.away === 'newark') return rideBack();
    const t = standing();
    if (!t) return;
    riding = true; skip = false; showPrompt('');
    app.follow?.stop?.(); app.route?.clear?.();
    card.hidden = false; cardText.textContent = 'Riding to Newark';
    skipBtn.textContent = 'Skip to Newark';
    const load = loadNewark();
    await playRide(t);
    try { await load; } catch (e) {
      riding = false; card.hidden = true;
      app.toast('The train to Newark did not load. Try again from the platform.');
      console.warn(e); return;
    }
    await enterNewark();
    riding = false; card.hidden = true;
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
      const buf = await (await fetch('./models/newark/newark.glb')).arrayBuffer();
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
    app.away = 'newark'; trees.visit(newark, meta.sunk);
    app.bounds.min.set(...meta.bounds.min); app.bounds.max.set(...meta.bounds.max);
    app.limit = { ...meta.limit };
    app.home = { x: meta.spawn.x, z: meta.spawn.z };
    app.spawn = () => ({ x: meta.spawn.x, z: meta.spawn.z, face: meta.spawn.lookAt });
    app.tools?.labels?.setVisible(false);
    app.tools?.hud?.setMap(false);
    placeReturnTrain();
    try { localStorage.setItem(KEY, '1'); } catch { /* private mode */ }
    const note = document.getElementById('finds'); if (note) note.hidden = false;
    app.look.invalidateShadows(); app.invalidate();
    const g = app.world.groundAt(meta.spawn.x, meta.spawn.z) ?? meta.spawn.y;
    await app.setMode('walk', { at: { x: meta.spawn.x, y: g, z: meta.spawn.z } });
    app.player.faceToward(meta.spawn.lookAt.x, meta.spawn.lookAt.z);
    const eye = (app.world.groundAt(meta.spawn.x, meta.spawn.z) ?? meta.spawn.y) + 1.65;
    app.player.pitch = Math.atan2(meta.spawn.lookAt.y - eye, Math.hypot(meta.spawn.lookAt.x - meta.spawn.x, meta.spawn.lookAt.z - meta.spawn.z));
    app.player.refresh();
    app.say('Downtown Newark. Walk to Broad Street to ride back to Montclair State.');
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

  async function rideBack() {
    riding = true; skip = false; showPrompt('');
    card.hidden = false; cardText.textContent = 'Riding to Montclair State';
    skipBtn.textContent = 'Skip to Montclair State';
    if (!calm) {
      const z0 = meta.returnBoarding.z, z1 = z0 + 280;
      await animateRide(u => {
        const z = z0 + (z1 - z0) * u;
        return { x: meta.returnBoarding.x + 4, y: meta.returnBoarding.y + 3.4, z, tx: meta.returnBoarding.x, ty: meta.returnBoarding.y + 2, tz: z + 18 };
      });
    }
    await leaveNewark();
    riding = false; card.hidden = true;
  }

  async function leaveNewark() {
    if (returnTrain) {
      returnTrain.traverse(o => { if (o.isMesh) app.world.removeSolid(o); });
      app.scene.remove(returnTrain);
    }
    app.world.clearGuest();
    disposeNewark();
    newark = null; loading = null;
    app.away = null;
    if (saved) {
      app.bounds.copy(saved.bounds); app.limit = saved.limit; app.spawn = saved.spawn; app.home = saved.home;
      if (saved.labels) app.tools?.labels?.setVisible(true);
      if (saved.map) app.tools?.hud?.setMap(true);
      saved = null;
    }
    // Onto the platform. Its floor is known by its height, not asked for from above, where the canopy lies over it. A phone does not hold the platform yet, only the
    // squares near the visitor: the walk waits for it (player.js teleport), and the eye is there before that, as the place in Newark lies under the campus's ground.
    const { x, y, z, face } = LANDING, eye = y + 1.65;
    app.camera.position.set(x, eye, z); app.camera.lookAt(face.x, eye, face.z);
    showCampus(); trees.leave();
    app.look.invalidateShadows(); app.invalidate();
    await app.setMode('walk', { at: { x, y, z } }); // the walker looks where the camera does
    const p = app.player.position; // where the campus begins, if the platform's files did not come
    if (app.player.placed && Math.hypot(p.x - x, p.z - z) < 2) app.say('Montclair State University station.');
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
  check();

  return {
    get where() { return app.away; },
    get loaded() { return !!newark; },
    board, check,
    /** Test hook: stand the ride in Newark, or back on campus, without waiting for a train. */
    async go(where) {
      if (where === 'newark') { riding = true; await loadNewark(); await enterNewark(); riding = false; card.hidden = true; }
      else if (app.away === 'newark') { riding = true; await leaveNewark(); riding = false; card.hidden = true; }
    },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
