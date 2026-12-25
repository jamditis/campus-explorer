// In the viewer's page, at capture time only: one film frame as a function of its state. Nothing of the viewer changes on
// disk; its own loop goes on (tiles, trees and textures come in), but it draws only when a frame of the film is asked for,
// so a software renderer that needs many seconds a draw draws each frame once.
//
// installStage runs in the page through Playwright: it must not use anything from this module's scope.

/** Drops and flakes have a least width in pixels: in a picture k times as large as the approved cut's they must be k times as wide, or the rain is weaker. Call it once, before the first shot. */
export const thicken = (page, k) => page.evaluate(async k => { const m = await import(new URL('viewer/weather-math.js', document.baseURI).href); for (const p of [m.RAIN, m.CURTAIN, m.SNOW, m.FLURRY]) p.px *= k; }, k);

/** Stars and the lamps of the city have a size in pixels: `k` times as large, also those that load later. */
export const enlarge = (page, k) => page.evaluate(k => {
  const { app } = window.__campus, seen = new WeakSet(), own = app.look.update;
  const dots = () => app.scene.traverse(o => {
    const u = o.isPoints && o.material.uniforms; if (!u || seen.has(o)) return; seen.add(o);
    if (u.pxScale) u.pxScale.value = app.renderer.getPixelRatio() * k; // viewer/sky.js
    if (u.skDot) { const before = o.onBeforeRender; o.onBeforeRender = (...a) => { before(...a); u.skDot.value *= k; }; } // viewer/skyline.js sets it before each picture
  });
  app.look.update = (...a) => { dots(); return own(...a); };
}, k);

