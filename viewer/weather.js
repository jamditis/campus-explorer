// The weather over the campus: which one, how far a change has come, what the ground keeps of it, and when to draw.
// The numbers are in weather-math.js, the look in look.js (setWeather), what falls in precip.js and its sound in
// weather-sound.js, both loaded with the first weather that needs them. Clear until someone sets it, and clear costs
// nothing: the visitor, a link, a film, or the actual weather in Montclair (weather-now.js).
import { STATES, NAMES, GROUND, WIND, downwind, veer, windAt, stateAt, between, stepGround, bareOf, coverOf, layerOf, FOG_Y, bowOf, drawRate, closedSheet, storm, smooth } from './weather-math.js';

const SHED_S = 4; // the shortest time for all leaves to come down, s
const SLOW_S = 4, SLOW_FPS = 8; // most draws of 4 s later than an eighth of a second: the falling is left out, the rest stays
const REST_MS = 500; // an eye that climbs through the fog rests after this long

/**
 * @param app the shared app object; `trees` (trees.js) and `sky` (viewer/sky.js) follow the snow and the cloud.
 * `names`: the weathers the bar offers. `precip`, `sound`: loaders, so node --test can put stand-ins in; they get
 * how often they failed, because a browser may remember a module that did not load for as long as the page lives.
 */
