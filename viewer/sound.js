// Ambient sound, opt-in: real recordings only, but for Screech's call (tools/sound/screech.py) and what cards.js makes in the browser (a card's hum, the chime of a find), mixed from the season, the sun, the
// place and the walls round the visitor (viewer/sound-math.js). This module has the states, the loops and the way out:
//   what sounds outdoors -> `outside` (a low-pass: walls) -> master; what sounds in the room -> `inside` -> the room's own
//   tone and echo (sound-room.js) -> master;
//   master -> `glue` (one compressor: what is loud leaves room, nothing clips) -> the speakers.
// sound-life.js (single calls, trains) and sound-walk.js (the room round the walker, doors) load with the first start.
// States and their changes: docs/STATE-MACHINES.md "Ambient sound". Sources and licences: viewer/sound/CREDITS.md.
import { LAYERS, INDOORS, breath, highwayLevel, HIGHWAYS, layerGains, indoorGains, loopBounds, pondDistance, roadDistance, streetSegments, throughWalls, WATERS } from './sound-math.js';
import { createBed } from './sound-bed.js';
import { createRoomSound } from './sound-room.js';
import { DEPTH } from './sound-levels.js';
import { zonedParts } from './sun.js';
import { dayOf } from './season-math.js';
import { bring, ofRelease } from './fetching.js';

const KEY = 'campus-sound';
const FADE = 0.25;      // seconds, time constant of a master fade in or out
const GLIDE = 0.8;      // seconds, time constant of a layer gain change
const MIX_MS = 250;     // at most this often the layer gains are worked out again
const GROUND_MS = 500;  // and the ground under the camera looked up (fly mode)
const TREES_M = 14;     // trees this near are heard rustling
const IDLE_MS = 12000;   // a loop that nobody hears for this long stops (its sound stays in memory)
const FORGET_MS = 120000; // and after this long its sound goes from memory
const RETRY_MS = 60000; // a loop that did not load is asked for again after this
const GLUE = { threshold: -14, knee: 12, ratio: 4, attack: 0.012, release: 0.35 }; // UNVERIFIED: by meter and ear
const TRIM = 0.65;       // takes back what the compressor adds to quiet sound (its make-up gain)
const GESTURES = ['pointerup', 'keydown', 'touchend'];

/**
 * @returns {{ readonly state: 'off'|'starting'|'playing'|'suspended', readonly on: boolean, toggle(): void,
 *   readout(): object }}
 */
