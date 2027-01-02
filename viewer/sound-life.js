// What is heard now and then, each from its own place: birds in the trees near the visitor and at the ponds, geese
// overhead, an owl at night (which and when: CALLS in sound-math.js), the trains where they run, and Cole Hall's bell at
// each full hour. Loaded by sound.js
// with the first start; everything goes through the way in for outdoor sounds, so walls dull it.
import { LEVELS, bedGain, clipGain, fromAfar } from './sound-levels.js';
import { BELL, callGap, callsNow, blows, engine, loudest, pickCall, pondDistance, PONDS, strokes, TRAIN, trainPhase, wheels } from './sound-math.js';
import { consist, pointAt } from './trains-math.js';
import { zonedParts } from './sun.js';
import { dayOf } from './season-math.js';

const TICK_MS = 250, NEAR = [9, 70], FAR = [45, 140]; // metres to a tree with a caller in it
const CARS = consist(), TRAIN_AIR = 150, ON_TRACK = 2, UNDER_M = 12; // metres: over which the air takes the high tones of a train, its sound over the rails, and how far under a visitor in it its wheels are heard, as the floor dulls them (UNVERIFIED)
const AIR_M = 60; // over so many metres the air and the leaves take half of the high tones

export function createSoundLife(app, bus) {
  const { ctx, clip } = bus, heard = [], rnd = (a, b) => a + (b - a) * Math.random();
  let next = ctx.currentTime + 3, bout = null; // bout: the caller that goes on from its tree, and how often
  const lastTake = new Map(); // name -> the take heard last

  /** Set an audio parameter that older Safari only has as a method of its owner. */
  function place(node, x, y, z, glide = 0) {
    if (!node.positionX) { node.setPosition(x, y, z); return; }
    for (const [k, v] of [['positionX', x], ['positionY', y], ['positionZ', z]]) { if (glide) node[k].setTargetAtTime(v, ctx.currentTime, glide); else node[k].value = v; }
  }
  // ---- what has a place: where it is gives the direction (a panner), how far it is the loudness (sound-levels.js) ----
  const placed = new Set();
  /**
   * The way in for a sound at the place `at` that has `db` dB(A) 10 m from it, followed while it sounds. `gain`: bedGain or
   * clipGain; `air`: its AIR_M; `to`, `seconds`: where it flies meanwhile. `end` takes it out.
   */
  function put(at, db, { gain = clipGain, air = AIR_M, to = null, seconds = 1 } = {}) {
    const g = ctx.createGain(), f = ctx.createBiquadFilter(), p = ctx.createPanner(), t0 = ctx.currentTime;
    p.panningModel = app.world.profile === 'lite' ? 'equalpower' : 'HRTF'; p.rolloffFactor = 0; f.type = 'lowpass';
    g.connect(f).connect(p).connect(bus.outside); place(p, ...at);
    const s = { in: g, at: [...at], db, end() { placed.delete(s); for (const n of [g, f, p]) n.disconnect(); },
      move(to2, glide = 0.25) { s.at = [...to2]; place(p, ...to2, glide); },
      hear(glide = 0.25) {
        const eye = app.camera.position, k = to ? Math.min(1, (ctx.currentTime - t0) / seconds) : 0, w = to ? at.map((v, i) => v + (to[i] - v) * k) : s.at;
        if (to) place(p, ...w, 0.2);
        const d = Math.hypot(w[0] - eye.x, w[1] - eye.y, w[2] - eye.z), v = gain(fromAfar(s.db, d)), hz = 16000 / (1 + d / air);
        if (glide) { g.gain.setTargetAtTime(v, ctx.currentTime, glide); f.frequency.setTargetAtTime(hz, ctx.currentTime, glide); } else { g.gain.value = v; f.frequency.value = hz; }
      } };
    s.hear(0); placed.add(s); return s;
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

  /** One of some takes, never the same one twice in a row. */
  function another(name, takes) {
    let k = Math.floor(Math.random() * takes.length); if (takes.length > 1 && k === lastTake.get(name)) k = (k + 1) % takes.length;
    lastTake.set(name, k); return takes[k];
  }
  async function call(c, at = spot(c.where)) {
    const { buf, takes } = await clip(c.name);
    if (!bus.playing) return;
    const [from, seconds] = another(c.name, takes), { from: a, to } = at, s = put(a, LEVELS[c.name] + rnd(-7, 2), { to, seconds }); // it turns its head, and does not always sing out
    const src = ctx.createBufferSource(); src.buffer = buf; src.playbackRate.value = rnd(0.97, 1.03); src.connect(s.in);
    src.start(ctx.currentTime + 0.05, from, seconds); src.onended = () => { src.disconnect(); s.end(); };
    heard.push({ name: c.name, at: a.map(Math.round) }); if (heard.length > 12) heard.shift();
  }

  function calls() {
    if (ctx.currentTime < next) return;
    const c = app.camera.position, d = zonedParts(app.time?.date ?? new Date()), s = app.weather?.state.s;
    const list = callsNow({ day: dayOf(d.month, d.day), elevation: app.sun?.elevation ?? 30, height: bus.height, pond: pondDistance(c.x, c.z), falling: Math.min(1, (s?.rain ?? 0) + (s?.snow ?? 0)), indoors: !!app.sound.indoors });
    const again = bout && list.find(k => k.name === bout.name); // a bird sings on from its tree for a while
    const one = again ?? pickCall(list, Math.random()), at = again ? bout.at : one && spot(one.where);
    if (!again) bout = one?.bout ? { name: one.name, at, left: Math.floor(rnd(0, one.bout + 1)) } : null; else bout.left--;
    if (!bout?.left) bout = null;
    next = ctx.currentTime + (!list.length ? 5 : bout ? rnd(4, 11) : callGap(list, Math.random()));
    if (one) call(one, at).catch(e => console.warn('sound:', e));
  }

  // ---- the trains: the wheels where the train is nearest, the locomotive and the bell where they are; the horn, the brakes and the air each once, as the train comes to that part of its stop ----
  const seen = new Map(); // route and train (both places have a train 6215) -> { speed, pull, phase, part, t } at the last look; part: how many phases it has been through
  const runs = { train: null, engine: null, trainbell: null }; // what goes on, each with the train that is loudest in it
  let braked = false; // the brakes of the visitor's own train have been heard
  function trains() {
    const c = app.camera.position, all = app.trains?.now ?? [], now = ctx.currentTime, own = app.ownTrain;
    if (own) { // the visitor rides in a train that is nowhere on the map (ride-film.js): its wheels under the floor, its brakes at the end
      const at = [c.x, c.y - UNDER_M, c.z], stops = own.brakes && !braked; braked = own.brakes; seen.clear();
      goOn('train', own.brakes ? null : { at, db: wheels(20), rate: 1.05 }); goOn('engine', null); goOn('trainbell', null);
      if (stops) once('trainbrake', ([squeal]) => [squeal], at, at, () => true);
      return;
    }
    const key = t => `${t.route} ${t.train}`;
    for (const k of seen.keys()) if (!all.some(t => key(t) === k)) seen.delete(k); // the next ride brings the same train in again
    const near = all.map(t => {
      const route = app.trains.tracks.routes[t.route], on = s => { const p = pointAt(route, s, []); p[1] += ON_TRACK; return p; }, far = p => Math.hypot(p[0] - c.x, p[1] - c.y, p[2] - c.z);
      const me = key(t), was = seen.get(me), stop = t.run.stops.find(p => p.s > t.s), phase = trainPhase(stop ? stop.s - t.s : Infinity, t.at !== null), part = was ? was.part + (was.phase !== phase) : 0;
      const gains = was && now > was.t ? Math.min(1, Math.max(0, (t.speed - was.speed) / (now - was.t) / 0.4)) : 0, pull = was ? was.pull + 0.3 * (gains - was.pull) : 0;
      if (was && was.phase !== phase) for (const name in runs) if (runs[name]?.failed) { runs[name].s.end(); runs[name] = null; } // what did not load is asked for again when a train goes on to its next part
      seen.set(me, { speed: t.speed, pull, phase, part, t: now });
      const side = CARS.cars.map(k => on(t.s + route.away * k.at)).reduce((a, b) => far(b) < far(a) ? b : a), loco = on(t.s + route.away * CARS.cars[0].at), head = on(t.s + CARS.length / 2);
      if (was && was.phase !== phase && far(side) < TRAIN.m) {
        const still = () => seen.get(me)?.part <= part + (phase === 'comes'), ahead = s => pointAt(route, s + t.speed * 2, []);
        if (phase === 'comes' && blows(t.train, stop.name)) once('trainhorn', takes => takes, head, ahead(t.s + CARS.length / 2), still);
        if (phase === 'brakes') once('trainbrake', ([squeal]) => [squeal], side, side, still);
        if (phase === 'stands') once('trainbrake', ([, ...air]) => air, side, side, still);
        if (was.phase === 'stands') once('trainbrake', ([, ...air]) => air, side, side, () => still() && seen.get(me).speed < 3);
      }
      return { train: { at: side, db: wheels(t.speed), rate: 0.75 + 0.3 * Math.min(1, t.speed / 20) }, engine: { at: loco, db: engine(pull), rate: 0.95 + 0.08 * pull }, trainbell: { at: head, db: phase === 'slows' || phase === 'brakes' ? LEVELS.trainbell : null, rate: 1 } };
    });
    for (const name in runs) goOn(name, loudest(near.map(t => ({ ...t[name], d: Math.hypot(t[name].at[0] - c.x, t[name].at[1] - c.y, t[name].at[2] - c.z) }))));
  }
  /** Keep the sound `name` going with the train that is loudest in it, `best` ({ at, db, rate }), or let it end. */
  function goOn(name, best) {
    let mine = runs[name];
    if (best && !mine) {
      mine = runs[name] = { s: put(best.at, best.db, { gain: bedGain, air: TRAIN_AIR }), run: null };
      (name === 'trainbell' ? round(name, mine.s.in) : bus.loop(name, mine.s.in)).then(run => { if (runs[name] !== mine) { run.stop(); return; } mine.run = run; run.gain.gain.setTargetAtTime(1, ctx.currentTime, 0.4); }, e => { mine.failed = true; console.warn('sound:', e); });
    }
    if (!mine) return;
    if (best) { mine.s.db = best.db; mine.s.move(best.at); mine.run?.rate(best.rate); return; }
    const { run, s } = mine; runs[name] = null; run?.gain.gain.setTargetAtTime(0, ctx.currentTime, 0.4); setTimeout(() => { run?.stop(); s.end(); }, 2500);
  }
  /** A clip that goes round, as `bus.loop` gives a bed: a bell. */
  async function round(name, out) {
    const { buf, takes: [[from, seconds]] } = await clip(name), src = ctx.createBufferSource(), gain = ctx.createGain();
    gain.gain.value = 0; src.buffer = buf; src.loop = true; src.loopStart = from; src.loopEnd = from + seconds; src.connect(gain).connect(out); src.start(0, from);
    return { gain, rate() {}, stop() { src.stop(); src.disconnect(); gain.disconnect(); } };
  }
  /** One of the takes that `of` picks, at a train that goes `to` meanwhile. Nothing when the moment is over (`still`) before the recording is there. */
  async function once(name, of, at, to, still) {
    try {
      const { buf, takes } = await clip(name); if (!bus.playing || !still()) return;
      const [from, seconds] = another(name, of(takes)), src = ctx.createBufferSource(), s = put(at, LEVELS[name], { air: TRAIN_AIR, to, seconds: 2 });
      src.buffer = buf; src.connect(s.in); src.start(0, from, seconds); src.onended = () => { src.disconnect(); s.end(); };
      heard.push({ name, at: at.map(Math.round) }); if (heard.length > 12) heard.shift();
    } catch (e) { console.warn('sound:', e); }
  }

  // ---- the bell of Cole Hall: at each full hour while the campus goes by the clock; a chosen time stands still ----
  let looked = Date.now();
  function bell() {
    const since = looked, due = () => app.time?.live && !app.away ? strokes(since, Date.now()) : 0, n = due(); looked = Date.now();
    if (n) strike(n, due).catch(e => console.warn('sound:', e));
  }
  /** `due`: asked again when the recording is there, which a slow line can make late. */
  async function strike(n, due = () => true) {
    const { buf, takes: [[from, seconds]] } = await clip('bell'); if (!bus.playing || !due()) return;
    const s = put(BELL.at, LEVELS.bell, { air: 150 }), t = ctx.currentTime + 0.05;
    for (let i = 0; i < n; i++) {
      const src = ctx.createBufferSource(); src.buffer = buf; src.connect(s.in); src.start(t + i * BELL.every, from, seconds);
      src.onended = () => { src.disconnect(); if (i === n - 1) s.end(); };
    }
    heard.push({ name: 'bell', at: BELL.at.map(Math.round), strokes: n });
  }

  const tick = () => { if (!bus.playing) return; listen(); calls(); trains(); bell(); for (const s of placed) s.hear(); };
  app.on('camera', () => { if (bus.playing) listen(); });
  setInterval(tick, TICK_MS);
  return { heard, strike, call: name => { const c = callsNow({ day: 172, elevation: 20, height: 2 }).find(k => k.name === name); return c && call(c); } };
}
