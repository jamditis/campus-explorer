// What is heard now and then, each from its own place: birds in the trees near the visitor and at the ponds, geese
// overhead, an owl at night (which and when: CALLS in sound-math.js), and the trains where they run. Loaded by sound.js
// with the first start; everything goes through the way in for outdoor sounds, so walls dull it.
import { callGap, callsNow, pickCall, pondDistance, PONDS } from './sound-math.js';
import { pointAt } from './trains-math.js';
import { zonedParts } from './sun.js';
import { dayOf } from './season-math.js';

const TICK_MS = 250, NEAR = [9, 48], FAR = [40, 110]; // metres to a tree with a caller in it
const TRAIN_M = 900, STATION = { x: -25, z: -1075 }, ARRIVES = 190; // from here a slowing train is heard with its bell and brakes
const TRAIN_LEVEL = 0.9, CALL_LEVEL = 0.5, ECHO = 0.22; // UNVERIFIED levels

export function createSoundLife(app, bus) {
  const { ctx } = bus, heard = [], clips = new Map(), rnd = (a, b) => a + (b - a) * Math.random();
  let next = ctx.currentTime + 3, table = null, train = null;
  const arrived = new Map(); // train -> its distance to the station at the last look, or 'in'

  /** The takes of a clip: { buf, takes: [[from, seconds], ...] }. A failed one is tried again the next time. */
  async function clip(name) {
    table ??= fetch('./viewer/sound/clips.json').then(r => { if (!r.ok) throw new Error(`${r.status} clips.json`); return r.json(); }).catch(e => { table = null; throw e; });
    if (!clips.has(name)) clips.set(name, bus.decode(name).catch(e => { clips.delete(name); throw e; }));
    const [takes, buf] = await Promise.all([table, clips.get(name)]);
    return { buf, takes: takes[name] };
  }
  /** Set an audio parameter that older Safari only has as a method of its owner. */
  function place(node, x, y, z, glide = 0) {
    if (!node.positionX) { node.setPosition(x, y, z); return; }
    for (const [k, v] of [['positionX', x], ['positionY', y], ['positionZ', z]]) { if (glide) node[k].setTargetAtTime(v, ctx.currentTime, glide); else node[k].value = v; }
  }
  function panner(x, y, z, ref, rolloff) {
    const p = ctx.createPanner();
    p.panningModel = app.world.profile === 'lite' ? 'equalpower' : 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = ref; p.rolloffFactor = rolloff; p.maxDistance = 5000;
    place(p, x, y, z);
    return p;
  }
  const _d = new app.THREE.Vector3();
  function listen() {
    const l = ctx.listener, c = app.camera; c.getWorldDirection(_d);
    if (l.positionX) {
      const t = ctx.currentTime, to = (p, v) => p.setTargetAtTime(v, t, 0.05);
      to(l.positionX, c.position.x); to(l.positionY, c.position.y); to(l.positionZ, c.position.z);
      to(l.forwardX, _d.x); to(l.forwardY, _d.y); to(l.forwardZ, _d.z);
      _d.set(0, 1, 0).applyQuaternion(c.quaternion); to(l.upX, _d.x); to(l.upY, _d.y); to(l.upZ, _d.z);
    } else { l.setPosition(c.position.x, c.position.y, c.position.z); const f = _d.clone(); _d.set(0, 1, 0).applyQuaternion(c.quaternion); l.setOrientation(f.x, f.y, f.z, _d.x, _d.y, _d.z); }
  }

  /** Where a call comes from: [x, y, z] and, for what flies over, where it goes. */
  function spot(where) {
    const c = app.camera.position, floor = c.y - Math.min(bus.height, 60), turn = rnd(0, 2 * Math.PI);
    if (where === 'pond') {
      const [px, pz] = PONDS.reduce((a, b) => (Math.hypot(a[0] - c.x, a[1] - c.z) < Math.hypot(b[0] - c.x, b[1] - c.z) ? a : b));
      return { from: [px + 14 * Math.cos(turn), floor + 1.5, pz + 14 * Math.sin(turn)] };
    }
    if (where === 'sky') {
      const side = rnd(-25, 25), dx = Math.cos(turn), dz = Math.sin(turn), at = s => [c.x + dx * s - dz * side, floor + 32, c.z + dz * s + dx * side];
      return { from: at(-70), to: at(80) };
    }
    const [lo, hi] = where === 'tree' ? NEAR : FAR;
    const trees = app.treesNear(c.x, c.z, hi).filter(({ c: t }) => { const d = Math.hypot(t.x - c.x, t.z - c.z); return d >= lo && d <= hi; });
    if (trees.length) { const { c: t } = trees[Math.floor(Math.random() * trees.length)]; return { from: [t.x, t.y, t.z] }; }
    const far = rnd(lo + 10, hi); // no tree here: somewhere beyond
    return { from: [c.x + far * Math.cos(turn), floor + 9, c.z + far * Math.sin(turn)] };
  }

  async function call(c) {
    const { buf, takes } = await clip(c.name);
    if (!bus.playing) return;
    const [from, seconds] = takes[Math.floor(Math.random() * takes.length)], { from: a, to } = spot(c.where), t = ctx.currentTime + 0.05;
    const src = ctx.createBufferSource(), g = ctx.createGain(), air = ctx.createBiquadFilter(), p = panner(...a, 12, 0.9), eye = app.camera.position;
    const d = Math.hypot(a[0] - eye.x, a[1] - eye.y, a[2] - eye.z);
    src.buffer = buf; src.playbackRate.value = rnd(0.97, 1.03); g.gain.value = CALL_LEVEL * c.gain * rnd(0.7, 1);
    air.type = 'lowpass'; air.frequency.value = 16000 / (1 + d / 60); // air and leaves take the high tones first
    src.connect(air).connect(g).connect(p).connect(bus.outside);
    const send = ctx.createGain(); send.gain.value = ECHO; p.connect(send); if (bus.echo) send.connect(bus.echo);
    if (to && p.positionX) [p.positionX, p.positionY, p.positionZ].forEach((k, i) => { k.setValueAtTime(a[i], t); k.linearRampToValueAtTime(to[i], t + seconds); });
    src.start(t, from, seconds);
    src.onended = () => { for (const n of [src, air, g, p, send]) n.disconnect(); };
    heard.push({ name: c.name, at: a.map(Math.round) }); if (heard.length > 12) heard.shift();
  }

  function calls() {
    if (ctx.currentTime < next) return;
    const c = app.camera.position, d = zonedParts(app.time?.date ?? new Date()), s = app.weather?.state.s;
    const list = callsNow({ day: dayOf(d.month, d.day), elevation: app.sun?.elevation ?? 30, height: bus.height, pond: pondDistance(c.x, c.z), falling: Math.min(1, (s?.rain ?? 0) + (s?.snow ?? 0)), indoors: !!app.sound.indoors || !!app.away });
    next = ctx.currentTime + (list.length ? callGap(list, Math.random()) : 5);
    const one = pickCall(list, Math.random());
    if (one) call(one).catch(e => console.warn('sound:', e));
  }

  // ---- the trains: the nearest one that runs, where it is; one that comes in is heard with its bell and brakes ----
  const _a = [0, 0, 0];
  function trains() {
    const c = app.camera.position, all = app.away ? [] : app.trains?.now ?? [];
    let best = null, near = TRAIN_M;
    for (const t of all) {
      pointAt(app.trains.tracks.routes[t.route], t.s, _a);
      const d = Math.hypot(_a[0] - c.x, _a[2] - c.z), out = Math.hypot(_a[0] - STATION.x, _a[2] - STATION.z), was = arrived.get(t.train);
      if (d < near) { near = d; best = { t, at: [..._a] }; }
      if (was === 'in') { if (out > ARRIVES + 100) arrived.delete(t.train); continue; }
      if (d < TRAIN_M && t.speed > 2 && out < ARRIVES && was != null && out < was) { arrived.set(t.train, 'in'); arrival([..._a]); } else arrived.set(t.train, out);
    }
    const level = best ? TRAIN_LEVEL * Math.min(1, best.t.speed / 15) : 0;
    if (level > 0.02 && !train) {
      train = { g: ctx.createGain(), p: panner(...best.at, 22, 1.15), src: null }; train.g.gain.value = 0; train.g.connect(train.p).connect(bus.outside);
      const mine = train;
      bus.decode('train').then(buf => { if (train !== mine) return; const src = mine.src = ctx.createBufferSource(); src.buffer = buf; src.loop = true; src.loopStart = 0.06; src.loopEnd = 5.56; src.connect(mine.g); src.start(0, 0.06); }, e => console.warn('sound:', e));
    }
    if (!train) return;
    train.g.gain.setTargetAtTime(level, ctx.currentTime, 0.5);
    if (best) { place(train.p, ...best.at, 0.25); if (train.src) train.src.playbackRate.setTargetAtTime(0.75 + 0.3 * Math.min(1, best.t.speed / 20), ctx.currentTime, 0.5); } else { train.src?.stop(ctx.currentTime + 2); train = null; }
  }
  async function arrival(at) {
    const { buf, takes: [[from, seconds]] } = await clip('arrival'); if (!bus.playing) return;
    const src = ctx.createBufferSource(), g = ctx.createGain(), p = panner(at[0], at[1] + 3, at[2], 22, 1);
    src.buffer = buf; g.gain.value = TRAIN_LEVEL; src.connect(g).connect(p).connect(bus.outside); src.start(0, from, seconds);
    place(p, STATION.x, at[1] + 3, STATION.z, 6); src.onended = () => { src.disconnect(); g.disconnect(); p.disconnect(); };
    heard.push({ name: 'arrival', at: at.map(Math.round) });
  }

  const tick = () => { if (!bus.playing) return; listen(); calls(); trains(); };
  app.on('camera', () => { if (bus.playing) listen(); });
  setInterval(tick, TICK_MS);
  return { heard, call: name => { const c = callsNow({ day: 172, elevation: 20, height: 2 }).find(k => k.name === name); return c && call(c); } };
}
