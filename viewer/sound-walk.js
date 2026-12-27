// The walker's own sounds and the room round them: steps on what the foot meets, entrance doors, the size of the room
// (a few rays to its walls and ceiling), its echo and its air. sound.js takes from `room()` how much the walls dull what
// is outside. Loaded by sound.js with the first start.
import { echoOf, fillEcho, indoorGains, muffled, onsets, roomSize, STEPS, surfaceOf } from './sound-math.js';
import { stepLength } from './finds-math.js';
import { volumeAt } from './rooms-math.js';

const LOOK_MS = 400, REACH = 25, STEP_LEVEL = 0.32, DOOR_LEVEL = 0.5, DOOR_M = 7; // UNVERIFIED levels
const OPEN = { indoors: false, roof: false, muffled: 0, area: 0, volume: 0, walls: 0, door: 0, echo: 'open' };

export function createSoundWalk(app, bus) {
  const { ctx } = bus, { Vector3 } = app.THREE;
  const node = (type, value) => { const n = ctx[`create${type}`](); if (value != null) n.gain.value = value; return n; };
  const steps = node('Gain', 1), send = node('Gain', 1), wet = node('Gain', 0.05), air = node('Gain', 0), convolver = ctx.createConvolver();
  steps.connect(bus.inside); steps.connect(send); send.connect(convolver).connect(wet).connect(bus.inside);

  // two seconds of white noise for the steps, and a duller one for the air of a room
  const noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = noise.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const hum = ctx.createBufferSource(), dull = ctx.createBiquadFilter(); hum.buffer = noise; hum.loop = true;
  dull.type = 'lowpass'; dull.frequency.value = 260; hum.connect(dull).connect(air).connect(bus.inside); hum.start();

  // ---- the room ----
  const echoes = new Map(); // name -> its impulse response, made once
  let last = OPEN, lookedAt = 0, ringing = '', soft = false;
  function ring(e) {
    if (ringing === e.name) return;
    ringing = e.name;
    if (!echoes.has(e.name)) { const b = ctx.createBuffer(2, Math.ceil(ctx.sampleRate * e.seconds), ctx.sampleRate); fillEcho([b.getChannelData(0), b.getChannelData(1)], ctx.sampleRate, e.seconds); echoes.set(e.name, b); }
    wet.gain.setTargetAtTime(0, ctx.currentTime, 0.02); // the old echo goes before the new one comes: a swap under sound clicks
    setTimeout(() => { if (ringing !== e.name) return; convolver.buffer = echoes.get(e.name); wet.gain.setTargetAtTime(e.wet * 4, ctx.currentTime, 0.05); }, 80);
  }
  const UP = new Vector3(0, 1, 0), eye = new Vector3(), way = new Vector3(), near = { builtOnly: true };
  /** The room round the visitor: open air unless the walker stands under a roof or in a building with rooms. */
  function room(force = false) {
    const now = performance.now(); if (!force && now - lookedAt < LOOK_MS) return last;
    lookedAt = now; last = OPEN;
    const p = app.camera.position, walking = app.state.mode === 'walk' && app.player.placed && !app.away;
    const indoors = !app.away && !!app.rooms?.volumes.length && volumeAt(app.rooms.volumes, p) >= 0;
    if (walking || indoors) {
      eye.copy(p); const top = app.world.raycast(eye, UP, 30, near)?.distance ?? null;
      if (indoors || top != null) {
        const hits = Array.from({ length: 8 }, (_, i) => app.world.raycast(eye, way.set(Math.cos(i * Math.PI / 4 + 0.3), 0, Math.sin(i * Math.PI / 4 + 0.3)), REACH, near)?.distance ?? null);
        const known = hits.filter(h => h != null).sort((a, b) => a - b), mid = known[known.length >> 1] ?? 8;
        const { area, volume, closed } = roomSize(indoors ? hits.map(h => h ?? mid) : hits, 1.65 + (top ?? 2)); // glass gives a ray no wall: as far as the others
        const door = app.doors?.openNear(p, 9) ?? 0, state = { indoors, roof: top != null, walls: closed, door };
        last = { ...state, muffled: muffled(state), area, volume };
      }
    }
    const e = echoOf({ ...last, soft: soft && last.indoors }); last = { ...last, echo: e.name }; ring(e);
    air.gain.setTargetAtTime(indoorGains({ indoors }).tone, ctx.currentTime, 0.4);
    return last;
  }

  // ---- the steps ----
  let from = null, walked = 0, count = 0, snow = null;
  const DOWN = new Vector3(0, -1, 0), foot = new Vector3();
  function hit([at, dur, level, hertz, Q], t, loud, pitch, out) {
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), s = t + at;
    src.buffer = noise; f.type = 'bandpass'; f.frequency.value = hertz * pitch; f.Q.value = Q;
    g.gain.setValueAtTime(0, s); g.gain.linearRampToValueAtTime(level * loud, s + Math.min(0.004, dur / 4)); g.gain.setTargetAtTime(0, s + dur * 0.35, dur / 2.5);
    src.connect(f).connect(g).connect(out); src.start(s, Math.random(), dur * 5 + 0.05);
    src.onended = () => { src.disconnect(); f.disconnect(); g.disconnect(); };
  }
  function crunch(t, loud, out) {
    snow ??= bus.decode('snow').then(buf => ({ buf, at: onsets(buf.getChannelData(0), buf.sampleRate) }), e => { snow = null; console.warn('sound:', e); return null; });
    snow.then(s => {
      if (!s?.at.length) return;
      const src = ctx.createBufferSource(), g = ctx.createGain(), k = s.at[Math.floor(Math.random() * s.at.length)] / s.buf.sampleRate, at = Math.max(t, ctx.currentTime);
      src.buffer = s.buf; src.playbackRate.value = 0.94 + 0.12 * Math.random(); src.connect(g).connect(out);
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(loud * 1.6, at + 0.02); g.gain.setTargetAtTime(0, at + 0.3, 0.06);
      src.start(at, k, 0.6); src.onended = () => { src.disconnect(); g.disconnect(); };
    });
  }
  function step(speed) {
    const p = app.player.position, h = app.world.raycast(foot.set(p.x, p.y + 0.4, p.z), DOWN, 1.4, near), m = h && [].concat(h.object.material)[0];
    const w = app.weather?.state, on = surfaceOf({ cat: m?.userData.cat ?? '', mat: m?.name ?? '' }, { white: w?.white ?? 0, wet: w?.wet ?? 0, indoors: last.indoors || last.roof });
    soft = on === 'carpet';
    const t = ctx.currentTime + 0.01, loud = STEP_LEVEL * Math.min(1.5, 0.75 + 0.08 * speed) * (0.8 + 0.4 * Math.random()), pitch = 0.92 + 0.16 * Math.random();
    count++;
    let out = steps;
    if (ctx.createStereoPanner) { out = ctx.createStereoPanner(); out.pan.value = count % 2 ? 0.14 : -0.14; out.connect(steps); setTimeout(() => out.disconnect(), 1500); }
    if (on === 'snow') crunch(t, loud, out); else for (const b of STEPS[on]) hit(b, t, loud, pitch, out);
    api.on = on;
  }
  app.on('frame', ({ dt }) => {
    if (app.state.mode !== 'walk' || !app.player.placed || !bus.playing) { from = null; return; }
    const p = app.player.position;
    if (from) {
      const d = Math.hypot(p.x - from.x, p.z - from.z);
      if (d > 4) walked = 0; else if (app.player.grounded) walked += d; // a jump to another place is no walk
      if (walked >= stepLength()) { walked %= stepLength(); step(d / Math.max(dt, 0.001)); }
    }
    from = { x: p.x, z: p.z };
  });

  // ---- the doors ----
  let doorClip = null;
  app.on('door', ({ at, opening }) => {
    const c = app.camera.position, far = Math.hypot(at.x - c.x, at.y - c.y, at.z - c.z);
    if (!bus.playing || far > 30) return;
    doorClip ??= Promise.all([bus.decode('door'), fetch('./viewer/sound/clips.json').then(r => r.json())]).then(([buf, t]) => ({ buf, takes: t.door }), e => { doorClip = null; console.warn('sound:', e); return null; });
    doorClip.then(k => {
      if (!k) return;
      const half = k.takes.length / 2, [start, seconds] = k.takes[Math.floor(Math.random() * half) + (opening ? 0 : half)]; // the first half opens, the second shuts
      const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = k.buf; g.gain.value = DOOR_LEVEL * Math.min(1, DOOR_M / Math.max(1, far)) * (opening ? 0.6 : 1);
      src.connect(g).connect(steps); src.start(0, start, seconds); src.onended = () => { src.disconnect(); g.disconnect(); };
    });
  });

  const api = { room, echo: send, out: steps, on: null, get last() { return last; }, get steps() { return count; } };
  return api;
}
