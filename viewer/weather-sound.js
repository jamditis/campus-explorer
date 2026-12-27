// Rain and thunder, made in the browser (no recordings). They play through the ambient sound's master gain
// (viewer/sound.js), so they are silent until the sound is on and follow its fades and pauses.
const SPEED = 343, ROOF_MS = 500, RAIN_GAIN = 0.22, GLIDE = 0.8; // m/s; how often a walker looks for a roof; UNVERIFIED gains, by ear

export function createWeatherSound(app) {
  const up = new app.THREE.Vector3(0, 1, 0), eye = new app.THREE.Vector3();
  let ctx = null, buf, rain, tone, roll = null, roof = false, askedAt = 0, playing = false;
  function noise() { const n = ctx.createBufferSource(); n.buffer = buf; n.loop = true; n.loopStart = Math.random(); n.loopEnd = 4; return n; }
  function filter(type, hz, q = 0.7) { const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = hz; f.Q.value = q; return f; }
  /** Ready while the ambient sound plays: made once per audio context. */
  function ready() {
    const a = app.sound; if (a?.state !== 'playing' || !a.output) return false;
    if (ctx === a.context) return true;
    ctx = a.context; buf = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate);
    const d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    rain = ctx.createGain(); rain.gain.value = 0; tone = filter('lowpass', 8000);
    const n = noise(); n.connect(filter('highpass', 500)).connect(tone).connect(rain).connect(a.output); n.start();
    return true;
  }
  /** No more of the thunder that is on its way: up to 50 s of it, or as long as the speaker is off, when the audio clock stands still. */
  function hush() { roll?.disconnect(); roll = null; }
  return {
    hush,
    /** `level`: the weather's rainS. Under a roof the walker hears it duller and softer; in a room the walls do that to all that is outside (sound.js). */
    update(level, now) {
      if (!ready()) { hush(); playing = false; return; }
      if (playing && now - askedAt < ROOF_MS) return; askedAt = now;
      roof = level > 0 && app.state.mode === 'walk' && !app.sound.indoors && !!app.world.raycast(eye.copy(app.camera.position), up, 60, { builtOnly: true });
      rain.gain.setTargetAtTime(RAIN_GAIN * level * (roof ? 0.4 : 1), ctx.currentTime, playing ? GLIDE : 0.05); playing = true; // switched on: at once
      tone.frequency.setTargetAtTime(roof ? 700 : 8000, ctx.currentTime, 0.25);
    },
    /** A strike `km` away: heard when its sound gets here, a crack only when near, then the roll. */
    thunder({ km, power }) {
      if (!ready()) return;
      if (!roll) { roll = ctx.createGain(); roll.connect(app.sound.output); }
      const at = ctx.currentTime + km * 1000 / SPEED, level = 0.9 * power / (1 + km / 3), long = Math.min(9, 4 + 0.4 * km);
      const n = noise(), low = filter('lowpass', 900), g = ctx.createGain();
      low.frequency.setValueAtTime(900 / (1 + km / 4), at); low.frequency.exponentialRampToValueAtTime(80, at + long);
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(level, at + 0.04 + 0.05 * km);
      for (let t = 0.7; t < long * 0.7; t += 0.5 + 0.5 * Math.random()) g.gain.setTargetAtTime(level * (0.25 + 0.55 * Math.random()) * (1 - t / long), at + t, 0.25); // it rolls
      g.gain.setTargetAtTime(0, at + long * 0.7, long * 0.12);
      n.connect(low).connect(g).connect(roll); n.start(at); n.stop(at + long * 1.4);
      if (km < 4) {
        const c = noise(), band = filter('bandpass', 1800), h = ctx.createGain();
        h.gain.setValueAtTime(0, at); h.gain.linearRampToValueAtTime(level * 0.8, at + 0.01); h.gain.setTargetAtTime(0, at + 0.05, 0.12);
        c.connect(band).connect(h).connect(roll); c.start(at); c.stop(at + 1);
      }
    },
  };
}
