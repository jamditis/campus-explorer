// The small moments some finds have (viewer/finds.js), each made for its place. Every sound is our own synthesis
// in the browser, played through the ambient sound's master gain (viewer/sound.js), so it is silent until the sound
// is on and follows its fades and pauses. A moment runs only while the walker stands at its find; `start` returns
// the function that ends it. Motion is left out with reduced motion; the hawk shape is left out on the lite profile.
import { bellPartials, hawkPose, duskLevel, practiceNotes, midiHz, stepLength, clusterTops, montclairClock, nextTrain, trainLine } from './finds-math.js';

const TICK_MS = 250;

export function createMoments(app) {
  const { THREE } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let noise = null; // two seconds of white noise, made once per audio context

  /** The audio context and the ambient master gain while the ambient sound plays, else null. */
  function audio() {
    const s = app.sound;
    if (s?.state !== 'playing' || !s.context || !s.output) return null;
    if (noise?.ctx !== s.context) {
      const buf = s.context.createBuffer(1, s.context.sampleRate * 2, s.context.sampleRate), d = buf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      noise = { ctx: s.context, buf };
    }
    return { ctx: s.context, out: s.output };
  }
  function noiseSource(ctx) {
    const src = ctx.createBufferSource(); src.buffer = noise.buf; src.loop = true;
    src.loopStart = Math.random(); src.loopEnd = src.loopStart + 0.9; // a random stretch, so repeats do not line up
    return src;
  }
  /** A gain node into `out` (or the master), with a filter chain given as [type, frequency, Q] triples. */
  function chain(ctx, out, level, filters = []) {
    const g = ctx.createGain(); g.gain.value = level;
    let head = g;
    for (const [type, frequency, Q = 0.7] of filters) {
      const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = frequency; f.Q.value = Q;
      head.connect(f); head = f;
    }
    head.connect(out);
    return g;
  }
  /** A short noise burst: a footstep, a skate's bite, a knock. */
  function burst(ctx, out, at, { level, dur, filters }) {
    const src = noiseSource(ctx), g = chain(ctx, out, 0, filters);
    g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(level, at + Math.min(0.01, dur / 4));
    g.gain.setTargetAtTime(0, at + dur * 0.3, dur / 3);
    src.connect(g); src.start(at); src.stop(at + dur * 2.5);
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

  // ---- Cole Hall: the tower's bell, one soft strike as you arrive ----
  function bell() {
    const a = audio(); if (!a) return () => {};
    const at = a.ctx.currentTime + 0.3;
    for (const p of bellPartials(220)) {
      const o = a.ctx.createOscillator(), g = a.ctx.createGain();
      o.frequency.value = p.f;
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(p.gain * 0.12, at + 0.004);
      g.gain.setTargetAtTime(0, at + 0.004, p.decay / 4);
      o.connect(g).connect(a.out); o.start(at); o.stop(at + p.decay * 1.5);
    }
    return () => {};
  }

  // ---- Chapin Hall: someone practising the piano behind a window, by day ----
  function piano() {
    let bus = null, next = 0, phrase = 0;
    const note = (ctx, at, midi, dur, vel) => {
      const f0 = midiHz(midi);
      for (let n = 1; n <= 6; n++) {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = f0 * n * (1 + 0.0004 * n * n); // a string's slight stretch
        const amp = vel * 0.5 / n ** 1.4, decay = (1.8 / n) * Math.min(1.5, 220 / f0 + 0.6);
        g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(amp, at + 0.006);
        g.gain.setTargetAtTime(0, at + 0.006, decay / 3);
        g.gain.setTargetAtTime(0, at + dur, 0.08); // the key comes up and the damper falls
        o.connect(g).connect(bus); o.start(at); o.stop(at + dur + 0.6);
      }
    };
    return loop((a, now) => {
      if (!a) return; // a paused context keeps its clock, so the notes already queued and `next` stay in step
      const h = localHour();
      if (h < 9 || h >= 21) return; // practice rooms are quiet at night
      bus ??= chain(a.ctx, a.out, 0.11, [['lowpass', 1600], ['highpass', 160]]); // through the glass
      const t = a.ctx.currentTime;
      if (next < t) next = t + 0.5;
      while (next < t + 1.2) {
        const notes = practiceNotes(phrase++);
        for (const [midi, dur, vel] of notes) { note(a.ctx, next, midi, dur, vel); next += dur; }
        next += 1.6 + Math.random() * 2.5; // a pause between runs
      }
    }, () => retire(bus));
  }

  // ---- the amphitheatre: your footsteps come back off the stone tiers ----
  function footsteps() {
    let bus = null, echo = [], last = null, walked = 0;
    return loop(a => {
      if (!a) return;
      if (!bus) {
        // dry steps, and a short slap-back from the tiers with a darker tail
        bus = chain(a.ctx, a.out, 0.5);
        const delay = a.ctx.createDelay(1), fb = a.ctx.createGain(), wet = chain(a.ctx, a.out, 0.55, [['lowpass', 2400]]);
        delay.delayTime.value = 0.19; fb.gain.value = 0.32;
        bus.connect(delay); delay.connect(fb).connect(delay); delay.connect(wet);
        echo = [delay, fb, wet];
      }
      const p = app.player.focus;
      if (last && app.player.grounded) walked += Math.hypot(p.x - last.x, p.z - last.z);
      last = { x: p.x, z: p.z };
      const stride = stepLength();
      // a runner covers about 1.75 m in a tick: every whole stride is a step, spread over the next tick
      const steps = Math.min(4, Math.floor(walked / stride));
      walked %= stride; // strides past the cap (after a pause in the sound) are dropped, not played later
      for (let i = 0; i < steps; i++) burst(a.ctx, bus, a.ctx.currentTime + 0.02 + i * 0.25 / steps, { level: 0.45, dur: 0.06, filters: [['highpass', 180], ['lowpass', 1500]] });
    }, () => retire(bus, echo));
  }

  // ---- Sprague Field at dusk: the field lights come on and a crowd murmurs ----
  function fieldNight(f) {
    let crowd = null, glow = null, pool = null, lit = 0, lamps = [], scanAt = 0;
    const voices = [];
    return loop((a, now) => {
      // the pole meshes only; looked for again while poles in tiles still loading may be missing
      if (lamps.length < 4 && now >= scanAt) {
        scanAt = now + 3000;
        const found = lampHeads(/field_?light_?pole|light_Sprague_E_(head|luminaires)/i, f, 150);
        if (found.length > lamps.length) {
          lamps = found;
          if (glow) { app.scene.remove(glow); glow.geometry.dispose(); glow.material.dispose(); glow = null; }
        }
      }
      const want = duskLevel(app.sun?.elevation ?? 30);
      lit = calm ? want : lit + (want - lit) * 0.15; // the lamps warm up over a few seconds (at once with reduced motion)
      if (lamps.length) {
        glow ??= glowPoints(lamps);
        pool ??= lightPool(f);
        glow.material.opacity = lit; glow.visible = lit > 0.01;
        if (pool) { pool.material.opacity = lit * 0.95; pool.visible = lit > 0.01; }
        app.invalidate();
      }
      if (!a) return;
      if (!crowd) {
        crowd = chain(a.ctx, a.out, 0);
        for (const [fq, q] of [[350, 0.8], [900, 1.2]]) {
          const src = noiseSource(a.ctx), g = chain(a.ctx, crowd, fq < 500 ? 0.18 : 0.08, [['bandpass', fq, q]]);
          src.connect(g); src.start(); voices.push(src);
        }
      }
      const t = a.ctx.currentTime, swell = Math.random() < 0.01 ? 2.2 : 1; // now and then the crowd lifts
      crowd.gain.setTargetAtTime(want * swell * (0.8 + Math.random() * 0.4), t, swell > 1 ? 0.6 : 1.5);
    }, () => {
      retire(crowd, [], voices);
      for (const m of [glow, pool]) if (m) { app.scene.remove(m); m.geometry.dispose(); m.material.dispose(); }
      app.invalidate();
    });
  }

  // ---- the ice arena: skates and a puck behind the walls ----
  function rink() {
    let bus = null, nextCut = 0, nextPuck = 0;
    return loop(a => {
      if (!a) return;
      bus ??= chain(a.ctx, a.out, 0.8, [['lowpass', 3200]]); // heard through the building (a 1,400 Hz wall took the skates' hiss out whole)
      const t = a.ctx.currentTime;
      if (t >= nextCut) {
        burst(a.ctx, bus, t + 0.05, { level: 0.14, dur: 0.35 + Math.random() * 0.4, filters: [['bandpass', 1800 + Math.random() * 1200, 1.5]] });
        nextCut = t + 0.6 + Math.random() * 1.8;
      }
      if (t >= nextPuck) {
        burst(a.ctx, bus, t + 0.1, { level: 0.25, dur: 0.05, filters: [['lowpass', 500]] }); // the puck off the boards
        nextPuck = t + 4 + Math.random() * 7;
      }
    }, () => retire(bus));
  }

  // ---- the TV Tower: a red-tailed hawk circles over the mast, and calls ----
  // low and wide enough for a level walk view (50 degrees tall, so 25 above the horizon): from the mast the hawk flies
  // 14 to 23 degrees up; from the edge of the find (40 m out) it is under 25 for about three quarters of the circle
  const HAWK = { radius: 70, height: 25 };
  function hawk(f) {
    let mesh = null, off = null, nextCry = 0, bus = null, calls = [];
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
      // the red-tail's hoarse, falling kee-eeee-ar, far off: a rasped sawtooth sliding down
      const at = t + 0.8 + Math.random(), o = a.ctx.createOscillator(), rasp = a.ctx.createOscillator(), rg = a.ctx.createGain();
      bus ??= chain(a.ctx, a.out, 1); // its own bus, so leaving fades out a call already scheduled
      const g = chain(a.ctx, bus, 0, [['bandpass', 2600, 2.5]]);
      o.type = 'sawtooth'; o.frequency.setValueAtTime(3000, at); o.frequency.exponentialRampToValueAtTime(2100, at + 1.6);
      rasp.frequency.value = 70; rg.gain.value = 250; rasp.connect(rg).connect(o.frequency);
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(0.07, at + 0.12); g.gain.setTargetAtTime(0, at + 1.2, 0.2);
      o.connect(g); o.start(at); rasp.start(at); o.stop(at + 2.2); rasp.stop(at + 2.2);
      calls = [o, rasp]; // the call before this one has ended (14 s or more apart)
    }, () => retire(bus, [], calls));
    return () => { stop(); drop(); };
  }

  // ---- the station: the next train by the real timetable, and a train that pulls in when one is due ----
  function train(f, ui) {
    let lineAt = 0, heard = null;
    const sounds = []; // two trains can be due a minute apart (4:17 and 4:18 PM)
    return loop((a, now) => {
      if (now < lineAt) return;
      lineAt = now + 5000;
      const clock = app.trains?.clock() ?? montclairClock(new Date()), next = nextTrain(f.timetable, clock);
      ui.line(trainLine(next, clock.day, clock.date));
      // a train due within the minute: hear it come in, stand and go (once per train)
      if (a && next && next.wait <= 1 && heard !== next.clock) { heard = next.clock; sounds.push(trainSound(a)); }
    }, () => { for (const t of sounds) retire(t.bus, [], t.sources); }); // walking off fades every train out
  }
  /** A train coming in, standing and leaving, on its own bus: returns the bus and its sources so leaving can end it. */
  function trainSound(a) {
    const { ctx } = a, t = ctx.currentTime, out = chain(ctx, a.out, 1), sources = [];
    const rumble = chain(ctx, out, 0, [['lowpass', 160]]), clatter = chain(ctx, out, 0, [['bandpass', 420, 1.2]]);
    const r = noiseSource(ctx), c = noiseSource(ctx);
    r.connect(rumble); c.connect(clatter); r.start(t); c.start(t); sources.push(r, c);
    // in over 25 s, brakes, a stand of 30 s at the platform, out over 25 s
    rumble.gain.setValueAtTime(0, t); rumble.gain.linearRampToValueAtTime(0.5, t + 25); rumble.gain.linearRampToValueAtTime(0.12, t + 30);
    rumble.gain.linearRampToValueAtTime(0.12, t + 58); rumble.gain.linearRampToValueAtTime(0.45, t + 66); rumble.gain.linearRampToValueAtTime(0, t + 85);
    clatter.gain.setValueAtTime(0, t); clatter.gain.linearRampToValueAtTime(0.06, t + 24); clatter.gain.linearRampToValueAtTime(0, t + 30);
    clatter.gain.setValueAtTime(0, t + 60); clatter.gain.linearRampToValueAtTime(0.05, t + 68); clatter.gain.linearRampToValueAtTime(0, t + 85);
    for (const fq of [2950, 3610]) { // the brakes' squeal as it stops
      const o = ctx.createOscillator(), g = chain(ctx, out, 0);
      o.frequency.value = fq; o.connect(g);
      g.gain.setValueAtTime(0, t + 25); g.gain.linearRampToValueAtTime(0.012, t + 26.5); g.gain.linearRampToValueAtTime(0, t + 29.5);
      o.start(t + 25); o.stop(t + 30); sources.push(o);
    }
    r.stop(t + 86); c.stop(t + 86);
    return { bus: out, sources };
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

  const MOMENTS = { bell, piano, footsteps, 'field-night': fieldNight, rink, hawk, train };
  return { start: (f, ui) => MOMENTS[f.moment]?.(f, ui) ?? (() => {}) };
}