/** The viewer's chance is the same in every run: the same grass blades and drops in each picture (for `open`'s init). */
export const sameChance = () => { let s = 7; Math.random = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

/** Installs window.__film on a viewer page (window.__campus must be there). */
export function installStage() {
  const c = window.__campus, { app, THREE, camera, controls } = c, { look, world } = app, sun = look.sun;
  const until = (ok, ms = Infinity) => new Promise(done => { const end = performance.now() + ms; const tick = () => (ok() ? done(true) : performance.now() > end ? done(false) : setTimeout(tick, 50)); tick(); });
  const random = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const hash = (i, j) => random(Math.imul(i, 73856093) ^ Math.imul(j, 19349663));

  // ---- the loop draws nothing by itself ----
  const render = look.render.bind(look), update = look.update.bind(look);
  look.render = () => {};
  let box = null, shadowKey = '', pending = true, shadowLive = false;
  /** The shadow map covers the shot's own box: it stands still, so its edges do not crawl, and is drawn again only when the light, a train or the trees change. */
  look.update = (target, settle) => {
    if (film.beat !== null) look.beacons.beat(film.beat); // else the red lamps of a tall tower keep the viewer's own clock
    update(target, settle);
    if (!box) return;
    const d = new THREE.Vector3().subVectors(sun.position, sun.target.position).normalize(), sc = sun.shadow.camera, h = box.half, R = h * 1.5 + 160;
    sc.left = sc.bottom = -h; sc.right = sc.top = h; sc.near = 10; sc.far = 10 + 2 * R; sc.updateProjectionMatrix();
    sun.target.position.set(...box.focus); sun.position.set(...box.focus).addScaledVector(d, R + 10); sun.target.updateMatrixWorld();
    const texel = 2 * h / sun.shadow.mapSize.x; // the viewer's bias is for a box 4 km deep; this one is as deep as it must be, so shadows meet the feet of things
    sun.shadow.bias = -(d.y > 0.9 ? 0.4 + 0.7 * texel : 0.06 + (box.slack ? box.slack * Math.min(4, Math.sqrt(1 - d.y * d.y) / Math.max(d.y, 0.01)) : 0.8) * texel) / (2 * R); // `slack`: seen from high up over a coarse map, flat lawns would show bands of their own shade
    const key = `${box.focus}|${h}|${d.toArray().map(v => v.toFixed(4))}`;
    if (key !== shadowKey) { pending = true; shadowKey = key; }
    sun.shadow.needsUpdate = pending;
  };

  // ---- smooth edges: the look of High draws into targets of its own, which have no multisampling ----
  const setTarget = app.renderer.setRenderTarget.bind(app.renderer);
  app.renderer.setRenderTarget = (t, ...rest) => {
    if (t?.depthTexture && t.samples !== film.samples && t.texture.name.startsWith('EffectComposer')) { t.samples = film.samples; t.dispose(); }
    return setTarget(t, ...rest);
  };

  // ---- the lawn's grass: once for the whole path of a shot, from a hash of the place, so no tuft comes or goes ----
  let tufts = null;
  async function sow(path, reach = 26, count = 60000) {
    if (tufts) { app.scene.remove(tufts); tufts.dispose(); tufts = null; }
    const own = app.scene.getObjectByName('grass_tufts'); if (own) own.layers.mask = 0;
    if (!own || !path?.length) return 0;
    for (const [x, , z] of path) await world.warm(x, z, reach + 2);
    const cell = 0.115, m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), at = new THREE.Vector3(), down = new THREE.Vector3(0, -1, 0), mats = [], tone = [], seen = new Set();
    const near = (x, z) => Math.min(...path.map(p => Math.hypot(p[0] - x, p[2] - z)));
    const xs = path.map(p => p[0]), zs = path.map(p => p[2]), top = Math.max(...path.map(p => p[1])) + 6;
    const x0 = Math.floor((Math.min(...xs) - reach) / cell), x1 = Math.ceil((Math.max(...xs) + reach) / cell), z0 = Math.floor((Math.min(...zs) - reach) / cell), z1 = Math.ceil((Math.max(...zs) + reach) / cell);
    let t0 = performance.now();
    for (let i = x0; i <= x1 && mats.length < count; i++) for (let j = z0; j <= z1 && mats.length < count; j++) {
      const r = hash(i, j), x = (i + r()) * cell, z = (j + r()) * cell, d = near(x, z), keep = r();
      if (d > reach || keep > Math.min(1, 1.15 - d / reach) ** 1.5) continue; // thinner farther off
      if (performance.now() - t0 > 40) { await new Promise(f => setTimeout(f, 0)); t0 = performance.now(); }
      const hit = world.raycast(at.set(x, top, z), down, 60, { builtOnly: true }), mat = hit && [].concat(hit.object.material)[0];
      if (!mat || mat.userData.tp !== 'grass' || hit.normal.y < 0.7) continue;
      const fade = 1 - THREE.MathUtils.smoothstep(d, reach * 0.4, reach), k = (0.8 + 0.4 * r()) * fade;
      mats.push(m.compose(hit.point, q.setFromAxisAngle(down, r() * 6.283), s.set(k, k * (0.8 + 0.5 * r()), k)).toArray()); tone.push(0.9 + 0.2 * r()); seen.add(`${i},${j}`);
    }
    if (!mats.length) return 0;
    tufts = new THREE.InstancedMesh(own.geometry, own.material, mats.length); tufts.name = 'film_grass'; tufts.frustumCulled = false; tufts.receiveShadow = true; tufts.userData.treeCard = true; // no part in the ambient occlusion, which would blacken every blade
    mats.forEach((a, i) => { tufts.instanceMatrix.array.set(a, i * 16); tufts.setColorAt(i, new THREE.Color().setScalar(tone[i])); });
    app.scene.add(tufts); return mats.length;
  }

  // ---- the railway's overhead wires ----
  // One mesh holds them for 1.3 km, so its stored places snap to 8 cm: a wire is a blade in the sky here and gone there.
  // Each is drawn again through the middle of its rings, joined over the gaps, smoothed, and as thick as a wire.
  const mended = new WeakSet();
  function mendWires(thick = 0.024) {
    app.scene.traverse(o => {
      if (!o.isMesh || !/contact_wire/i.test(o.name) || mended.has(o)) return;
      mended.add(o); const g = o.geometry, P = g.attributes.position, ix = g.index, v = new THREE.Vector3();
      g.computeBoundingBox(); if (!ix || g.boundingBox.getSize(v).length() * o.matrixWorld.getMaxScaleOnAxis() / 16383 < 0.02) return; // fine enough as it is
      const ids = new Map(), spots = [], of = [];
      for (let i = 0; i < P.count; i++) {
        v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); const k = v.toArray().map(x => Math.round(x * 50)).join();
        if (!ids.has(k)) { ids.set(k, spots.length); spots.push(v.clone()); } of.push(ids.get(k));
      }
      // a ring is what short edges join; the long ones lead from ring to ring
      const up = spots.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, long = [];
      for (let i = 0; i < ix.count; i += 3) for (let e = 0; e < 3; e++) {
        const a = of[ix.getX(i + e)], b = of[ix.getX(i + (e + 1) % 3)]; if (a === b) continue;
        if (spots[a].distanceTo(spots[b]) < 0.2) up[root(a)] = root(b); else long.push([a, b]);
      }
      const rings = new Map(), join = (a, b) => { rings.get(a).to.add(b); rings.get(b).to.add(a); };
      spots.forEach((p, i) => { const r = root(i); if (!rings.has(r)) rings.set(r, { p: new THREE.Vector3(), n: 0, to: new Set() }); const q = rings.get(r); q.p.add(p); q.n++; });
      for (const q of rings.values()) q.p.divideScalar(q.n);
      for (const [a, b] of long) if (root(a) !== root(b)) join(root(a), root(b));
      const way = ([i, q]) => new THREE.Vector3().subVectors(q.p, rings.get([...q.to][0]).p).normalize(), ends = [...rings].filter(([, q]) => q.to.size === 1);
      for (const e of ends) { // a wire goes on where another begins, straight ahead
        if (e[1].to.size > 1) continue; const d = way(e); let best = null, far = 30;
        for (const f of ends) { const l = v.subVectors(f[1].p, e[1].p).length(); if (f !== e && f[1].to.size === 1 && l < far && v.divideScalar(l).dot(d) > 0.985 && way(f).dot(d) < -0.985) { best = f; far = l; } }
        if (best) join(e[0], best[0]);
      }
      for (let k = 0; k < 6; k++) { const put = []; for (const q of rings.values()) if (q.to.size === 2) { const [a, b] = [...q.to].map(i => rings.get(i).p); put.push([q, q.p.clone().multiplyScalar(2).add(a).add(b).divideScalar(4)]); } for (const [q, p] of put) q.p = p; }
      const pos = [], nor = [], tri = [], back = o.matrixWorld.clone().invert(), side = new THREE.Vector3(), top = new THREE.Vector3(), out = new THREE.Vector3();
      for (const [i, q] of rings) for (const j of q.to) if (i < j) {
        const a = q.p, b = rings.get(j).p, n = pos.length / 3; side.subVectors(b, a).normalize(); top.set(0, 1, 0).cross(side).normalize(); side.cross(top).negate();
        for (const c of [a, b]) for (let s = 0; s < 6; s++) { out.copy(top).multiplyScalar(Math.cos(s * Math.PI / 3)).addScaledVector(side, Math.sin(s * Math.PI / 3)); pos.push(...v.copy(c).addScaledVector(out, thick / 2).applyMatrix4(back)); nor.push(...out.transformDirection(back)); }
        for (let s = 0; s < 6; s++) { const t = (s + 1) % 6; tri.push(n + s, n + t, n + 6 + s, n + t, n + 6 + t, n + 6 + s); }
      }
      const wire = new THREE.BufferGeometry(); wire.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); wire.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); wire.setIndex(tri);
      for (const [k, a] of Object.entries(g.attributes)) if (k !== 'position' && k !== 'normal') wire.setAttribute(k, new THREE.Float32BufferAttribute(Array.from({ length: pos.length / 3 }, () => Array.from({ length: a.itemSize }, (_, c) => a.getComponent(0, c))).flat(), a.itemSize));
      wire.computeBoundingSphere(); wire.computeBoundingBox(); o.geometry = wire;
    });
  }

  // ---- the land under the land ----
  // The far ground ends 6 to 12 km off in the north-east and 20 to 30 km off elsewhere, so from above the horizon steps
  // down there. A disc of the same ground under all of it goes on to the horizon; a gap in the near ground shows it too, not sky.
  let floor = null;
  function layFloor() {
    if (!floor) {
      let land = null; app.scene.traverse(o => { if (o.isMesh && [].concat(o.material)[0]?.name?.startsWith('BD_farfield_ortho')) land ??= o; });
      if (!land) return;
      floor = new THREE.Mesh(new THREE.CircleGeometry(32000, 96).rotateX(-Math.PI / 2), [].concat(land.material)[0]);
      floor.name = 'film_floor'; floor.renderOrder = 10; floor.frustumCulled = false; app.scene.add(floor);
    }
    floor.position.set(camera.position.x, -70, camera.position.z);
  }

  // ---- the buildings in full ----
  // The light profile keeps the tiles near the point the camera looks at, and lighter levels of the rest. In a flight that
  // point goes far, and tiles would come and go on the way: it stands still for a shot (`hold`), with the same tiles in whatever was filmed before.
  const FULL = 11; // squares: a shot is filmed with so many of them in full on every machine, however large the viewer's own ring is there (viewer/near-math.js)
  let hold = null, near = [];
  const focus = app.focus.bind(app); app.focus = (out = new THREE.Vector3()) => (hold ? out.set(...hold) : focus(out));
  async function holdTiles(at) {
    const { nearestTiles } = await import(new URL('viewer/schedule.js', document.baseURI).href);
    hold = at; near = world.profile === 'lite' ? nearestTiles(world.tiles, { x: at[0], z: at[2] }, FULL) : [];
    for (const t of near) world.prioritize(...t.center);
  }

  // ---- a shot ----
  let shot = null, wanted = null, small = null, leavesTill = 0;
  const busy = () => {
    const why = [], t = c.trees.stats;
    if (app.renderer.getContext().isContextLost()) why.push('context');
    if (world.levels.loading || world.tiles.some(q => q.state === 'loading')) why.push('tiles');
    if (wanted && !wanted.every(([x, z]) => world.isLoaded(x, z))) { wanted.forEach(([x, z]) => world.prioritize(x, z)); why.push('ground'); }
    for (const t of near) world.prioritize(...t.center); // else the viewer lets them go a minute after it was asked
    if (near.some(t => t.state !== 'ready' && !(t.fails > 2) && !(t.late && performance.now() > leavesTill))) why.push('buildings'); // the shrubs' leaves have a file of their own that comes last or, far from the walker, never
    if (app.weather.ready === false) why.push('weather');
    if (!t.grown || t.grown.waiting) why.push('trees');
    if (app.trains === undefined) why.push('trains');
    return why;
  };
  /** Resolves when nothing has been on its way for `quiet` ms; false after `ms`. */
  const settle = async (quiet = 250, ms = 150000) => {
    let since = performance.now(), n = 0; const frame = () => { n++; if (n < 4) requestAnimationFrame(frame); }; requestAnimationFrame(frame);
    const ok = await until(() => { if (busy().length) since = performance.now(); return n >= 4 && performance.now() - since >= quiet; }, ms);
    if (!ok) film.late.push(busy().join(' ')); return ok;
  };
  const pose = s => {
    app.setLens(s.fov, { near: s.near }); camera.position.set(...s.pos); controls.target.set(...s.look);
    if (s.up == null) camera.lookAt(controls.target); else { camera.up.set(Math.sin(s.up), 0, -Math.cos(s.up)); camera.lookAt(controls.target); camera.up.set(0, 1, 0); } // straight down: the frame's upper edge to a compass bearing
    if (s.roll) camera.rotateZ(s.roll);
    camera.updateMatrixWorld();
  };
  // what a frame's light is made of: the sun, the weather's clock, the wind's, the trains'
  function light(s) {
    // The viewer bakes the sky's light anew only when the sun has moved about a degree (look.js setSun). In a time lapse
    // that is every other picture or so, and the shade flickers: by way of another hour it is baked for every picture.
    if (shot.lapse) app.setTime(new Date(s.time - 2400000), { step: true });
    if (+app.time.date !== s.time) app.setTime(new Date(s.time), { step: !!shot.lapse });
    app.trains?.film(s.train ?? 3 * 3600, { held: true }); // at three in the morning no train is on the line
    app.weather.hold(s.clock);
    const w = app.weather.state; Object.assign(w, { flash: s.flash?.light ?? 0, bolt: s.flash?.strike ?? null }); look.setWeather(w, false); // the film's own lightning, not the storm's
    look.setSway(s.sway);
  }
  /**
   * The shadows of a whole shot. The viewer draws its map again when something near changes, and a capture that begins again
   * in the middle of a shot would change the light there. So the map is drawn once, for the shot's first place and with every
   * tree round it, in a picture of one pixel. Shots whose light or train moves draw the map at each frame.
   */
  const dot = new THREE.WebGLRenderTarget(1, 1);
  async function shade(s) {
    if (shadowLive || shot.lapse) return;
    pose(s); const c0 = new THREE.Vector3(...box.focus).applyMatrix4(camera.matrixWorldInverse), R = box.half * 1.5 + 200; // all trees whose shadow can fall into the box, behind the eye too
    camera.projectionMatrix.makeOrthographic(c0.x - R, c0.x + R, c0.y + R, c0.y - R, -5000, 5000); camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    step('shade: settle'); await settle(800); step('shade: draw'); light(s); look.update(controls.target, true); c.trees.update(true, true); sun.shadow.needsUpdate = true;
    app.renderer.setRenderTarget(dot); app.renderer.render(app.scene, camera); app.renderer.setRenderTarget(null);
    pending = false; camera.updateProjectionMatrix(); c.trees.update(true, true);
  }
  const turns = n => new Promise(done => { const next = () => (n-- > 0 ? requestAnimationFrame(next) : done()); next(); });
  /** Draw a state; the canvas that holds it: the renderer's own, or a flat copy when the film is drawn larger than wanted (thin joints and leaves come out smooth) or its pixels are `read`. */
  function draw(s, read) {
    pose(s); light(s); layFloor(); look.update(controls.target, true); c.trees.update(true, true); render(false); pending = false;
    const from = app.renderer.domElement, [w, h] = film.size ?? [from.width, from.height];
    if (w === from.width && !read) return from;
    small ??= document.createElement('canvas'); if (small.width !== w || small.height !== h) { small.width = w; small.height = h; }
    const g = small.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(from, 0, 0, w, h);
    return small;
  }
  const LINEAR = Float32Array.from({ length: 256 }, (_, v) => (v / 255) ** 2.2);
  /** The mean of pictures of the same size, in linear light, on the canvas they were read from. */
  async function mean(states) {
    let sum = null, to = null;
    for (const [i, s] of states.entries()) {
      if (i) { pose(s); light(s); await turns(2); } // the page's own loop moves the trains
      to = draw(s, true); const px = to.getContext('2d').getImageData(0, 0, to.width, to.height).data; sum ??= new Float32Array(px.length);
      for (let p = 0; p < px.length; p++) sum[p] += LINEAR[px[p]];
    }
    const g = to.getContext('2d'), im = g.createImageData(to.width, to.height);
    for (let p = 0; p < sum.length; p++) im.data[p] = 255 * (sum[p] / states.length) ** (1 / 2.2);
    g.putImageData(im, 0, 0); return to;
  }
  let last = performance.now();
  function step(name) { const now = performance.now(); if (film.step) film.steps.push(`${film.step} ${((now - last) / 1000).toFixed(1)}`); film.step = name; last = now; }
  const film = window.__film = {
    step: '', steps: [], state: () => ({ step: film.step, sec: Math.round((performance.now() - last) / 1000), busy: busy(), near: near.filter(t => t.state !== 'ready').map(t => `${t.file}:${t.state}`).slice(0, 4), shadow: sun.shadow.mapSize.x }),
    samples: 4, beat: null, jpeg: 0, size: null, late: [], settle, busy,
    /** Make a shot ready, seen from its first state `s`: weather, light, season, the shadows, the grass, the tiles it needs. */
    async stage(next, s) {
      shot = next; pending = true; shadowKey = ''; box = next.shadow; shadowLive = !!next.shadowLive; wanted = next.spots ?? null;
      controls.maxPolarAngle = Math.PI - 0.01; controls.minDistance = 0.5; controls.enableDamping = false;
      const px = next.shadowPx ?? 4096; if (sun.shadow.mapSize.x !== px) { sun.shadow.mapSize.set(px, px); sun.shadow.map?.dispose(); sun.shadow.map = null; }
      look.setLapse(null); look.setFilm(true); pose(s);
      app.weather.set(next.weather?.set ?? 'clear', { seconds: 0, after: next.weather?.after ?? null, amount: next.weather?.amount ?? 1 });
      if (next.lapse) look.setLapse(k => app.setTime(new Date(next.lapse[0] + (next.lapse[1] - next.lapse[0]) * k), { step: true }));
      app.setTime(new Date(s.time)); app.weather.hold(s.clock);
      await holdTiles(next.hold); leavesTill = performance.now() + 12000;
      c.trees.setLite(false); // the trees of a desktop, on the light profile too
      for (const [x, z] of wanted ?? []) world.prioritize(x, z);
      step('stage: settle'); app.refreshView(); await settle(); step('stage: grass'); await sow(next.grass); step('stage: settle 2'); await settle(800); step('stage: wires'); mendWires(); await shade(s); step('staged');
    },
    /**
     * Take a state on, let what it asks for come in, and draw it once. `more`: states a moment later, for motion blur;
     * the picture is then the mean of them all, in linear light. Resolves with it in base64 (PNG, or JPEG of quality `film.jpeg`).
     */
    async frame(s, more = []) {
      film.beat = s.beat ?? null; pose(s); light(s); app.refreshView(); step('frame: settle'); await settle(s.quiet ?? 120); step('frame: draw');
      const t0 = performance.now();
      if (shadowLive) pending = true;
      const to = more.length ? await mean([s, ...more]) : draw(s);
      const url = film.jpeg ? to.toDataURL('image/jpeg', film.jpeg) : to.toDataURL('image/png'); film.ms = Math.round(performance.now() - t0);
      return url.slice(url.indexOf(',') + 1);
    },
    until,
  };
}
