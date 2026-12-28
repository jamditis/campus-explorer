// Rain and thunder, from recordings (viewer/sound/CREDITS.md). They play through the ambient sound's way out
// (viewer/sound.js), so they are silent until the sound is on and follow its fades and pauses.
import { rainMix, waver } from './sound-math.js';
import { clipGain, strikeLevel } from './sound-levels.js';

const SPEED = 343, ROOF_MS = 500, GLIDE = 1.5; // m/s; how often a walker looks for a roof; seconds
const TREE_M = 7; // a tree this near stands over the visitor: its leaves drip
const RETRY_MS = 60000; // a recording that did not load is asked for again after this
const IDLE_MS = 12000;  // one that nobody has heard for this long stops
const STRIKES = [[2.5, 'thunder'], [7, 'roll'], [Infinity, 'rumble']]; // up to so many kilometres away: which recording

export function createWeatherSound(app) {
  const up = new app.THREE.Vector3(0, 1, 0), eye = new app.THREE.Vector3();
  const born = 1e4 * Math.random(); // each visit has other swells
  let ctx = null, tone, roll = null, askedAt = 0, playing = false, beds = {};
  const lowpass = hz => { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = hz; return f; };
  /** Ready while the ambient sound plays: made once per audio context. */
  function ready() {
    const a = app.sound; if (a?.state !== 'playing' || !a.output) return false;
    if (ctx === a.context) return true;
    ctx = a.context; beds = {}; tone = lowpass(16000); tone.connect(a.output);
    return true;
  }
  /** One of the recordings of rain as loud as `gain`: loaded when it is first heard, stopped when it is over. */
  function pour(name, gain, now, glide) {
    const bed = beds[name] ??= { out: null, run: null, asked: false, at: -Infinity, quietAt: 0 };
    if (!bed.out) { if (gain < 0.01) return; bed.out = ctx.createGain(); bed.out.gain.value = 0; bed.out.connect(name === 'pane' ? app.sound.room : tone); }
    if (gain >= 0.01 && !bed.asked && now - bed.at >= RETRY_MS) {
      bed.asked = true; bed.at = now;
      app.sound.loop(name, bed.out).then(r => { bed.run = r; r.gain.gain.value = 1; }, e => { bed.asked = false; console.warn('sound:', e); });
    }
    bed.out.gain.setTargetAtTime(gain, ctx.currentTime, glide);
    if (gain >= 0.01) bed.quietAt = now;
    else if (bed.run && now - bed.quietAt > IDLE_MS) { bed.run.stop(); Object.assign(bed, { run: null, asked: false, at: -Infinity }); }
  }
  /** No more of the thunder that is on its way: up to 50 s of it, or as long as the speaker is off, when the audio clock stands still. */
  function hush() { roll?.disconnect(); roll = null; }
  return {
    hush,
    /**
     * `level`: the weather's rainS. The rain swells and falls on its own (`rainMix`). Under a roof the walker hears it
     * duller and softer; in a room the walls do that to all that is outside (sound.js).
     */
    update(level, now) {
      if (!ready()) { hush(); playing = false; return; }
      if (playing && now - askedAt < ROOF_MS) return; askedAt = now;
      const p = app.camera.position, t = born + ctx.currentTime, wet = level > 0;
      const roof = wet && app.state.mode === 'walk' && !app.sound.indoors && !!app.world.raycast(eye.copy(p), up, 60, { builtOnly: true });
      const mix = rainMix({ level, sway: 0.7 * waver(t / 23, 20) + 0.3 * waver(t / 6, 21), height: app.sound.height, trees: wet && app.treesNear(p.x, p.z, TREE_M).length > 0, roof, indoors: app.sound.indoors });
      for (const [name, gain] of Object.entries(mix)) pour(name, gain, now, playing ? GLIDE : 0.05); // switched on: at once
      playing = true; tone.frequency.setTargetAtTime(roof ? 2400 : 16000, ctx.currentTime, 0.25);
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
        src.buffer = buf; g.gain.value = clipGain(strikeLevel(km, power)); // the air takes the high tones first
        src.connect(air).connect(g).connect(mine); src.start(Math.max(at, ctx.currentTime), from, seconds);
        src.onended = () => { for (const n of [src, air, g]) n.disconnect(); };
      } catch (e) { console.warn('sound:', e); }
    },
  };
}
