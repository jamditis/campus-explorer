// Pure maths of the trailer: the clock (bars and frames), the camera of a shot, and everything else a frame is made of
// (light, weather, trains, lightning) as a function of the frame's number. No three.js and no DOM: `node --test` covers
// it (tests/teaser.test.mjs). The camera's spline and its speed are the viewer's own (its film uses the same).
import { lerp, clamp01, splineOf, travel } from '../../viewer/shot-math.js';

const DEG = Math.PI / 180;

/** Flat at both ends. */
export const smooth = t => { t = clamp01(t); return t * t * (3 - 2 * t); };

/** Shot list to a clock: the first frame of each shot and the number of frames. Durations in seconds. */
export function timeline(shots, fps) {
  let f = 0;
  const starts = shots.map(s => { const at = f; f += Math.round(s.duration * fps); return at; });
  return { starts, frames: f };
}

/** Which shot a frame belongs to: { shot, first, length, sec (seconds into the shot), t (0 at its first frame, 1 one frame after its last) }; null outside. */
export function frameAt(frame, shots, fps) {
  const { starts, frames } = timeline(shots, fps);
  if (!(frame >= 0 && frame < frames)) return null;
  let i = starts.length - 1;
  while (starts[i] > frame) i--;
  const length = Math.round(shots[i].duration * fps);
  return { shot: i, first: starts[i], length, sec: (frame - starts[i]) / fps, t: (frame - starts[i]) / length };
}

/**
 * The values of `keys` ([t, value, ...], t rising) at `t`, each on a smooth curve of its own through its keys: it never
 * runs past a key, and stands still where it turns back (a monotone cubic, Fritsch and Carlson).
 */
export function keyed(keys, t) {
  const n = keys.length - 1, x = Math.min(keys[n][0], Math.max(keys[0][0], t));
  let i = 0; while (i < n - 1 && keys[i + 1][0] <= x) i++;
  const h = j => keys[j + 1][0] - keys[j][0], rise = (j, c) => (keys[j + 1][c] - keys[j][c]) / h(j);
  const slope = (j, c) => {
    if (j === 0 || j === n) return rise(j ? n - 1 : 0, c);
    const a = rise(j - 1, c), b = rise(j, c), p = h(j) * 2 + h(j - 1), q = h(j) + h(j - 1) * 2;
    return a * b <= 0 ? 0 : (p + q) / (p / a + q / b);
  };
  const u = (x - keys[i][0]) / h(i);
  return keys[i].slice(1).map((v, k) => {
    const c = k + 1, w = keys[i + 1][c], a = slope(i, c) * h(i), b = slope(i + 1, c) * h(i);
    return v + u * (a + u * (3 * (w - v) - 2 * a - b + u * (a + b - 2 * (w - v))));
  });
}

/**
 * The camera of a shot at `t` (0 to 1): { pos, look, fov }, places in world coordinates [east, north, up]. A shot that is
 * one part of a longer move has `move` and `span` [from, to] of that move: the cut falls in the middle of it and the
 * camera goes on across it. `ends`: the speed at the start and the end, as shares of the mean speed. It looks along the
 * spline `look`, or where `aim` says: keys [t, bearing, pitch] in degrees, for a view that must stand in the frame just
 * so. `fov`: the vertical lens in degrees, or a list of [t, fov] with a soft turn from one to the next.
 */
export function cameraAt(shot, t) {
  if (shot.move) return cameraAt(shot.move, lerp(shot.span[0], shot.span[1], t));
  const k = travel(t, ...(shot.ends ?? [0.7, 0.7])), pos = splineOf(shot.pos).at(k);
  return { pos, look: shot.aim ? ahead(pos, ...keyed(shot.aim, t)) : splineOf(shot.look ?? shot.pos).at(k), fov: lensAt(shot.fov, t) };
}

/** The point 500 m from `pos` toward a bearing (degrees, clockwise from north) and a pitch. */
const ahead = (pos, bearing, pitch) => [Math.sin(bearing * DEG) * Math.cos(pitch * DEG), Math.cos(bearing * DEG) * Math.cos(pitch * DEG), Math.sin(pitch * DEG)].map((v, i) => pos[i] + 500 * v);

/** How far down the frame the horizon stands (0 at its top, 1 at its bottom) for a camera of cameraAt; `floor`: the height of the far land, metres. */
export function horizonAt({ pos, look, fov }, floor = 20) {
  const d = look.map((v, i) => v - pos[i]), dip = Math.sqrt(2 * Math.max(0, pos[2] - floor) / 6371000) * 0.93; // 0.93: the air bends the view
  return 0.5 + Math.tan(Math.atan2(d[2], Math.hypot(d[0], d[1])) + dip) / (2 * Math.tan(fov * Math.PI / 360));
}

function lensAt(fov, t) {
  if (typeof fov === 'number') return fov;
  let i = 1; while (i < fov.length - 1 && fov[i][0] < t) i++;
  const [[a, from], [b, to]] = [fov[i - 1], fov[i]];
  return lerp(from, to, smooth((t - a) / (b - a)));
}

