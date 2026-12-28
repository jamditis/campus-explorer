// A recording that runs on without a round: two voices, to the left and to the right, each play passages of it picked at
// random (`passage` in sound-math.js) and fade one into the next, so no pattern comes back that the ear could learn. Each
// passage has a distance of its own: a near one is loud and clear, a far one soft and dull, so the sound has depth.
import { passage } from './sound-math.js';

const AHEAD = 6;       // seconds of sound that are always laid out: a busy moment of the page leaves no gap
const SPREAD = 0.7;    // how far to the left and to the right
const DETUNE = 0.03;   // each passage runs up to this much faster or slower
const NEAR_HZ = 18000, FAR_HZ = 5500; // the air and the leaves take the high tones of what is far
const FASTEST = 1.1;   // the highest `rate` a passage has room for

const IN = Float32Array.from({ length: 33 }, (_, i) => Math.sin(i / 32 * Math.PI / 2)), OUT = IN.slice().reverse(); // equal power

/**
 * @param {{ buf: AudioBuffer, bounds: { start: number, end: number } }} recording the part of it to use, in samples
 * @param {number} depth how many dB the farthest passage is softer than the nearest (DEPTH in sound-levels.js)
 * @returns {{ gain: GainNode, feed(): void, rate(v: number): void, stop(): void }} silent until its gain is raised;
 *   `feed` lays out what comes next and is called about once a second
 */
export function createBed(ctx, { buf, bounds }, out, depth = 0, rnd = Math.random) {
  const from = bounds.start / buf.sampleRate, length = (bounds.end - bounds.start) / buf.sampleRate / FASTEST, fade = Math.min(3, length * 0.15);
  const gain = ctx.createGain(); gain.gain.value = 0; gain.connect(out);
  const mean = depth ? (1 - 10 ** (-depth / 10)) / (depth * Math.LN10 / 10) : 1; // of the power of all passages: together they stay as loud as the recording
  const live = new Set(); let speed = 1;
  const voices = (ctx.createStereoPanner ? [-1, 1] : [0]).map(side => {
    if (!side) return { into: gain, until: 0, last: null };
    const pan = ctx.createStereoPanner(); pan.pan.value = side * SPREAD; pan.connect(gain);
    return { into: pan, until: 0, last: null };
  });
  function lay(v, at, fadeIn) {
    const [start, seconds] = passage(length, v.last, rnd(), rnd()), src = ctx.createBufferSource(), g = ctx.createGain(), own = 1 + DETUNE * (2 * rnd() - 1), far = rnd(), loud = 10 ** (-depth * far / 20) / Math.sqrt(mean);
    const air = depth ? ctx.createBiquadFilter() : null;
    src.buffer = buf; src.playbackRate.value = speed * own; if (air) { air.type = 'lowpass'; air.Q.value = 0.3; air.frequency.value = NEAR_HZ * (FAR_HZ / NEAR_HZ) ** (far * Math.min(1, depth / 12)); }
    (air ? src.connect(air) : src).connect(g).connect(v.into);
    g.gain.setValueCurveAtTime(IN.map(x => x * loud), at, fadeIn); g.gain.setValueCurveAtTime(OUT.map(x => x * loud), at + seconds - fade, fade);
    src.start(at, from + start); src.stop(at + seconds);
    const part = { src, own, end() { src.disconnect(); air?.disconnect(); g.disconnect(); } }; live.add(part);
    src.onended = () => { part.end(); live.delete(part); };
    v.last = start; v.until = at + seconds;
  }
  function feed() {
    const now = ctx.currentTime;
    for (const v of voices) while (v.until < now + AHEAD) lay(v, Math.max(now, v.until - fade), v.until ? fade : 0.05);
  }
  feed();
  return {
    gain, feed,
    /** How fast the recording runs from now on (0.5 to `FASTEST`): a train that slows down. */
    rate(v) { speed = Math.min(FASTEST - DETUNE, v); for (const p of live) p.src.playbackRate.setTargetAtTime(speed * p.own, ctx.currentTime, 0.5); },
    stop() { for (const { src, end } of live) { src.onended = null; src.stop(); end(); } live.clear(); for (const v of voices) if (v.into !== gain) v.into.disconnect(); gain.disconnect(); },
  };
}
