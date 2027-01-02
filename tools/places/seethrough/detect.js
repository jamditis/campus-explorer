// Runs in the page. From one walker's eye, six square views (four ahead, one down, one up) are drawn with every surface in a flat code:
// what is there (nothing, a front, a back face that the viewer would not draw) and how far. A see-through is then:
//   hole: nothing on a ray that goes down. An arch, a fence, a bridge or an open garage still ends on ground or a wall, so none of them counts.
//   back: the back of a one-sided surface, which the viewer skips, with nothing at the same place in front of it: a wall turned the wrong way,
//     a roof with no underside, or the inside of a shell seen through a crack. The view is drawn a second time as the viewer culls it; where that
//     shows a front within 0.3 m (or 1 %) of the back, two walls share one plane and the visitor sees nothing wrong.
//   slit: a sliver of sky, at most 3 pixels wide, between two broad surfaces at the same distance. Rails and pickets are narrow, so they do not count.
window.installDetector = () => {
  const { app, THREE } = window.__campus, renderer = app.renderer, W = 600, TAN = 1; // 90 degrees each way
  const HIDE = /^(page|prop_solids|shadow_casters|beacon|sky|night_sky|skyline|wx_|avatar|tree|grown|far_trees|shrub|tuft|grass|leaf|leaves|plant|lamp_glow|flag|signal_light|bird|train|label|nav|marker|measure|smoke|steam|precip|cloud|card|find|cat|pick)/i;
  const rt = new THREE.WebGLRenderTarget(W, W, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const checkMat = oneSided => {
    const m = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, fog: false });
    m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace(/\}\s*$/, `
      float seeZ = clamp(log(1.0 / gl_FragCoord.w / 0.05) / log(100000.0), 0.0, 1.0) * 65535.0;
      gl_FragColor = vec4(${oneSided ? 'gl_FrontFacing ? 0.5 : 1.0' : '0.5'}, floor(seeZ / 256.0) / 255.0, mod(floor(seeZ), 256.0) / 255.0, 1.0);
    }`); };
    m.customProgramCacheKey = () => `see${oneSided}`;
    return m;
  };
  const one = checkMat(true), two = checkMat(false), swapped = new Map(), hidden = [], parts = new Map();
  let backdrop = null;
  function dress() {
    // the viewer's horizon colour would read as a surface where a ray meets nothing
    backdrop = app.scene.background; app.scene.background = null;
    app.scene.traverse(o => {
      if (!o.visible) return;
      const mats = [].concat(o.material ?? []);
      if (HIDE.test(o.name || '') || HIDE.test(mats[0]?.name || '') || o.isPoints || o.isLine || o.isSprite || o.isSky || (o.isMesh && mats.every(m => m.visible === false || (m.transparent && m.depthWrite === false)))) { o.visible = false; hidden.push(o); return; }
      if (o.userData.part) { parts.set(o, o.layers); const plain = new THREE.Layers(); plain.mask = o.layers.mask; o.layers = plain; }
      if (o.isMesh && o.material !== one && o.material !== two) { swapped.set(o, o.material); o.material = mats[0].side === THREE.FrontSide ? one : two; }
    });
  }
  function undress() { app.scene.background = backdrop; for (const [o, m] of swapped) o.material = m; swapped.clear(); for (const o of hidden) o.visible = true; hidden.length = 0; for (const [o, l] of parts) o.layers = l; parts.clear(); }

  const cam = new THREE.PerspectiveCamera(90, 1, 0.05, 5000), buf = new Uint8Array(W * W * 4);
  const FACES = [[0, 0], [90, 0], [180, 0], [270, 0], [0, -90], [0, 90]]; // the last: under eaves, porch roofs and bridges
  const kind = new Uint8Array(W * W), depth = new Float32Array(W * W), open = new Uint8Array(W * W), buf2 = new Uint8Array(W * W * 4), mask = new Uint8Array(W * W), stack = new Int32Array(W * W);
  const dirOf = (i, basis) => {
    const x = ((i % W) + 0.5) / W * 2 - 1, y = (Math.floor(i / W) + 0.5) / W * 2 - 1;
    return new THREE.Vector3(x * TAN, y * TAN, -1).applyQuaternion(basis);
  };
  const ray = new THREE.Raycaster(); ray.camera = cam; ray.firstHitOnly = true; ray.layers.enableAll();
  function nameAt(eye, dir) {
    const targets = []; app.scene.traverse(o => { const g = o.geometry; if (o.isMesh && o.visible && !HIDE.test(o.name || '') && g.attributes.position?.array && (!g.index || g.index.array)) targets.push(o); });
    ray.set(eye, dir.clone().normalize());
    const hit = ray.intersectObjects(targets, false)[0];
    if (!hit) return '';
    let o = hit.object; const names = [];
    for (; o && o !== app.scene && names.length < 3; o = o.parent) if (o.name) names.push(o.name);
    const m = [].concat(swapped.get(hit.object) ?? hit.object.material)[0];
    return `${names.join(' < ')} [${m?.name ?? ''}]`;
  }
  function components(min, each) {
    for (let s = 0; s < W * W; s++) {
      if (!mask[s]) continue;
      const cells = []; let top = 0; stack[top++] = s; const want = mask[s]; mask[s] = 0;
      while (top) {
        const i = stack[--top]; cells.push(i); const x = i % W;
        for (const j of [x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i - W, i + W, x > 0 ? i - W - 1 : -1, x < W - 1 ? i + W + 1 : -1, x > 0 ? i + W - 1 : -1, x < W - 1 ? i - W + 1 : -1]) if (j >= 0 && j < W * W && mask[j] === want) { mask[j] = 0; stack[top++] = j; }
      }
      if (cells.length >= min) each(cells, want);
    }
  }
  const solidRun = (i, step, n) => { // n front pixels from i, each near the first one's distance
    const z = depth[i];
    for (let k = 0; k < n; k++) { const j = i + step * k; if (kind[j] !== 1 || Math.abs(depth[j] - z) > z * 0.05) return false; }
    return true;
  };
  function slitsAlong(step, across, along) { // across: the direction over the sliver
    for (let a = 0; a < W; a++) for (let b = 7; b < W - 10; b++) {
      const i = a * along + b * across;
      if (kind[i] !== 0) continue;
      let len = 1; while (len < 4 && kind[i + across * len] === 0) len++;
      const l = i - across, r = i + across * len;
      if (len <= 3 && kind[l] === 1 && kind[r] === 1 && depth[l] < 45 && Math.abs(depth[l] - depth[r]) < depth[l] * 0.05 && b + len + 6 < W && solidRun(l, -across, 6) && solidRun(r, across, 6)) for (let k = 0; k < len; k++) mask[i + across * k] = 3;
      b += len - 1;
    }
  }

  // one viewpoint: findings with a world position, a size in square metres and the view that shows them
  window.look = (x, y, z) => {
    const eye = new THREE.Vector3(x, y + 1.65, z), out = []; let backs = 0;
    for (const [face, [yaw, pitch]] of FACES.entries()) {
      cam.position.copy(eye); cam.rotation.set(pitch * Math.PI / 180, yaw * Math.PI / 180, 0, 'YXZ'); cam.updateMatrixWorld();
      renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(app.scene, cam);
      renderer.readRenderTargetPixels(rt, 0, 0, W, W, buf); renderer.setRenderTarget(null);
      for (let i = 0; i < W * W; i++) {
        const c = buf[i * 4]; kind[i] = c < 64 ? 0 : c < 192 ? 1 : 2; if (kind[i] === 2) backs++;
        depth[i] = kind[i] ? 0.05 * Math.exp((buf[i * 4 + 1] * 256 + buf[i * 4 + 2]) / 65535 * Math.log(100000)) : 1e9;
      }
      // what the viewer draws there: `open` is 1 where a back gives way to something farther, 2 where it gives way to the sky
      open.fill(0);
      if (kind.includes(2)) {
        one.side = THREE.FrontSide;
        try { renderer.setRenderTarget(rt); renderer.clear(); renderer.render(app.scene, cam); renderer.readRenderTargetPixels(rt, 0, 0, W, W, buf2); renderer.setRenderTarget(null); }
        finally { one.side = THREE.DoubleSide; }
        for (let i = 0; i < W * W; i++) {
          if (kind[i] !== 2) continue;
          if (buf2[i * 4] < 64) { open[i] = 2; continue; }
          const z = 0.05 * Math.exp((buf2[i * 4 + 1] * 256 + buf2[i * 4 + 2]) / 65535 * Math.log(100000));
          if (z > depth[i] + Math.max(0.3, depth[i] * 0.01)) open[i] = 1; else kind[i] = 1;
        }
      }
      mask.fill(0);
      slitsAlong(1, 1, W); slitsAlong(W, W, 1);
      // down-going rays that meet nothing; the y of a ray through row r of a level view is (r + 0.5) / W * 2 - 1
      const basis = cam.quaternion.clone(), flat = pitch === 0;
      for (let i = 0; i < W * W; i++) {
        if (kind[i] === 0 && (pitch < 0 || (flat && Math.floor(i / W) < W / 2 - 12))) mask[i] = 1;
        else if (kind[i] === 2 && depth[i] < 40) mask[i] = 2;
      }
      components(5, (cells, want) => {
        const type = want === 1 ? 'hole' : want === 2 ? 'back' : 'slit';
        if (type === 'back' && cells.length < 12) return;
        if (type === 'slit' && cells.length < 12) return;
        const mid = cells.reduce((best, i) => (dirOf(i, basis).y > dirOf(best, basis).y ? i : best), cells[0]); // a hole: its far edge
        const pick = cells[cells.length >> 1], d = dirOf(pick, basis), unit = d.clone().normalize();
        let dist, at;
        if (type === 'hole') {
          if (unit.y > -0.02) return;
          dist = 1.65 / -unit.y; at = eye.clone().addScaledVector(unit, dist);
          if (Math.hypot(at.x - x, at.z - z) > 60) return; // the edge of the model
        } else {
          let n = pick; if (type === 'slit') for (const s of [-1, 1, -W, W, -2, 2, -3, 3]) if (kind[pick + s] === 1) { n = pick + s; break; }
          const along = depth[n]; if (!(along < 45)) return;
          at = eye.clone().addScaledVector(d, along); dist = along * d.length();
        }
        const px = 2 * TAN / W, size = cells.length * (px * dist) ** 2 / (type === 'hole' ? Math.max(0.1, -unit.y) : 1);
        // what draws it: the surface seen here, or for a sky gap the one just beside it
        let beside = pick; if (type !== 'back') { search: for (let r = 1; r < 40; r++) for (const s of [-r, r, -r * W, r * W]) if (kind[pick + s] && pick + s >= 0 && pick + s < W * W) { beside = pick + s; break search; } }
        const sky = type !== 'back' || cells.reduce((n, i) => n + (open[i] === 2), 0) > cells.length / 2; // the sky shows through, or only something farther
        out.push({ type, sky, at: [at.x, at.y, at.z].map(v => Math.round(v * 10) / 10), dist: Math.round(dist * 10) / 10, px: cells.length, size: Math.round(size * 1000) / 1000, face, rim: beside, dir: dirOf(beside, basis).toArray(), eye: [x, y, z].map(v => Math.round(v * 100) / 100), look: [d.x, d.y, d.z].map(v => Math.round(v * 1000) / 1000), mid });
      });
    }
    return { out, inside: backs > W * W * FACES.length * 0.25 };
  };

  // The same view as the check draws it, to verify a finding by eye: sky magenta, back faces yellow, fronts grey by distance with dark depth steps.
  window.codeView = (f, fov = 40) => {
    const eye = new THREE.Vector3(f.eye[0], f.eye[1] + 1.65, f.eye[2]), c = new THREE.PerspectiveCamera(fov, 1, 0.05, 5000);
    app.camera.position.copy(eye); app.camera.updateMatrixWorld(); app.world.updateLevels();
    c.position.copy(eye); c.lookAt(new THREE.Vector3(...f.at)); c.updateMatrixWorld();
    dress();
    try { renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(app.scene, c); renderer.readRenderTargetPixels(rt, 0, 0, W, W, buf); renderer.setRenderTarget(null); }
    finally { undress(); }
    const cv = document.createElement('canvas'); cv.width = cv.height = W; const g = cv.getContext('2d'), im = g.createImageData(W, W), z = new Float32Array(W * W);
    for (let i = 0; i < W * W; i++) z[i] = buf[i * 4] < 64 ? 1e9 : 0.05 * Math.exp((buf[i * 4 + 1] * 256 + buf[i * 4 + 2]) / 65535 * Math.log(100000));
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x, o = ((W - 1 - y) * W + x) * 4, v = buf[i * 4], grey = Math.max(30, Math.min(220, 230 - Math.log(Math.max(1, z[i])) * 38));
      const step = x && y && (Math.abs(z[i] - z[i - 1]) > z[i] * 0.03 || Math.abs(z[i] - z[i - W]) > z[i] * 0.03);
      im.data.set(v < 64 ? [255, 0, 200, 255] : v > 192 ? [255, 210, 0, 255] : step ? [0, 0, 0, 255] : [grey, grey, grey, 255], o);
    }
    g.putImageData(im, 0, 0); return cv.toDataURL();
  };

  // along the spots: stand on the ground nearest to the last spot's height, look, and keep the biggest sight of each place
  const keys = new Map(); let lastY = null, lastX = 0, lastZ = 0;
  // A very long lens makes the viewer's size culling keep every small piece (look.js cull), so no part is missing from a check because the last picture was far away.
  window.prepare = async () => {
    app.setLens(0.02);
    await new Promise(done => { let n = 0; const off = app.on('drawn', () => { if (++n === 3) { off(); done(); } else setTimeout(() => app.invalidate(), 250); }); app.invalidate(); });
  };
  // The surfaces a walker can have under the feet at a spot. Along a walk: the one next to the last spot's height, which keeps to decks and
  // bridges. Elsewhere the lowest; round a station also a deck or bridge 2 to 12 m over it.
  function floors(x, z, sort) {
    const near = lastY !== null && Math.hypot(x - lastX, z - lastZ) < 14, all = app.world.groundsAt(x, z), low = all.length ? all[all.length - 1] : null;
    let y = near ? app.world.groundAt(x, z, lastY + 1.2) : null;
    if (y === null || (near && lastY - y > 4)) y = low;
    const out = y === null ? [] : [y];
    if (sort === 'station' && low !== null) for (const g of [low, ...all]) if ((g === low || (g - low > 2 && g - low < 12)) && out.every(o => Math.abs(o - g) > 2)) out.push(g);
    return { out, low };
  }
  window.walk = async spots => {
    let looked = 0, inside = 0, nowhere = 0;
    for (const [x, z, sort] of spots) {
      const { out, low } = floors(x, z, sort);
      if (!out.length) { nowhere++; continue; }
      lastY = out[0]; lastX = x; lastZ = z;
      for (const y of out) {
        app.camera.position.set(x, y + 1.65, z); app.camera.updateMatrixWorld(); app.world.updateLevels();
        dress();
        try {
          const r = window.look(x, y, z); looked++;
          if (r.inside) { inside++; continue; }
          for (const f of r.out) {
            const key = `${f.type}:${Math.round(f.at[0] / 2)}:${Math.round(f.at[1] / 2)}:${Math.round(f.at[2] / 2)}`, old = keys.get(key);
            const where = { over: Math.round((f.at[1] - y) * 10) / 10, up: Math.round((y - low) * 10) / 10, sort };
            if (old) { old.seen++; if (f.size > old.size) Object.assign(old, { size: f.size, sky: f.sky || old.sky, eye: f.eye, look: f.look, dist: f.dist, px: f.px, ...where }); continue; }
            keys.set(key, { type: f.type, sky: f.sky, at: f.at, dist: f.dist, px: f.px, size: f.size, eye: f.eye, look: f.look, ...where, by: nameAt(new THREE.Vector3(f.eye[0], f.eye[1] + 1.65, f.eye[2]), new THREE.Vector3(...f.dir)), seen: 1 });
          }
        } finally { undress(); }
      }
    }
    return { looked, inside, nowhere };
  };
  window.findings = () => [...keys.values()];
};
