// Rain and thunder, from recordings (viewer/sound/CREDITS.md). They play through the ambient sound's way out
// (viewer/sound.js), so they are silent until the sound is on and follow its fades and pauses.
const SPEED = 343, ROOF_MS = 500, RAIN_GAIN = 0.55, GLIDE = 0.8; // m/s; how often a walker looks for a roof; UNVERIFIED gains: a near strike stands well over the rain
const RETRY_MS = 60000; // a recording that did not load is asked for again after this
const STRIKES = [[2.5, 'thunder'], [7, 'roll'], [Infinity, 'rumble']]; // up to so many kilometres away: which recording

export function createWeatherSound(app) {
  const up = new app.THREE.Vector3(0, 1, 0), eye = new app.THREE.Vector3();
  let ctx = null, rain, tone, roll = null, roof = false, askedAt = 0, playing = false, bed = null, bedAt = -Infinity;
  const lowpass = hz => { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = hz; return f; };
  /** Ready while the ambient sound plays: made once per audio context. */
  function ready() {
    const a = app.sound; if (a?.state !== 'playing' || !a.output) return false;
    if (ctx === a.context) return true;
    ctx = a.context; bed = null; bedAt = -Infinity;
    rain = ctx.createGain(); rain.gain.value = 0; tone = lowpass(16000); rain.connect(tone).connect(a.output);
    return true;
  }
  /** The recorded rain, running into `rain`: loaded with the first drops. */
  function pour(now) {
    if (bed || now - bedAt < RETRY_MS) return; bedAt = now;
    bed = app.sound.loop('rain', rain).then(r => { r.gain.gain.value = 1; }, e => { bed = null; console.warn('sound:', e); });
  }
  /** No more of the thunder that is on its way: up to 50 s of it, or as long as the speaker is off, when the audio clock stands still. */
  function hush() { roll?.disconnect(); roll = null; }
  return {
    hush,
    /** `level`: the weather's rainS. Under a roof the walker hears it duller and softer; in a room the walls do that to all that is outside (sound.js). */
    update(level, now) {
      if (!ready()) { hush(); playing = false; return; }
      if (level > 0) pour(now);
      if (playing && now - askedAt < ROOF_MS) return; askedAt = now;
      roof = level > 0 && app.state.mode === 'walk' && !app.sound.indoors && !!app.world.raycast(eye.copy(app.camera.position), up, 60, { builtOnly: true });
      rain.gain.setTargetAtTime(RAIN_GAIN * level * (roof ? 0.4 : 1), ctx.currentTime, playing ? GLIDE : 0.05); playing = true; // switched on: at once
      tone.frequency.setTargetAtTime(roof ? 700 : 16000, ctx.currentTime, 0.25);
    },
    /** A strike `km` away, heard when its sound gets here: a near one with its crack, one farther off as a roll, a far one as a rumble. */
    async thunder({ km, power }) {
      if (!ready()) return;
      if (!roll) { roll = ctx.createGain(); roll.connect(app.sound.output); }
      const mine = roll, at = ctx.currentTime + km * 1000 / SPEED;
      try {
        const { buf, takes } = await app.sound.clip(STRIKES.find(([to]) => km < to)[1]);
        if (roll !== mine) return; // taken back while it loaded
        const [from, seconds] = takes[Math.floor(Math.random() * takes.length)], src = ctx.createBufferSource(), air = lowpass(9000 / (1 + km / 2)), g = ctx.createGain();
        src.buffer = buf; g.gain.value = 1.7 * power / (1 + km / 6); // the air takes the high tones first
        src.connect(air).connect(g).connect(mine); src.start(Math.max(at, ctx.currentTime), from, seconds);
        src.onended = () => { for (const n of [src, air, g]) n.disconnect(); };
      } catch (e) { console.warn('sound:', e); }
    },
  };
}