export function createWeather(app, { trees = null, sky = null, names = NAMES, precip = failed => import(failed ? `${import.meta.resolve('./precip.js')}?${failed}` : './precip.js'), sound = failed => import(failed ? `${import.meta.resolve('./weather-sound.js')}?${failed}` : './weather-sound.js') } = {}) {
  app.look.sightBy?.((from, dir, far) => { const hit = app.world.raycast(from, dir, far, { builtOnly: true }); return !!hit && Math.abs(hit.normal.y) < 0.7 && !/^prop_/.test(hit.object.name); }); // wet ground mirrors no lamp that stands behind a house; a pole hides none, nor does the ground (a lamp's kind has one height, so the spot can lie under it)
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), lite = () => app.world.profile === 'lite';
  const s = { ...STATES.clear }, g = { wet: 0, white: 0, lie: 0, air: 0 }; // the sky now; the ground now (weather-math.js stepGround)
  let name = 'clear', amount = 1, by = null, from = STATES.clear, to = STATES.clear, k = 1, seconds = 6, rate = 1;
  let front = 1, sheet = sheetOf(STATES.clear), strikes = null, since = 0;
  let bearing = WIND, veers = [WIND, WIND]; // the bearing the wind comes from, and the ones a change goes from and to
  let twigs = null, twigsAsked = false, bare = 0; // the trees without leaves, once there are any; how far the trees have shed
  let held = null, own = null; // seconds: the clock of a still (hold), or of a film made frame by frame (step)
  let drops = null, noise = null, dropsAsked = false, noiseAsked = false, failed = 0, mute = 0;
  let drawAt = 0, lit = false, drawn = 0, late = 0, drawnAt = 0, fallAt = 0, frameAt = 0, tooSlow = false, storms = 0, restAt = 0;
  const eye = { x: 0, y: 0, z: 0 }; // where the camera was when the numbers were last handed over
  const run = { clock: 0, phase: 0, cloud: [0, 0], way: downwind(WIND), rain: [0, 0, 0], snow: [0, 0, 0] }; // how far things have moved: seconds and metres; `way`: the air goes this way (x, z)
  const air = { at: 0, gone: 0 }; // the flags' clock, and the metres of wind that have gone by
  // what look.js, precip.js and sound.js read; one object for the page's life
  const live = { s, cover: 0, front: 1, wet: 0, white: 0, bare: 0, layer: null, bolt: null, flash: 0, bow: 0, tint: [1, 1, 1], zen: [0, 0, 0], hor: [0, 0, 0], tex: 0, drift: [0, 0], way: run.way };
  function sheetOf({ zr, zg, zb, hr, hg, hb, tex }) { return { zr, zg, zb, hr, hg, hb, tex }; }
  const leaving = () => (front < 0 ? g.air : 0); // rain's last clouds, going east

  /**
   * Change the weather over `seconds`; 0 cuts to it, ground and all (a link, a film's cut). `after`, with 0: as if that
   * weather had stopped this moment, so set('clear', { seconds: 0, after: 'rain' }) is a wet campus under a bow.
   * `amount`: light rain or snow under 1, heavy over it (stateAt). `wind`: the one a report gives, { speed, gust, from }
   * in m/s and degrees, in place of that weather's own. `by` names the module that asked. Emits 'weather'
   * { name, by }. False for a name it does not know.
   */
  function set(next, { seconds: t = 6, by: who = null, after = null, amount: much = 1, wind = null } = {}) {
    if (!Object.hasOwn(STATES, next)) return false;
    const goal = wind ? { ...stateAt(next, much), blow: wind.speed, puff: wind.gust } : stateAt(next, much), aim = wind?.from ?? WIND;
    const same = next === name && much === amount && !after && goal.blow === to.blow && goal.puff === to.puff && aim === veers[1]; by = who; amount = much;
    if (!same || !(t > 0)) {
      const left = Math.max(s.cover, 0.45 * leaving()); // the cloud drawn now, so that nothing jumps
      from = left > 0 ? { ...s, ...sheet, cover: left } : { ...s }; to = goal; name = next; veers = [bearing, aim];
      // it comes from the west and leaves to the east; a sheet that is half way over goes back the way it came
      if (to.cover < from.cover) { if (live.cover > 0.98 || live.cover < 0.02) front = -1; } else if (to.cover > from.cover && left < 0.02) front = 1;
      seconds = calm.matches ? 0 : Math.max(0, t || 0); rate = seconds ? 6 / Math.max(seconds, 2) : 1; k = seconds ? 0 : 1;
      if (to.bolts && (!strikes || !seconds)) { strikes = storm(seconds ? ++storms : 1); since = 0; } // the first strike 5 s in, the same in every visit; a cut always starts the same storm
      tooSlow = false; fallAt = 0; // a new weather is a new try for a slow GPU
      const was = STATES[after] ?? STATES.clear;
      if (trees && (to.white || (!seconds && was.white))) loadTwigs();
      if (!seconds) {
        between(from, to, 1, s); turn(1);
        Object.assign(g, { wet: Math.max(to.wet, was.wet), white: Math.max(to.white, was.white), lie: GROUND.lie, air: Math.max(to.rain, was.rain) > 0 ? 1 : 0 });
        if (was.cover) { front = -1; sheet = sheetOf(was); }
        noise?.hush(); bare = shed();
      }
      push(!seconds); app.invalidate();
    }
    if (to.rain || to.snow) loadDrops(); // out here, so that pressing it again tries again
    if (to.rain) loadNoise();
    app.emit('weather', { name, by }); return true;
  }
  /** The wind goes round to its new bearing, and what it carries with it. */
  function turn(share) { bearing = veer(...veers, share); const [x, z] = downwind(bearing); run.way[0] = x; run.way[1] = z; }
  function loadDrops() {
    if (dropsAsked) return; dropsAsked = true;
    precip(failed).then(m => m.createPrecip(app)).then(p => { drops = p; push(false); app.invalidate(); }, e => { dropsAsked = false; failed++; console.warn('weather:', e); app.toast?.('Rain and snow did not load'); });
  }
  function loadNoise() {
    if (noiseAsked) return; noiseAsked = true;
    sound(mute).then(m => { noise = m.createWeatherSound(app); }, e => { noiseAsked = false; mute++; console.warn('weather:', e); });
  }
  /** Ask for the trees without leaves (trees.js bareTrees); until they are in, the leaves stay on. */
  function loadTwigs() {
    if (twigs) twigs.warm(); // the quality may have changed since
    if (twigsAsked) return; twigsAsked = true;
    trees.bareTrees().then(w => { twigs = w; if (held !== null || calm.matches) bare = shed(); push(false); app.invalidate(); }, e => { twigsAsked = false; console.warn('weather:', e); });
  }
  const shed = () => (twigs ? bareOf(g.white) : 0); // the share of the leaves the snow on the ground asks for
  /** Stop the weather's clock at `t` seconds, for stills: nothing asks to be drawn. null lets it run. */
  function hold(t = null) { held = t; own = null; if (t !== null) bare = shed(); push(false); app.invalidate(); }
  const stopped = () => held !== null || own !== null;
  /** For the film: the weather as it is now, with a change under way and what the ground keeps, as a function that puts it back. */
  function keep() {
    const was = { name, amount, by, from, to, veers, bearing, k, seconds, rate, front, sheet, s: { ...s }, g: { ...g } };
    return () => {
      ({ name, amount, by, from, to, veers, bearing, k, seconds, rate, front, sheet } = was); Object.assign(s, was.s); Object.assign(g, was.g); Object.assign(run.way, downwind(bearing));
      if (to.bolts && !strikes) { strikes = storm(++storms); since = 0; }
      push(true); app.invalidate(); app.emit('weather', { name, by });
    };
  }

  const falling = () => !calm.matches && !app.batteryLow && (stopped() || !tooSlow) && s.rain + s.snow > 0.01;
  /** Work the state out and hand it over: numbers into uniforms, nothing is drawn. `settled`: a change has just ended. */
  function push(settled) {
    if (s.cover > 0) sheet = sheetOf(s); // once it has gone, its last clouds keep its colours
    const { x, y, z } = app.camera.position; Object.assign(eye, { x, y, z });
    const el = app.sun?.elevation ?? 40, warm = (1 - smooth(1, 14, el)) * s.sun; // a low sun lights the leaving clouds
    const far = held === null ? run.cloud : run.way.map(v => v * held * s.drift), flash = strikes && s.bolts > 0.5 && !calm.matches ? strikes.at(held ?? since) : null;
    Object.assign(live, {
      cover: coverOf(s, leaving(), eye.y - app.land + FOG_Y), front, wet: g.wet, white: g.white, bare, layer: layerOf(s, g.air, app.land), bow: bowOf(s, g.air, el),
      tint: [1 + 0.7 * warm, 1 + 0.2 * warm, 1 - 0.05 * warm], zen: [sheet.zr, sheet.zg, sheet.zb], hor: [sheet.hr, sheet.hg, sheet.hb], tex: sheet.tex,
      drift: [...far], flash: flash?.light ?? 0, bolt: flash?.strike ?? null,
    });
    trees?.setBare(bare, to.white > 0);
    app.look.setWeather(live, settled); sky?.setVeil(live.cover);
    drops?.update(live, falling() ? 1 : 0, held === null ? run : { clock: held });
  }

  /**
   * The wind at `now` (ms), for the flags (flags.js blow): m/s, the way it goes, and how much air has gone by; `steady`: without the gusts. After a jump of the
   * clock, or while it is held for a still, as if it had always blown so: a film or a still made twice is the same.
   */
  function wind(now) {
    const t = held ?? own ?? now / 1000, { speed, turn: by } = windAt(t, s.blow, s.puff), dt = t - air.at; air.at = t;
    air.gone = held !== null || dt < 0 || dt > 1 ? t * s.blow : air.gone + dt * speed;
    return { speed, way: downwind(bearing + by), gone: air.gone, steady: { speed: s.blow, way: [...run.way] } };
  }

  /** Everything on by `dt` seconds: the change, the ground, the clouds, what falls, the storm. What moved, or null on a clear, dry day. */
  function advance(dt) {
    run.phase += dt * (s.gust - 1);
    const changing = k < 1, wet = g.wet, white = g.white, air = g.air, falls = falling(), clouds = s.drift > 0 && !calm.matches;
    if (changing) { k = Math.min(1, k + dt / seconds); between(from, to, k, s); turn(smooth(0, 1, k)); }
    if (g.wet || g.white || g.air || s.wet || s.white) stepGround(g, s, dt, rate);
    const was = bare, most = dt / SHED_S; bare = Math.max(was - most, Math.min(was + most, shed())); // no faster than that when the trees come late
    const ground = g.wet !== wet || g.white !== white || g.air !== air || bare !== was;
    if (!changing && !falls && !clouds && !ground) return null;
    run.clock += dt; run.cloud.forEach((v, i) => { run.cloud[i] = v + run.way[i] * s.drift * dt; });
    if (strikes) {
      if (!s.bolts && !to.bolts) strikes = null;
      else { if (!calm.matches) for (const b of strikes.between(since, since + dt)) noise?.thunder(b); since += dt; }
    }
    drops?.advance(run, s, dt);
    return { changing, falls, clouds, ground };
  }
  /**
   * Films made frame by frame (tools/teaser): the wall clock stops and everything moves on by `times` steps of `dt`
   * seconds, the change from one weather to the next included. hold(null) gives the clock back.
   */
  function step(dt, times = 1) {
    held = null; own ??= 0;
    for (let i = 0; i < times; i++) { own += dt; advance(dt); }
    push(true); app.invalidate();
  }

  let hiddenAt = -Infinity;
  app.on('frame', ({ dt, time }) => {
    const at = app.camera.position;
    if (stopped()) { if (held !== null && Math.abs(at.x - eye.x) + Math.abs(at.y - eye.y) + Math.abs(at.z - eye.z) > 0.01) push(true); return; } // a still's weather is that of its own pose
    const m = advance(dt), climbs = s.fog > 0 && Math.abs(at.y - eye.y) > 0.5; // fog closes over an eye that sinks into it
    // half a second after the ground has dried or the eye stands still in the fog, the sky light is baked for the last time
    if (climbs || m?.changing || m?.ground) restAt = time + REST_MS;
    const rests = restAt > 0 && time >= restAt; if (rests) restAt = 0;
    noise?.update(s.rainS, time);
    if (!m && !climbs && !rests) return; // a clear, dry day costs nothing
    const { changing, falls, clouds, ground } = m ?? {};
    // nobody sees the clouds go by under the loading cover
    if (app.covered && !changing && !climbs && !rests && time - hiddenAt < 500) { frameAt = time; return; } hiddenAt = time;
    push((changing && k === 1) || rests); if (rests) app.invalidate();
    const fps = changing ? (lite() ? 15 : 30) : drawRate({ falls, clouds, sheet: closedSheet(s), ground, pulses: app.look.pulses, rests: app.rests(), lite: lite(), owner: app.view.owner });
    // the frame a resting view is left with is never one lit by a flash
    if ((fps ? time - drawAt >= 1000 / fps - 2 : lit && !live.flash) && app.redraw()) { drawAt = time; lit = live.flash > 0; }
    // by the clock, since `dt` stops at a tenth of a second (app.js), and draw by draw: one long pause is one late draw
    if (falls && fps >= 15 && app.state.complete && !app.covered && time - frameAt < 3000) {
      if (!fallAt) { fallAt = time; drawn = late = 0; }
      else if (time - fallAt >= SLOW_S * 1000) { if (late * 2 > drawn) tooSlow = true; fallAt = time; drawn = late = 0; }
    } else fallAt = 0;
    frameAt = time;
  });
  app.on('drawn', () => { drawn++; if (frameAt - drawnAt > 1000 / SLOW_FPS) late++; drawnAt = frameAt; });
  for (const e of ['tile', 'level', 'tile:gone', 'scene:complete']) app.on(e, () => app.look.mapChanged()); // after it joined the scene
  app.on('quality', () => { tooSlow = false; fallAt = 0; });
  calm.addEventListener?.('change', () => { push(true); app.invalidate(); }); // the falling goes, or comes back, at once
  for (const e of ['sun', 'away']) app.on(e, () => { if (name !== 'clear' || g.wet || g.white || g.air) push(false); }); // away: the fog lies on the land of the place shown

  return {
    names, state: live, set, hold, step, keep, wind,
    get name() { return name; }, get amount() { return amount; }, get by() { return by; }, get changing() { return k < 1; },
    get stopped() { return stopped(); }, // hold or step: the wall clock moves nothing
    sway: now => held ?? (own ?? now / 1000) + run.phase, // the trees' clock (s) at `now` (ms): gusts run it faster (app.js)
    clock: now => (held !== null ? null : own ?? now / 1000), // seconds for what moves by itself (beacons.js); null while the clock is held for a still
    get ready() { return (!(to.rain || to.snow) || !!drops) && (!(to.white || g.white) || !trees || (!!twigs && !twigs.busy)); }, // false while what falls is still loading, or the trees growing
  };
}
