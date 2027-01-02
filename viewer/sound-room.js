// How the room round the walker colours what sounds in it: soft rooms dull it, hard ones ring. Three delays that feed
// back stand for the walls, so no buffer is made. What goes in is sound.js's `inside` bus; the numbers are roomEcho's
// (sound-math.js).
import { roomEcho } from './sound-math.js';

const GLIDE = 0.4; // seconds, time constant of a change of room

/** `from` (a node) into `to`, through the room. `set(room)`: the room of sound-walk.js, or null for none. */
export function createRoomSound(ctx, from, to) {
  const tone = ctx.createBiquadFilter(), wet = ctx.createGain(); tone.type = 'lowpass'; tone.frequency.value = 20000; tone.Q.value = 0.3;
  from.connect(tone).connect(to); wet.gain.value = 0; wet.connect(to);
  const lines = [0, 1, 2].map(() => {
    const delay = ctx.createDelay(0.25), damp = ctx.createBiquadFilter(), back = ctx.createGain();
    damp.type = 'lowpass'; damp.frequency.value = 3500; damp.Q.value = -3; back.gain.value = 0; // Q in dB: no peak that would grow in the loop
    tone.connect(delay).connect(damp).connect(back).connect(delay); damp.connect(wet);
    return { delay, back };
  });
  return {
    set(room) {
      const e = roomEcho(room), t = ctx.currentTime, glide = (p, v) => p.setTargetAtTime(v, t, GLIDE);
      glide(tone.frequency, e.hertz); glide(wet.gain, e.wet);
      lines.forEach((l, i) => { glide(l.delay.delayTime, e.delays[i]); glide(l.back.gain, e.back[i]); });
    },
    get wet() { return wet.gain.value; }, get hertz() { return tone.frequency.value; },
  };
}
