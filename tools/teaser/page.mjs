// In the viewer's page, at capture time only: one film frame as a function of its state. Nothing of the viewer changes on
// disk; its own loop goes on (tiles, trees and textures come in), but it draws only when a frame of the film is asked for,
// so a software renderer that needs many seconds a draw draws each frame once.
//
// installStage runs in the page through Playwright: it must not use anything from this module's scope.

/** Drops and flakes have a least width in pixels: in a picture k times as large as the approved cut's they must be k times as wide, or the rain is weaker. Call it once, before the first shot. */
export const thicken = (page, k) => page.evaluate(async k => { const m = await import(new URL('viewer/weather-math.js', document.baseURI).href); for (const p of [m.RAIN, m.CURTAIN, m.SNOW, m.FLURRY]) p.px *= k; }, k);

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
  // In a tile from before lines.mjs one mesh holds them for 1.3 km with places that snap to 8 cm: blades here, gaps there.
  // Each is drawn again through the middle of its rings, joined over the gaps, smoothed, and as thick as a wire.
  const mended = new WeakSet();
  function mendWires(thick = film.wire) {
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

  /** The newer overhead line (trackbed) has wires 2.4 cm thick, three-sided, in the mesh of its posts: with a thinner `film.wire` their rings close to it. */
  function thinWires() {
    if (!(film.wire < 0.024)) return;
    app.scene.traverse(o => {
      if (!o.isMesh || !/overhead_line/i.test(o.name) || mended.has(o)) return; mended.add(o);
      const g = o.geometry, P = g.attributes.position, ix = g.index, v = new THREE.Vector3(), back = o.matrixWorld.clone().invert(); if (!ix) return;
      const at = Array.from({ length: P.count }, (_, i) => v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld).clone()), up = at.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, same = new Map();
      at.forEach((p, i) => { const k = p.toArray().map(x => Math.round(x * 500)).join(); if (same.has(k)) up[root(i)] = root(same.get(k)); else same.set(k, i); });
      for (let i = 0; i < ix.count; i += 3) for (let e = 0; e < 3; e++) { const a = ix.getX(i + e), b = ix.getX(i + (e + 1) % 3); if (at[a].distanceTo(at[b]) < 0.045) up[root(a)] = root(b); }
      const rings = new Map(); at.forEach((p, i) => { const r = root(i); if (!rings.has(r)) rings.set(r, new Map()); const q = rings.get(r), k = p.toArray().map(x => Math.round(x * 500)).join(); if (!q.has(k)) q.set(k, { p, of: [] }); q.get(k).of.push(i); });
      let n = 0; const wire = new THREE.Float32BufferAttribute(at.flatMap(p => p.clone().applyMatrix4(back).toArray()), 3);
      for (const q of rings.values()) {
        if (q.size !== 3) continue; const l = [...q.values()], mid = l.reduce((m, s) => m.add(s.p), new THREE.Vector3()).divideScalar(3); if (l.some(s => s.p.distanceTo(mid) > 0.04)) continue; n++;
        for (const s of l) { v.subVectors(s.p, mid).setLength(film.wire / 2).add(mid).applyMatrix4(back); for (const i of s.of) wire.setXYZ(i, v.x, v.y, v.z); }
      }
      if (n) { o.geometry = g.clone(); o.geometry.setAttribute('position', wire); }
    });
  }

  // ---- the rails ----
  // They lie in the same kind of mesh, 1.3 km long and snapped to 8 cm: a rail 7 cm wide zigzags. Each is drawn again through the middle of its
  // rings, on a curve fitted through the rings within 45 m, with the head and the height it has in the model.
  const rails = []; // their middle lines, for the snow
  function mendRails(wide = 0.07, reach = 45) {
    app.scene.traverse(o => {
      if (!o.isMesh || !/^Rail_\d/.test(o.name) || mended.has(o)) return; mended.add(o);
      const g = o.geometry, P = g.attributes.position, ix = g.index, v = new THREE.Vector3(); if (!ix) return; g.computeBoundingBox();
      if (g.boundingBox.getSize(v).length() * o.matrixWorld.getMaxScaleOnAxis() / 16383 < 0.02) return; // fine enough as it is
      const made = railPaths(Array.from({ length: P.count }, (_, i) => v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld).toArray()), ix.array, reach);
      const pos = [], nor = [], tri = [], back = o.matrixWorld.clone().invert(), a = new THREE.Vector3(), n = new THREE.Vector3();
      for (const { mid, high } of made) for (let i = 0; i + 1 < mid.length; i++) {
        const e = [mid[i], mid[i + 1]], side = e.map((_, k) => { const p = mid[Math.max(0, i + k - 1)], q = mid[Math.min(mid.length - 1, i + k + 1)], l = Math.hypot(q[0] - p[0], q[2] - p[2]); return [-(q[2] - p[2]) / l, (q[0] - p[0]) / l]; });
        // the head's top and the two sides down to the foot
        for (const [s0, h0, s1, h1, up, out] of [[-1, 1, 1, 1, 1, 0], [1, 1, 1, -1, 0, 1], [-1, -1, -1, 1, 0, -1]]) {
          const b = pos.length / 3; e.forEach((m, k) => { for (const [s, h] of [[s0, h0], [s1, h1]]) { pos.push(...a.set(m[0] + side[k][0] * s * wide / 2, m[1] + h * high / 2, m[2] + side[k][1] * s * wide / 2).applyMatrix4(back)); nor.push(...n.set(side[k][0] * out, up, side[k][1] * out).transformDirection(back)); } });
          tri.push(b, b + 1, b + 2, b + 1, b + 3, b + 2);
        }
      }
      // every face must look the way its normal does
      const f = [0, 1, 2].map(() => new THREE.Vector3()); for (let i = 0; i < tri.length; i += 3) { f.forEach((q, k) => q.fromArray(pos, tri[i + k] * 3)); f[1].sub(f[0]); f[2].sub(f[0]); if (f[1].cross(f[2]).dot(n.fromArray(nor, tri[i] * 3)) < 0) [tri[i + 1], tri[i + 2]] = [tri[i + 2], tri[i + 1]]; }
      const rail = new THREE.BufferGeometry(); rail.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); rail.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); rail.setIndex(tri);
      for (const [k, q] of Object.entries(g.attributes)) if (k !== 'position' && k !== 'normal') rail.setAttribute(k, new THREE.Float32BufferAttribute(Array.from({ length: pos.length / 3 }, () => Array.from({ length: q.itemSize }, (_, c) => q.getComponent(0, c))).flat(), q.itemSize));
      rail.computeBoundingSphere(); rail.computeBoundingBox(); o.geometry = rail;
      rails.push(...made.map(({ mid }) => ({ mid, half: wide / 2 })));
    });
  }
  /** The rails in a mesh of rings: for each the middle line, fitted, and its height. `pts`: places in metres (y up), `index`: triangles. */
  function railPaths(pts, index, reach) {
    const ids = new Map(), spots = [], of = pts.map(p => { const k = p.map(x => Math.round(x * 50)).join(); if (!ids.has(k)) { ids.set(k, spots.length); spots.push(p); } return ids.get(k); });
    const up = spots.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, long = [], dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
    for (let i = 0; i < index.length; i += 3) for (let e = 0; e < 3; e++) { const a = of[index[i + e]], b = of[index[i + (e + 1) % 3]]; if (a === b) continue; if (dist(spots[a], spots[b]) < 0.26) up[root(a)] = root(b); else long.push([a, b]); }
    const rings = new Map(); spots.forEach((p, i) => { const r = root(i); if (!rings.has(r)) rings.set(r, { lo: [...p], hi: [...p], n: 0, to: new Set() }); const q = rings.get(r); q.n++; p.forEach((x, k) => { q.lo[k] = Math.min(q.lo[k], x); q.hi[k] = Math.max(q.hi[k], x); }); });
    for (const q of rings.values()) q.p = q.lo.map((x, k) => (x + q.hi[k]) / 2);
    for (const [a, b] of long) { const x = root(a), y = root(b); if (x !== y) { rings.get(x).to.add(y); rings.get(y).to.add(x); } }
    // each connected row of rings is one rail; its rings follow each other along the line
    const seen = new Set(), rows = [];
    for (const r of rings.keys()) { if (seen.has(r)) continue; const row = [], todo = [r]; seen.add(r); while (todo.length) { const x = todo.pop(); row.push(rings.get(x)); for (const y of rings.get(x).to) if (!seen.has(y)) { seen.add(y); todo.push(y); } } rows.push(row); }
    const out = [];
    for (const row of rows) {
      if (row.length < 4) continue;
      let far = row[0]; for (let k = 0; k < 2; k++) far = row.reduce((m, q) => dist(q.p, far.p) > dist(m.p, far.p) ? q : m, far); // an end of the row
      const line = [], left = new Set(row); let at = far; while (at) { line.push(at); left.delete(at); let best = null, d = 1e9; for (const q of left) { const l = dist(q.p, at.p); if (l < d) { d = l; best = q; } } at = best; }
      const s = [0]; for (let i = 1; i < line.length; i++) s.push(s[i - 1] + dist(line[i].p, line[i - 1].p));
      const tall = line.map(q => q.hi[1] - q.lo[1]).sort((a, b) => a - b)[line.length >> 1];
      // a cubic through the rings within `reach`, the near ones counting most, taken at the ring
      const fit = (x, k) => { const A = Array.from({ length: 4 }, () => [0, 0, 0, 0, 0]); line.forEach((q, i) => { const u = (s[i] - x) / reach; if (Math.abs(u) >= 1) return; const w = (1 - Math.abs(u) ** 3) ** 3 * (q.n >= 4 ? 1 : 0.1), c = [1, u, u * u, u ** 3], y = q.p[k] - line[0].p[k]; for (let a = 0; a < 4; a++) { for (let b = 0; b < 4; b++) A[a][b] += w * c[a] * c[b]; A[a][4] += w * c[a] * y; } });
        for (let a = 0; a < 4; a++) { A[a][a] += 1e-9; for (let b = 0; b < 4; b++) if (b !== a) { const f = A[b][a] / A[a][a]; for (let d = a; d < 5; d++) A[b][d] -= f * A[a][d]; } } return A[0][4] / A[0][0] + line[0].p[k]; };
      const mid = [], end = s[s.length - 1], n = Math.max(2, Math.round(end / 1.5)); for (let i = 0; i <= n; i++) mid.push([0, 1, 2].map(k => fit(end * i / n, k)));
      out.push({ mid, high: tall });
    }
    return out;
  }

  // Under snow the sleepers, 6 to 7 cm above the ballast, would cut a rail's side into teeth: the snow lies against the rail as a low, smooth
  // ridge (its width of 17 cm is a guess, UNVERIFIED). `mid`: the middle line of a rail, places in metres (y up); `half`: half the rail's width.
  const drifts = [], snows = s => s.weather?.set === 'snow' || s.weather?.after === 'snow';
  function layDrifts() { for (const m of drifts.splice(0)) { m.geometry.dispose(); m.removeFromParent(); } if (snows(shot)) for (const r of rails) drift(r.mid, r.half); }
  function drift(mid, half, broad = 0.17) {
    const tops = [], v = new THREE.Vector3(), eye = camera.position, away = p => Math.hypot(p[0] - eye.x, p[2] - eye.z), near = mid.filter(p => away(p) < 120); let bed = null; if (near.length < 2) return;
    app.scene.traverse(o => {
      if (!o.isMesh || !/ballast_and_ties/.test(o.name)) return;
      const m = [o.material].flat()[0]; if (/gravel/.test(m.name)) { bed ??= o; return; } if (!/concrete_worn|ties|creosote/.test(m.name)) return;
      const P = o.geometry.attributes.position; for (let i = 0; i < P.count; i++) { const p = v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld).toArray(); if (away(p) < 60) tops.push(p); }
    });
    // the sleepers' tops, from the middle of the rail: one height for the whole rail, so the ridge is as smooth as the rail
    const over = near.map(p => Math.max(...tops.filter(q => q[1] < p[1] && Math.hypot(q[0] - p[0], q[2] - p[2]) < 1.3).map(q => q[1])) - p[1]).filter(Number.isFinite).sort((a, b) => a - b); if (!bed || !over.length) return;
    const top = over[over.length >> 1], pos = [], nor = [], tri = [];
    near.forEach((p, i) => {
      const a = near[Math.max(0, i - 1)], b = near[Math.min(near.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[2] - a[2]), sx = -(b[2] - a[2]) / l, sz = (b[0] - a[0]) / l;
      for (const e of [-1, 1]) for (const [w, h] of [[half - 0.01, 0.014], [half + broad * 0.45, 0.004], [half + broad, -0.062]]) { pos.push(p[0] + sx * e * w, p[1] + top + h, p[2] + sz * e * w); nor.push(0, 1, 0); }
      if (i) for (const c of [0, 1, 3, 4]) { const q = i * 6 + c, r = q - 6; tri.push(r, r + 1, q, r + 1, q + 1, q); }
    });
    const f = [0, 1, 2].map(() => new THREE.Vector3()); for (let i = 0; i < tri.length; i += 3) { f.forEach((q, k) => q.fromArray(pos, tri[i + k] * 3)); f[1].sub(f[0]); f[2].sub(f[0]); if (f[1].cross(f[2]).y < 0) [tri[i + 1], tri[i + 2]] = [tri[i + 2], tri[i + 1]]; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(tri);
    for (const [k, q] of Object.entries(bed.geometry.attributes)) if (k !== 'position' && k !== 'normal') g.setAttribute(k, new THREE.Float32BufferAttribute(Array.from({ length: pos.length / 3 }, () => Array.from({ length: q.itemSize }, (_, c) => q.getComponent(0, c))).flat(), q.itemSize));
    const ridge = new THREE.Mesh(g, bed.material); ridge.name = 'film_drift'; ridge.receiveShadow = true; app.scene.add(ridge); drifts.push(ridge);
  }

  // ---- points of light ----
  // The stars and the lamps of the city and the plain are points of a fixed size in pixels (viewer/sky.js, viewer/skyline.js): in a large picture
  // they are lost. `size` draws them that many times larger. With a `glow` each is a point of light in a night photograph and no disc: a bright
  // core, `glow` times as strong, a soft fall to nothing at its edge, and the lamps 3 to 12 km away smaller, so that the far rows melt into a band.
  const points = { size: 1, glow: { value: 0 }, held: new Set(), soft: new Set() };
  function lightPoints(size, glow) {
    points.size = size; points.glow.value = glow;
    const hold = u => { if (points.held.has(u)) return; points.held.add(u); let v = u.value; Object.defineProperty(u, 'value', { get: () => v * points.size, set: n => { v = n; } }); };
    const swap = (m, part, from, to) => { if (!m[part].includes(from)) throw new Error('the shader of the point lights has changed'); m[part] = `uniform float filmGlow;\n${m[part].replace(from, () => to)}`; };
    app.scene.traverse(o => { for (const m of [o.material].flat()) {
      const star = m?.uniforms?.pxScale, lamp = m?.uniforms?.skDot; if (!star && !lamp) continue;
      hold(star ?? lamp); if (!glow || points.soft.has(m)) continue;
      points.soft.add(m); m.uniforms.filmGlow = points.glow; m.needsUpdate = true;
      if (star) swap(m, 'fragmentShader', 'smoothstep(0.5, 0.1, length(c))', '(filmGlow > 0.0 ? min(1.5, filmGlow) * exp(-9.0 * length(c)) * smoothstep(0.5, 0.35, length(c)) : smoothstep(0.5, 0.1, length(c)))');
      else {
        swap(m, 'fragmentShader', '( 1.0 - smoothstep( 0.35, 1.0, r ) )', '( filmGlow > 0.0 ? filmGlow * exp( -9.0 * r ) * smoothstep( 1.0, 0.7, r ) : 1.0 - smoothstep( 0.35, 1.0, r ) )');
        swap(m, 'vertexShader', '* glare ) * skDot;', '* glare ) * skDot * ( filmGlow > 0.0 ? mix( 1.0, 0.7, smoothstep( 3000.0, 12000.0, d ) ) : 1.0 );');
      }
    } });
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
    // the viewer bakes the sky's light anew only when the sun has moved 0.7 to 1.7 degrees (look.js setSun): in a time lapse that
    // is every other frame or so, and the shade flickers. By way of another hour it is baked for this very frame.
    if (shot.lapse) app.setTime(new Date(s.time - 2400000), { step: true });
    if (+app.time.date !== s.time) app.setTime(new Date(s.time), { step: !!shot.lapse });
    lightPoints(shot.dots ?? 1, shot.glow ?? 0); // also those that came in since the last picture
    app.trains?.film(s.train ?? 3 * 3600, { held: true }); // at three in the morning no train is on the line
    app.weather.hold(s.clock);
    const w = app.weather.state; Object.assign(w, { flash: s.flash?.light ?? 0, bolt: s.flash?.strike ?? null }); look.setWeather(w, false); // the film's own lightning, not the storm's
    look.setSway(s.sway);
    look.setWind(app.weather.wind(0)); // the flags, by the weather's clock held above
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
    samples: 4, beat: null, jpeg: 0, size: null, wire: 0.024, late: [], settle, busy,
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
      step('stage: settle'); app.refreshView(); await settle(); step('stage: grass'); await sow(next.grass); step('stage: settle 2'); await settle(800); step('stage: wires'); mendWires(); thinWires(); mendRails(); layDrifts(); await shade(s); step('staged');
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
