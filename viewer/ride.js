// Hidden NJ Transit ride from Montclair State University station to downtown Newark, and back. Loaded after the
// trains (app.js). newark.glb is fetched only when the visitor boards. While Newark is shown, Montclair's groups
// stay in the same Three.js scene but hidden, and campus-only per-frame work pauses. Returning disposes Newark.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { boardingTrain, nearReturn, ridePose, easeRide, atlasCell, RIDE_S } from './ride-math.js';
import { carPose, consist, pointAt } from './trains-math.js';
import { buildTrainModel } from './train-model.js';
import { paintTrain, SHEET } from './train-paint.js';
import { canvasTexture } from './canvas-texture.js';

const KEY = 'campus-newark-ride';
const KEEP = o => o.isLight || o.type === 'Sky' || /^(night_sky|avatar|newark|newark_return|wx_)/.test(o.name || '');

export async function createRide(app) {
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
      // Newark's palette and leaf cards keep the export's own materials: campus decorate expects tile categories
      root.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = o.receiveShadow = true;
        for (const m of [].concat(o.material)) {
          if (!m) continue;
          if (m.map) m.map.anisotropy = 4;
          if (/^Leaf_/i.test(m.name)) {
            // the export tints these cards yellow; the atlas already holds the leaf colour (UNVERIFIED, set by eye)
            m.color.set('#ffffff'); m.alphaTest = Math.max(m.alphaTest || 0, 0.45); m.transparent = false; m.side = THREE.DoubleSide; m.userData.leaf = true;
            repairLeafUVs(o.geometry);
          }
        }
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
    app.away = 'newark';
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
    showCampus();
    app.look.invalidateShadows(); app.invalidate();
    const x = -25, z = -1075;
    const g = app.world.groundAt(x, z);
    await app.setMode('walk', { at: { x, y: g, z } });
    app.say('Montclair State University station.');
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

/** newark.glb leaf cards arrived with every UV at (0, 1), a transparent corner of the atlas, so the cards vanished. Rebuild UVs per card. */
function repairLeafUVs(geo) {
  const uv = geo.attributes.uv, pos = geo.attributes.position, idx = geo.index;
  if (!uv || !pos || !idx) return;
  let flat = true;
  for (let i = 1; i < uv.count && flat; i++) if (uv.getX(i) !== uv.getX(0) || uv.getY(i) !== uv.getY(0)) flat = false;
  if (!flat) return;
  const parent = Int32Array.from({ length: pos.count }, (_, i) => i);
  const find = i => parent[i] === i ? i : (parent[i] = find(parent[i]));
  for (let i = 0; i < idx.count; i += 3) {
    const a = find(idx.getX(i)), b = find(idx.getX(i + 1)), c = find(idx.getX(i + 2));
    parent[b] = a; parent[c] = a;
  }
  const cards = new Map();
  for (let i = 0; i < pos.count; i++) {
    const r = find(i); if (!cards.has(r)) cards.set(r, []);
    cards.get(r).push(i);
  }
  let n = 0;
  for (const verts of cards.values()) {
    if (verts.length < 3) continue;
    const cell = atlasCell(n++);
    // card axes from the first vertex to the two farthest corners
    const ox = pos.getX(verts[0]), oy = pos.getY(verts[0]), oz = pos.getZ(verts[0]);
    let ax = 0, ay = 0, az = 0, bx = 0, by = 0, bz = 0, best = 0;
    for (const i of verts) {
      const dx = pos.getX(i) - ox, dy = pos.getY(i) - oy, dz = pos.getZ(i) - oz, d = dx * dx + dy * dy + dz * dz;
      if (d > best) { best = d; ax = dx; ay = dy; az = dz; }
    }
    best = 0;
    for (const i of verts) {
      const dx = pos.getX(i) - ox, dy = pos.getY(i) - oy, dz = pos.getZ(i) - oz;
      const cx = ay * dz - az * dy, cy = az * dx - ax * dz, cz = ax * dy - ay * dx, d = cx * cx + cy * cy + cz * cz;
      if (d > best) { best = d; bx = dx; by = dy; bz = dz; }
    }
    const al = Math.hypot(ax, ay, az) || 1, bl = Math.hypot(bx, by, bz) || 1;
    for (const i of verts) {
      const dx = pos.getX(i) - ox, dy = pos.getY(i) - oy, dz = pos.getZ(i) - oz;
      const u = Math.min(1, Math.max(0, (dx * ax + dy * ay + dz * az) / (al * al)));
      const v = Math.min(1, Math.max(0, (dx * bx + dy * by + dz * bz) / (bl * bl)));
      uv.setXY(i, cell.u0 + u * (cell.u1 - cell.u0), cell.v0 + v * (cell.v1 - cell.v0));
    }
  }
  uv.needsUpdate = true;
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
