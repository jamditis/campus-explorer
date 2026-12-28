// The small moments some finds have (viewer/finds.js), each made for its place. Every sound is a recording
// (viewer/sound/CREDITS.md) played through the ambient sound's way out (viewer/sound.js), so it is silent until the sound
// is on and follows its fades and pauses. A moment runs only while the walker stands at its find; `start` returns
// the function that ends it. Motion is left out with reduced motion; the hawk shape is left out on the lite profile.
import { hawkPose, duskLevel } from './finds-math.js';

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
  function fieldNight() {
    app.look.setFloods(true); // from dusk on, as the lamps of the campus (lamp-math.js lampsUp)
    return bed('crowd', () => 0.5 * duskLevel(app.sun?.elevation ?? 30), [['lowpass', 1600]], () => app.look.setFloods(false)); // across the field: no word is heard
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

  const MOMENTS = { bell, piano, 'field-night': fieldNight, rink, hawk };
  return { start: f => MOMENTS[f.moment]?.(f) ?? (() => {}) };
}