/** World [east, north, up] to the viewer's axes (x east, y up, z south). */
export const toViewer = ([e, n, u]) => [e, u, 0 - n];

const instant = v => (typeof v === 'number' ? v : Date.parse(v));

/** The light of a strike `sec` seconds after it (0 to 1): one hard flash, a dark moment, a second one that dies away. */
export function flashLight(sec) {
  if (sec < 0 || sec > 1.2) return 0;
  const pulse = (at, power, fade) => (sec < at ? 0 : power * Math.exp(-(sec - at) / fade));
  return Math.min(1, Math.max(pulse(0, 1, 0.06), pulse(0.16, 0.85, 0.16)));
}

/** What the page is told once a shot (page.mjs `stage`). */
export function stageOf(shot) {
  const w = shot.weather ?? {}, spots = [];
  const n = 5, path = Array.from({ length: n + 1 }, (_, i) => toViewer(cameraAt(shot, i / n).pos));
  for (const [x, , z] of [path[0], path[n >> 1], path[n]]) spots.push([x, z]);
  return {
    name: shot.name, weather: { set: w.set ?? 'clear', amount: w.amount ?? 1, after: w.after ?? null },
    shadow: { focus: toViewer(shot.shadow.at), half: shot.shadow.half }, shadowLive: !!shot.train, spots: shot.high ? [] : spots,
    hold: toViewer(shot.high ?? cameraAt(shot, 0.5).look), grass: shot.grass ? path : null,
    dots: shot.dots ?? 1, glow: shot.glow ?? 0,
    lapse: shot.time2 ? [instant(shot.time), instant(shot.time2)] : null,
  };
}

/** A size in pixels that was chosen at a cut's full size, for a picture `scale` times as large: never below the viewer's own, which is 1. */
export const inPixels = (size, scale) => Math.max(1, size * scale);

/** Everything a frame of a shot is made of, `sec` seconds into it. */
export function stateOf(shot, sec) {
  const t = sec / shot.duration, cam = cameraAt(shot, t), w = shot.weather ?? {}, tr = shot.train, f = shot.flash;
  const a = instant(shot.time), b = instant(shot.time2 ?? shot.time), sway = (shot.sway ?? 40) + sec;
  const since = f ? sec - f.at : -1;
  return {
    pos: toViewer(cam.pos), look: toViewer(cam.look), fov: cam.fov, near: shot.near ?? 0.3,
    time: Math.round(lerp(a, b, shot.lapse ? shot.lapse(clamp01(t)) : clamp01(t))),
    clock: (w.from ?? 20) + (w.rate ?? 1) * sec, sway,
    train: tr ? tr.second + (tr.rate ?? 1) * sec : null,
    flash: f && since >= 0 && since < 1.2 ? { light: flashLight(since), strike: { bearing: f.bearing, top: f.top, shape: f.shape } } : null,
  };
}

/**
 * Stage and state of a frame of a cut. A shot with a `shutter` { open, n } has motion blur: the frame is the mean of `n`
 * pictures while the shutter is open (`open` as a share of the frame's time); `more` holds the states after the first.
 */
export function filmFrame(cut, frame, fps) {
  const at = frameAt(frame, cut.shots, fps); if (!at) return null;
  const shot = cut.shots[at.shot], { open, n } = shot.shutter ?? { open: 0, n: 1 };
  return { ...at, name: shot.name, stage: stageOf(shot), state: stateOf(shot, at.sec), more: Array.from({ length: n - 1 }, (_, i) => stateOf(shot, at.sec + (i + 1) / n * open / fps)) };
}

/** Frame numbers to film: every `step`-th frame counted from each shot's first, and each shot's last; `part` [i, n] takes the i-th of n runs of neighbours. */
export function framesToFilm(shots, fps, { step = 1, only = null, from = 0, to = Infinity, part = [1, 1] } = {}) {
  const { starts, frames } = timeline(shots, fps), list = [];
  for (let f = Math.max(0, from); f < Math.min(frames, to); f++) {
    const at = frameAt(f, shots, fps);
    if (only && !only.includes(shots[at.shot].name)) continue;
    if (step > 1 && (f - starts[at.shot]) % step) continue;
    list.push(f);
  }
  const [i, n] = part, a = Math.round(list.length * (i - 1) / n), b = Math.round(list.length * i / n);
  return list.slice(a, b);
}

/**
 * What the frames of shot `i` are made from: every tenth frame's stage and states, and where the shot stands in the film,
 * because its files are named by the frame of the film. capture.mjs films a shot anew when this changes.
 */
export function madeOf(cut, i, fps) {
  const { starts, frames } = timeline(cut.shots, fps), end = starts[i + 1] ?? frames, made = [starts[i], end, cut.fall ?? 1];
  for (let f = starts[i]; f < end; f += 10) { const { stage, state, more } = filmFrame(cut, f, fps); made.push(stage, state, more); }
  return made;
}

/** How much of a title shows at `sec`: comes and goes softly inside [from, to] (seconds). */
export const titleShare = (title, sec) => smooth((sec - title.from) / title.fade) * smooth((title.to - sec) / (title.fadeOut ?? title.fade));