export function createSound(app) {
  const btn = document.getElementById('sound');
  let on = (() => { try { return localStorage.getItem(KEY) === 'on'; } catch { return false; } })();
  /** @type {'off'|'starting'|'playing'|'suspended'} */
  let state = 'off';
  let ctx = null, hall = null, master = null, outside = null, wall = null, inside = null, loading = null, segs = new Float32Array(0);
  let life = null, walk = null; // sound-life.js, sound-walk.js
  const beds = {}, target = Object.fromEntries(LAYERS.map(k => [k, 0])); // beds: name -> { loop, run, quietAt, failedAt }
  let interrupted = false; // the browser suspended the context (a phone call, another app's audio)
  let selfSuspend = false; // the suspend under way is ours
  let filmQuiet = false;   // the film started while the sound was not playing: stay silent until it stops
  const born = 1e4 * Math.random(); // each visit has other swells (`breath`)
  let mixAt = 0, groundAt = 0, height = 30, road = Infinity, timer = 0, ready = false;

  const why = () => document.hidden ? 'tab hidden' : app.batteryLow ? 'low battery' : filmQuiet ? 'film' : interrupted ? 'interrupted' : null;

  function save() { try { localStorage.setItem(KEY, on ? 'on' : 'off'); } catch { /* private mode */ } }

  let told = state; // the last state that `sound` gave
  function render() {
    if (state !== told) { told = state; app.emit('sound', { state }); }
    if (!btn) return;
    btn.setAttribute('aria-pressed', on);
    btn.classList.toggle('active', on);
    btn.title = on ? 'Sound on' : 'Sound off';
  }

  /** A file of viewer/sound/ as an audio buffer. */
  async function decode(name) {
    const opus = new Audio().canPlayType('audio/webm; codecs="opus"') !== '';
    for (const ext of opus ? ['webm', 'm4a'] : ['m4a']) {
      try {
        const res = await fetch(`./viewer/sound/${name}.${ext}`);
        if (!res.ok) throw new Error(`${res.status} ${name}.${ext}`);
        return await ctx.decodeAudioData(await res.arrayBuffer());
      } catch (e) { if (ext === 'm4a') throw e; }
    }
  }

  let table = null; const clips = new Map();
  /** The takes of a single sound: { buf, takes: [[from, seconds], ...] }. A failed one is tried again the next time. */
  async function clip(name) {
    table ??= fetch(ofRelease('./viewer/sound/clips.json')).then(r => { if (!r.ok) throw new Error(`${r.status} clips.json`); return r.json(); }).catch(e => { table = null; throw e; });
    if (!clips.has(name)) clips.set(name, decode(name).catch(e => { clips.delete(name); throw e; }));
    const [takes, buf] = await Promise.all([table, clips.get(name)]);
    return { buf, takes: takes[name] };
  }

  /** A recording that runs on, and the part of it to use. */
  async function loopOf(name) { const buf = await decode(name); return { buf, bounds: loopBounds(buf.getChannelData(0)) }; }
  const running = new Set(); // every bed that plays, to lay out what comes next
  /** The recording `name` running into `out`, silent (sound-bed.js). */
  function runLoop(name, recording, out) {
    const bed = createBed(ctx, recording, out, DEPTH[name]); running.add(bed);
    return { ...bed, stop() { running.delete(bed); bed.stop(); } };
  }
  const extra = new Map(); // the recordings of other modules (the rain, a crowd): name -> { recording, users, idleAt }
  /** The loop `name` for another module, running into `out` and silent until its gain is raised. */
  async function loop(name, out = outside) {
    if (!extra.has(name)) extra.set(name, { users: new Set(), idleAt: performance.now(), recording: loopOf(name).catch(e => { extra.delete(name); throw e; }) });
    const of = extra.get(name), run = runLoop(name, await of.recording, out); of.users.add(run);
    return { ...run, stop() { of.users.delete(run); of.idleAt = performance.now(); run.stop(); } };
  }
  /** Once a second: what comes next in each running loop, and recordings that nobody has used for long go from memory. */
  function tick() {
    if (state === 'playing') for (const bed of running) bed.feed();
    for (const [name, of] of extra) if (!of.users.size && performance.now() - of.idleAt > FORGET_MS) extra.delete(name);
  }

  /** The streets of the place that is shown, for the traffic layer, from the paths of the directions; a failed fetch leaves none and is tried again at the next start. */
  async function loadStreets() {
    const place = app.away; segs = streetSegments(null);
    const graph = await app.route.loadGraph(); if (place === app.away) segs = streetSegments(graph);
  }
  app.on('away', () => { if (loading) loadStreets(); });

  /** The bed `name`, loaded and running, silent. */
  async function open(name) {
    const bed = beds[name] ??= { loop: null, run: null, quietAt: 0, failedAt: -Infinity, coming: null };
    if (!bed.loop) {
      bed.coming ??= loopOf(name).finally(() => { bed.coming = null; });
      bed.loop = await bed.coming;
    }
    if (bed.run) return;
    bed.run = runLoop(name, bed.loop, INDOORS.includes(name) ? inside : outside); bed.quietAt = 0;
  }
  function close(bed) { bed.run.stop(); bed.run = null; }

  /** The loops the mix asks for now, then the parts that need the campus round them. */
  async function load() {
    loadStreets();
    mix(true);
    await Promise.all(LAYERS.filter(k => target[k] > 0.005).map(open));
    ready = true;
    bring(n => Promise.all([(n ? import(`${import.meta.resolve('./sound-life.js')}?${n}`) : import('./sound-life.js')), (n ? import(`${import.meta.resolve('./sound-walk.js')}?${n}`) : import('./sound-walk.js'))])).then(([a, b]) => {
      const bus = { ctx, outside, inside, clip, loop, get playing() { return state === 'playing'; }, get height() { return height; } };
      walk = b.createSoundWalk(app, bus); life = a.createSoundLife(app, bus);
      mix(true);
    }).catch(e => console.warn('sound:', e));
  }

  /** Create the context and start loading. Called inside a user gesture (autoplay rules). */
  async function start() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) { on = false; save(); render(); app.toast('This browser cannot play sound'); return; }
      ctx = new AC();
      master = ctx.createGain(); master.gain.value = 0;
      const glue = ctx.createDynamicsCompressor(), trim = ctx.createGain(); trim.gain.value = TRIM;
      for (const [k, v] of Object.entries(GLUE)) glue[k].value = v;
      master.connect(glue).connect(trim).connect(ctx.destination);
      outside = ctx.createBiquadFilter(); outside.type = 'lowpass'; outside.frequency.value = 20000; outside.Q.value = 0.3;
      wall = ctx.createGain(); outside.connect(wall).connect(master);
      inside = ctx.createGain(); hall = createRoomSound(ctx, inside, master);
      ctx.addEventListener('statechange', onContextState);
    }
    ctx.resume().catch(() => {});
    if (state === 'off') state = 'starting';
    render();
    if (loading && !segs.length) loadStreets();
    loading ??= load();
    try { await loading; } catch (e) {
      console.warn('sound:', e); loading = null;
      on = false; state = 'off'; save(); render(); app.toast('Couldn’t load the sound');
      return;
    }
    if (!on) return;
    clearInterval(timer); timer = setInterval(() => { sync(); mix(); tick(); }, 1000); // mix: the last move inside MIX_MS counts too
    mix(true); sync();
  }

  function fadeTo(v) { master.gain.setTargetAtTime(v, ctx.currentTime, FADE); }

  /** Context suspended after the fade, to save power; nothing if the state changed meanwhile. */
  function quietThenSuspend(still) {
    setTimeout(() => { if (ctx && still() && ctx.state === 'running') { selfSuspend = true; ctx.suspend().finally(() => { selfSuspend = false; }); } }, FADE * 4000);
  }

  /** Move between playing and suspended from the current facts. */
  function sync() {
    if (!ctx || state === 'off' || !on) return;
    if (state === 'starting' && !ready) return;
    if (why()) {
      if (state !== 'suspended') { state = 'suspended'; fadeTo(0); quietThenSuspend(() => state === 'suspended'); }
    } else if (state !== 'playing') {
      state = 'playing';
      ctx.resume().catch(() => {});
      mix(true); fadeTo(1);
    }
    render();
  }

  function stop() {
    clearInterval(timer);
    if (!ctx) { state = 'off'; render(); return; }
    state = 'off'; fadeTo(0); quietThenSuspend(() => state === 'off');
    render();
  }

  function onContextState() {
    if (ctx.state === 'running') interrupted = false;
    else if (!selfSuspend && (state === 'playing' || ctx.state === 'interrupted')) interrupted = true;
    sync();
  }

  /** Work out the layer gains for the camera and the sun, and glide to them. */
  function mix(force = false) {
    if (!ctx) return;
    const now = performance.now();
    if (!force && now - mixAt < MIX_MS) return;
    mixAt = now;
    const c = app.camera.position;
    // height over the ground: orbit looks at a point on the ground, walk stands on it, fly looks it up
    const mode = app.state.mode;
    if (mode === 'orbit') height = c.y - app.controls.target.y;
    else if (mode === 'walk') height = 1.7;
    else if (force || now - groundAt >= GROUND_MS) {
      groundAt = now;
      const y = app.world.groundAt(c.x, c.z, null, { builtOnly: true });
      if (y != null) height = c.y - y;
    }
    road = roadDistance(c.x, c.z, segs);
    const p = zonedParts(app.time?.date ?? new Date()), day = dayOf(p.month, p.day), room = walk?.room(force) ?? null;
    const water = WATERS[app.away], to = at => at ? roadDistance(c.x, c.z, at) : Infinity;
    const elevation = app.sun?.elevation ?? 30, wind = app.weather?.wind?.(now).steady;
    const highway = highwayLevel({ x: c.x, z: c.z, height, segs: HIGHWAYS[app.away ?? 'campus'], elevation, wind });
    Object.assign(target, layerGains({ elevation, highway, height, road, day, pond: pondDistance(c.x, c.z),
      brook: to(water?.brook), fountain: to(water?.fountain), trees: app.treesNear(c.x, c.z, TREES_M).length }));
    const w = app.weather?.state.s; // the weather's share of each layer: all 1 when clear
    if (w) {
      for (const k of ['birds', 'spring', 'winter']) target[k] *= w.birdS;
      for (const k of ['cicadas', 'insects', 'crickets', 'peepers']) target[k] *= w.bugS;
      target.traffic *= w.roadS;
      for (const k of ['leaves', 'dry', 'wind']) target[k] = Math.min(1, target[k] * w.windS);
      for (const k of ['leaves', 'dry', 'wind']) target[k] *= 1 - 0.45 * Math.min(1, w.rainS); // the rain on them is heard instead
    }
    Object.assign(target, indoorGains({ indoors: !!room?.indoors, area: room?.area, seconds: room?.seconds }));
    hall.set(room);
    const glide = force ? 0.05 : GLIDE, behind = throughWalls(room?.muffled ?? 0);
    wall.gain.setTargetAtTime(behind.gain, ctx.currentTime, force ? 0.05 : 0.25);
    outside.frequency.setTargetAtTime(behind.hertz, ctx.currentTime, force ? 0.05 : 0.25);
    for (const k of LAYERS) {
      const bed = beds[k], on = target[k] > 0.005;
      if (bed?.run) {
        bed.run.gain.gain.setTargetAtTime(on ? target[k] * breath(k, born + ctx.currentTime) : 0, ctx.currentTime, glide);
        if (on) bed.quietAt = 0;
        else if (!bed.quietAt) bed.quietAt = now;
        else if (now - bed.quietAt > IDLE_MS) close(bed);
      } else if (bed?.loop && !on && now - bed.quietAt > FORGET_MS) { bed.loop = null;
      } else if (on && ready && !(bed?.coming) && now - (bed?.failedAt ?? -Infinity) > RETRY_MS) {
        open(k).then(() => mix(), e => { beds[k].failedAt = performance.now(); console.warn('sound:', e); });
      }
    }
  }

  function toggle() {
    on = !on; save();
    if (on) start(); else stop();
    render();
  }

  btn?.addEventListener('click', toggle);
  // the saved choice is on, or the browser interrupted the sound: the next gesture (re)starts it
  for (const type of GESTURES) addEventListener(type, e => {
    if (!on || e.target?.closest?.('#sound')) return;
    if (state === 'off') start();
    else if (interrupted || (ctx && ctx.state !== 'running' && state === 'playing')) ctx.resume().catch(() => {});
  }, { passive: true });
  document.addEventListener('visibilitychange', sync);
  app.on('cinema', ({ running }) => { filmQuiet = running && state !== 'playing'; sync(); });
  app.on('camera', () => mix());
  app.on('sun', ({ step }) => { if (!step) mix(true); }); // in the film's time lapse the camera's own mix follows the light
  render();

  return {
    get state() { return state; },
    get on() { return on; },
    toggle,
    /** The audio context and the way in for what sounds outdoors, once started: other modules' sounds (finds.js, weather-sound.js) follow its fades and walls. */
    get context() { return ctx; }, get output() { return outside; },
    /** The way in for what sounds in the room round the walker (rain on its windows). */
    get room() { return inside; },
    /** Recordings for other modules: the takes of a single sound, and a loop that runs. */
    clip, loop,
    /** Whether the walker is in a room, where the walls already dull what is outside (weather-sound.js). */
    get indoors() { return !!walk?.last.indoors; },
    /** Camera height over the ground in metres, as the mix takes it. */
    get height() { return height; },
    get walk() { return walk; }, get life() { return life; },
    /** The numbers behind the mix, for tests and the headless proof. */
    readout() {
      return {
        state, context: ctx?.state ?? null, master: master?.gain.value ?? 0, why: why(), height, road,
        target: { ...target }, gains: Object.fromEntries(LAYERS.map(k => [k, beds[k]?.run?.gain.gain.value ?? 0])),
        wall: { gain: wall?.gain.value ?? 1, hertz: outside?.frequency.value ?? 20000 }, echo: { wet: hall?.wet ?? 0, hertz: hall?.hertz ?? 20000 }, room: walk ? { ...walk.last } : null, calls: life?.heard ?? [],
      };
    },
  };
}
