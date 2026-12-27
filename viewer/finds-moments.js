// The small moments some finds have (viewer/finds.js), each made for its place. Every sound is a recording
// (viewer/sound/CREDITS.md) played through the ambient sound's way out (viewer/sound.js), so it is silent until the sound
// is on and follows its fades and pauses. A moment runs only while the walker stands at its find; `start` returns
// the function that ends it. Motion is left out with reduced motion; the hawk shape is left out on the lite profile.
import { hawkPose, duskLevel, clusterTops } from './finds-math.js';

const TICK_MS = 250;
const RETRY_MS = 60000; // a loop that did not load is asked for again after this

export function createMoments(app) {
  const { THREE } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /** The ambient sound with its audio context while it plays, else null. */
  function audio() {
    const s = app.sound;
    return s?.state === 'playing' && s.context && s.output ? { ctx: s.context, out: s.output, sound: s } : null;
  }
  /** A gain node into `out`, with a filter chain given as [type, frequency] pairs. */
  function chain(ctx, out, level, filters = []) {
    const g = ctx.createGain(); g.gain.value = level;
    let head = g;
    for (const [type, frequency] of filters) {
      const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = frequency;
      head.connect(f); head = f;
    }
    head.connect(out);
    return g;
  }
  /** One take of the recording `name` into `out`; its source, once it plays, or null when it did not load or `gone()`. */
  async function play(a, name, out, gone = () => false) {
    try {
      const { buf, takes } = await a.sound.clip(name), [from, seconds] = takes[Math.floor(Math.random() * takes.length)];
      if (gone()) return null;
      const src = a.ctx.createBufferSource(); src.buffer = buf; src.connect(out); src.start(0, from, seconds);
      src.onended = () => src.disconnect();
      return src;
    } catch (e) { console.warn('sound:', e); return null; }
  }
  /**
   * A loop that runs while the walker stays: `tick(a, now)` every TICK_MS with the audio when it plays (a is null
   * otherwise); `end(a)` once at the end. A sound turned on while you stand there joins in at the next tick.
   */
  function loop(tick, end = () => {}) {
    let a = null;
    const step = () => { a = audio(); tick(a, performance.now()); };
    const id = setInterval(step, TICK_MS); step();
    return () => { clearInterval(id); end(audio()); };
  }

  /** Fade a bus out, then stop its running sources and take its nodes out of the graph. */
  function retire(bus, nodes = [], sources = []) {
    if (!bus) return;
    bus.gain.setTargetAtTime(0, bus.context.currentTime, 0.4);
    setTimeout(() => {
      for (const s of sources) { try { s.stop(); } catch { /* already stopped */ } }
      for (const n of [bus, ...nodes]) n.disconnect();
    }, 2500);
  }

  /** A recorded loop that sounds while the walker stays, as loud as `level()` says. `filters`: what stands between. */
  function bed(name, level, filters = [], end = () => {}) {
    let run = null, bus = null, gone = false, next = 0;
    return loop((a, now) => {
      if (!a) return;
      if (!run && now >= next) {
        next = Infinity; bus ??= chain(a.ctx, a.out, 1, filters);
        a.sound.loop(name, bus).then(r => { if (gone) r.stop(); else run = r; }, e => { next = performance.now() + RETRY_MS; console.warn('sound:', e); });
      }
      run?.gain.gain.setTargetAtTime(level(), a.ctx.currentTime, 1.2);
    }, () => { gone = true; end(); retire(bus, [], run ? [run] : []); });
  }

  // ---- Cole Hall: the tower's bell, one strike as you arrive ----
  function bell() {
    const a = audio(); if (!a) return () => {};
    let gone = false; play(a, 'bell', chain(a.ctx, a.out, 0.45), () => gone);
    return () => { gone = true; }; // a stroke that sounds rings out
  }

  // ---- Chapin Hall: someone at the piano behind a window, by day ----
  function piano() {
    let bus = null, src = null, next = 0, gone = false;
    return loop((a, now) => {
      if (!a || now < next) return; // a paused context keeps its place in the piece
      const h = localHour();
      if (h < 9 || h >= 21) return; // practice rooms are quiet at night
      bus ??= chain(a.ctx, a.out, 0.4, [['lowpass', 1800], ['highpass', 160]]); // through the glass
      next = Infinity;
      play(a, 'piano', bus, () => gone).then(s => { src = s; if (s) s.onended = () => { s.disconnect(); next = performance.now() + 5000 + 5000 * Math.random(); }; else next = performance.now() + 30000; });
    }, () => { gone = true; retire(bus, [], src ? [src] : []); });
  }

  // ---- Sprague Field at dusk: the field lights come on and a crowd murmurs ----
  function fieldNight(f) {
    let glow = null, pool = null, lit = 0, lamps = [], scanAt = 0;
    const dusk = () => duskLevel(app.sun?.elevation ?? 30), crowd = bed('crowd', () => 0.5 * dusk(), [['lowpass', 1600]]); // across the field: no word is heard
    const lights = loop((a, now) => {
      // the pole meshes only; looked for again while poles in tiles still loading may be missing
      if (lamps.length < 4 && now >= scanAt) {
        scanAt = now + 3000;
        const found = lampHeads(/field_?light_?pole|light_Sprague_E_(head|luminaires)/i, f, 150);
        if (found.length > lamps.length) {
          lamps = found;
          if (glow) { app.scene.remove(glow); glow.geometry.dispose(); glow.material.dispose(); glow = null; }
        }
      }
      const want = dusk();
      lit = calm ? want : lit + (want - lit) * 0.15; // the lamps warm up over a few seconds (at once with reduced motion)
      if (lamps.length) {
        glow ??= glowPoints(lamps);
        pool ??= lightPool(f);
        glow.material.opacity = lit; glow.visible = lit > 0.01;
        if (pool) { pool.material.opacity = lit * 0.95; pool.visible = lit > 0.01; }
        app.invalidate();
      }
    }, () => {
      for (const m of [glow, pool]) if (m) { app.scene.remove(m); m.geometry.dispose(); m.material.dispose(); }
      app.invalidate();
    });
    return () => { crowd(); lights(); };
  }

  // ---- the ice arena: a hockey game behind the walls ----
  const rink = () => bed('rink', () => 0.5, [['lowpass', 2600]]);

  // ---- the TV Tower: a red-tailed hawk circles over the mast, and calls ----
  // low and wide enough for a level walk view (50 degrees tall, so 25 above the horizon): from the mast the hawk flies
  // 14 to 23 degrees up; from the edge of the find (40 m out) it is under 25 for about three quarters of the circle
  const HAWK = { radius: 70, height: 25 };
  function hawk(f) {
    let mesh = null, off = null, nextCry = 0, bus = null, gone = false;
    if (!calm && app.world.profile !== 'lite') {
      const y = app.world.groundAt(f.x, f.z, null, { builtOnly: true }) ?? app.camera.position.y;
      const shape = new THREE.Shape([[0, 0.25], [0.35, 0.05], [1.2, 0.12], [0.35, -0.12], [0.1, -0.45], [-0.1, -0.45], [-0.35, -0.12], [-1.2, 0.12], [-0.35, 0.05]].map(([u, v]) => new THREE.Vector2(u, v)));
      const geo = new THREE.ShapeGeometry(shape); geo.rotateX(-Math.PI / 2);
      mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x2a2420, side: THREE.DoubleSide }));
      mesh.scale.setScalar(0.6); // a red-tail's wings span about 1.2 m
      app.scene.add(mesh);
      // start on the far side of the place from the walker, where someone looking at it will see the bird
      const w = app.player.focus, phase = Math.atan2(f.z - w.z, f.x - w.x), t0 = performance.now(), ends = t0 + 60000;
      off = app.on('frame', ({ time }) => {
        if (time > ends) { drop(); return; }
        const h = hawkPose((time - t0) / 1000, { phase, ...HAWK });
        mesh.position.set(f.x + h.x, y + h.y, f.z + h.z);
        mesh.rotation.set(0, h.yaw, 0); mesh.rotateZ(h.bank);
        app.invalidate();
      });
    }
    function drop() {
      if (!mesh) return;
      off(); app.scene.remove(mesh); mesh.geometry.dispose(); mesh.material.dispose(); mesh = null; app.invalidate();
    }
    const stop = loop(a => {
      if (!a) return;
      const t = a.ctx.currentTime;
      if (t < nextCry) return;
      nextCry = t + 14 + Math.random() * 12;
      bus ??= chain(a.ctx, a.out, 0.35); // its own bus, so leaving fades out a call that sounds
      play(a, 'hawk', bus, () => gone);
    }, () => { gone = true; retire(bus); });
    return () => { stop(); drop(); };
  }

  // ---- helpers ----
  /** The hour on the device's clock in Montclair: the piano keeps real hours. */
  function localHour() {
    const h = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hourCycle: 'h23' }).format(new Date());
    return Number(h);
  }
  /** The tops of the light poles the model has near a find: the highest vertices of meshes whose name matches. */
  function lampHeads(re, f, within) {
    const pts = [], v = new THREE.Vector3();
    app.scene.traverse(o => {
      if (!o.isMesh || !re.test(o.name) || !o.geometry?.attributes?.position) return;
      o.updateWorldMatrix(true, false);
      const pos = o.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
        if (Math.hypot(v.x - f.x, v.z - f.z) <= within) pts.push([v.x, v.y, v.z]);
      }
    });
    // a pole's mesh can carry other joined parts (footings): keep only heads standing 15 m or more over the ground
    return clusterTops(pts, { band: 1.2, radius: 4 }).filter(([x, y, z]) => {
      const g = app.world.isLoaded(x, z) ? app.world.groundAt(x, z) : null;
      return g != null && y - g >= 15;
    });
  }
  /** One draw call: a soft warm point at each lamp head, drawn over the haze. */
  function glowPoints(heads) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(heads.flat(), 3));
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, 'rgba(255,250,235,1)'); grad.addColorStop(0.25, 'rgba(255,236,200,.55)'); grad.addColorStop(1, 'rgba(255,230,190,0)');
    g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    const mat = new THREE.PointsMaterial({ map: tex, size: 9, sizeAttenuation: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const pts = new THREE.Points(geo, mat); pts.visible = false;
    const dispose = mat.dispose.bind(mat); mat.dispose = () => { tex.dispose(); dispose(); };
    app.scene.add(pts);
    return pts;
  }

  /** The lit field under the lamps: a soft warm disc laid on the turf, one draw call, added over what is there. */
  function lightPool(f) {
    const y = app.world.groundAt(f.x, f.z); if (y == null) return null;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, 'rgba(255,248,232,1)'); grad.addColorStop(0.7, 'rgba(255,244,222,.9)'); grad.addColorStop(1, 'rgba(255,240,210,0)');
    g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
    const dispose = mat.dispose.bind(mat); mat.dispose = () => { tex.dispose(); dispose(); };
    const geo = new THREE.PlaneGeometry(130, 90); geo.rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geo, mat); mesh.position.set(f.x, y + 0.08, f.z); mesh.visible = false;
    app.scene.add(mesh);
    return mesh;
  }

  const MOMENTS = { bell, piano, 'field-night': fieldNight, rink, hawk };
  return { start: f => MOMENTS[f.moment]?.(f) ?? (() => {}) };
}
