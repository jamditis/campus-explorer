// Ambient sound: opt-in looped field recordings (birds by day, insects after dark, traffic near streets, wind),
// mixed by gain from the sun, the camera's height and its distance to the nearest street (viewer/sound-math.js).
// States and their changes: docs/STATE-MACHINES.md "Ambient sound". Sources and licences: viewer/sound/CREDITS.md.
import { LAYERS, joinSeam, layerGains, loopBounds, roadDistance, streetSegments } from './sound-math.js';

const KEY = 'campus-sound';
const FADE = 0.25;      // seconds, time constant of a master fade in or out
const GLIDE = 0.8;      // seconds, time constant of a layer gain change
const MIX_MS = 250;     // at most this often the layer gains are worked out again
const GROUND_MS = 500;  // and the ground under the camera looked up (fly mode)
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
  let ctx = null, master = null, loading = null, segs = new Float32Array(0);
  const layerGain = {}, target = Object.fromEntries(LAYERS.map(k => [k, 0]));
  let interrupted = false; // the browser suspended the context (a phone call, another app's audio)
  let selfSuspend = false; // the suspend under way is ours
  let filmQuiet = false;   // the film started while the sound was not playing: stay silent until it stops
  let mixAt = 0, groundAt = 0, height = 30, road = Infinity, timer = 0;

  const why = () => document.hidden ? 'tab hidden' : app.batteryLow ? 'low battery' : filmQuiet ? 'film' : interrupted ? 'interrupted' : null;

  function save() { try { localStorage.setItem(KEY, on ? 'on' : 'off'); } catch { /* private mode */ } }

  function render() {
    if (!btn) return;
    btn.setAttribute('aria-pressed', on);
    btn.classList.toggle('active', on);
    btn.title = !on ? 'Sound off. Turn on ambient sound'
      : state === 'off' ? 'Sound on: starts at your next tap or key'
        : state === 'starting' ? 'Sound starting'
          : state === 'suspended' ? `Sound paused (${why() ?? 'paused'})` : 'Sound on. Turn off ambient sound';
  }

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

  /** The street network for the traffic layer; a failed fetch leaves none and is tried again at the next start. */
  async function loadStreets() {
    try { segs = streetSegments(await (await fetch('./viewer/paths.json')).json()); } catch { /* tried again at the next start */ }
  }

  async function load() {
    loadStreets();
    const buffers = await Promise.all(LAYERS.map(decode));
    LAYERS.forEach((name, i) => {
      const buf = buffers[i], bounds = loopBounds(buf.getChannelData(0)), { start, end } = bounds;
      for (let ch = 0; ch < buf.numberOfChannels; ch++) joinSeam(buf.getChannelData(ch), bounds);
      const src = ctx.createBufferSource(), g = ctx.createGain();
      src.buffer = buf; src.loop = true;
      src.loopStart = start / buf.sampleRate; src.loopEnd = end / buf.sampleRate;
      g.gain.value = 0;
      src.connect(g).connect(master);
      src.start(0, src.loopStart);
      layerGain[name] = g;
    });
  }

  /** Create the context and start loading. Called inside a user gesture (autoplay rules). */
  async function start() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) { on = false; save(); render(); app.toast('This browser cannot play sound'); return; }
      ctx = new AC();
      master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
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
    clearInterval(timer); timer = setInterval(() => { sync(); mix(); }, 1000); // mix: the last move inside MIX_MS counts too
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
    if (state === 'starting' && !Object.keys(layerGain).length) return;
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
    if (!ctx || !Object.keys(layerGain).length) return;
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
    Object.assign(target, layerGains({ elevation: app.sun?.elevation ?? 30, height, road }));
    const w = app.weather?.state.s; // the weather's share of each layer: all 1 when clear
    if (w) { target.birds *= w.birdS; target.insects *= w.bugS; target.traffic *= w.roadS; target.wind = Math.min(1, target.wind * w.windS); }
    for (const k of LAYERS) layerGain[k].gain.setTargetAtTime(target[k], ctx.currentTime, force ? 0.05 : GLIDE);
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
    /** The audio context and the master gain, once started: other modules' sounds (finds.js) follow its fades. */
    get context() { return ctx; }, get output() { return master; },
    /** The numbers behind the mix, for tests and the headless proof. */
    readout() {
      return {
        state, context: ctx?.state ?? null, master: master?.gain.value ?? 0, why: why(), height, road,
        target: { ...target }, gains: Object.fromEntries(LAYERS.map(k => [k, layerGain[k]?.gain.value ?? 0])),
      };
    },
  };
}
