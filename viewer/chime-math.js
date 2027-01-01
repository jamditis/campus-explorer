// Pure. The chime of a find: two soft notes, the second one higher, as samples. Nothing is recorded.

/** `notes`: their pitches in hertz; `gap`: seconds from one to the next; `rise`, `fall`: seconds until a note is there, and
 * until it is down to a third; `parts`: [[times the pitch, share, times the fall], ...], what it sounds like. */
export const CHIME = { notes: [587.33, 880], gap: 0.17, rise: 0.012, fall: 0.55, parts: [[1, 1, 1], [2, 0.22, 0.6], [3.01, 0.07, 0.35]], seconds: 2.4 };

/** One channel of samples between -1 and 1, `rate` a second. */
export function chimeSamples({ notes, gap, rise, fall, parts, seconds }, rate) {
  const out = new Float32Array(Math.round(seconds * rate)), whole = parts.reduce((s, p) => s + p[1], 0) * 1.6;
  notes.forEach((hertz, k) => {
    for (let i = Math.round(k * gap * rate); i < out.length; i++) {
      const t = i / rate - k * gap, end = Math.min(1, (seconds - i / rate) / 0.1), up = Math.min(1, t / rise);
      let v = 0;
      for (const [times, share, long] of parts) v += share * Math.sin(2 * Math.PI * hertz * times * t) * Math.exp(-t / (fall * long));
      out[i] += v / whole * end * up * up * (3 - 2 * up);
    }
  });
  return out;
}
