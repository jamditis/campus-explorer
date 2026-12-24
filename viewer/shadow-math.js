// Pure. Where the sun's shadow box sits (look.js update): round what you look at, sized to the view, and moved only
// when it must, because every move redraws the whole shadow map (2,300 draws and 3.8 million triangles at the opening
// view on Medium). Two rules keep a move out of sight:
// - The map's points stay where they are on the ground: the box moves by whole points along the light's own axes, so
//   no edge of a shadow crawls.
// - The shadows end round the middle of the view (`fade`), not at the box, which reaches past that by the slack.

/** Share of the box's half-width that the middle of the view may drift before the box follows: a wider slack is a coarser map and a rarer redraw. In orbit the middle stands still. */
export const SLACK = { orbit: 1 / 16, walk: 1 / 8, fly: 1 / 4 };
/** The box's sizes, each this many times the one before: a new size is a new sharpness. */
export const STEP = 1.25;
const LEAST = 45, MOST = LEAST * STEP ** 12; // m: 655
const LEAD = 0.75; // of the slack: so far the box goes ahead of the way it follows. Not all of it, or an eye that sways would move it at each turn
const DEEP = 500;  // m along the light: the map's camera is 4 km deep, 1.5 km of it before the box

/** Half-width of the area that must have shadows, metres: 0.9 x the view distance, 45 to 700 m, in steps of 1.25. */
export function shadowHalf(dist) {
  const raw = Math.min(700, Math.max(LEAST, dist * 0.9));
  return LEAST * Math.pow(STEP, Math.round(Math.log(raw / LEAST) / Math.log(STEP)));
}

// ---- in flight ----
const WIDE = 2.9;   // half-width by the height over the ground: that of an orbit view as high, which looks down 18 degrees (UNVERIFIED, by eye)
const AHEAD = 0.35; // the middle lies at most this share of the half-width before the eye: a turn moves it round the eye
/**
 * What must have shadows for an eye `high` metres over the ground that looks along [x, y, z]: `half` metres to each side of a place `ahead` ([x, z], metres
 * from under the eye): where the middle of the view meets the ground, or on the way there.
 */
export function flightBox(high, [x, y, z]) {
  const half = Math.min(MOST, Math.max(LEAST, high * WIDE)), level = Math.hypot(x, z), most = half * AHEAD;
  const far = y < 0 ? Math.min(most, Math.max(0, high) * level / -y) : most;
  return { half, ahead: level > 1e-6 ? [x / level * far, z / level * far] : [0, 0] };
}
/** The size of the box that holds `half`; `was`, its size so far, stays while it holds it and is not two steps too large. */
export function stepOver(half, was = 0) {
  if (was >= half && was <= half * STEP ** 1.6) return was;
  return LEAST * STEP ** Math.max(0, Math.ceil(Math.log(half / LEAST) / Math.log(STEP) - 1e-9));
}
/** The height of the ground under a flyer, evened out from one look down to the next (4 a second): a roof hardly raises it, a slope down lowers it soon. */
export const evenGround = (was, y) => (was === null ? y : was + (y - was) * (y < was ? 0.5 : 0.1));

// ---- the box ----
/** The axes that three.js lays the map by for a light from `dir` (unit vector toward it): `x` across, `y` up. */
export function lightAxes([x, y, z]) {
  if (x === 0 && z === 0) { z = 1e-4; const n = Math.hypot(y, z); y /= n; z /= n; } // as Matrix4.lookAt does
  const n = Math.hypot(x, z), ax = [z / n, 0, -x / n];
  return { x: ax, y: [y * ax[2], z * ax[0] - x * ax[2], -y * ax[0]] };
}
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const within = (v, most) => Math.min(most, Math.max(-most, v));
/**
 * The box for this frame. `last`: what this gave for the last one, or null. `at`: the middle of what must have shadows, `half` metres to each side of it; `box`: the
 * size of the box, that or more; `slack`: a share of it. `dir`: toward the light. `px`: the map's points across. `redraw`: the map is drawn anyway.
 * Returns { at: its middle, reach: its half-width with the slack, fade: [x, y, k] for the shader (look.js `shadowAt`): where in the map the middle of the view is, and how many times
 * the shadows' area fits into the box; moved: it stands elsewhere than before, so the map must be drawn }.
 */
export function shadowBox(last, { at, half, box, slack }, dir, px, redraw = false) {
  const axes = lightAxes(dir), reach = box * (1 + slack), texel = 2 * reach / px, room = reach - half;
  const same = !!last && last.reach === reach && last.px === px, turned = !last || last.dir.some((v, k) => v !== dir[k]);
  const drift = last ? at.map((v, k) => v - last.at[k]) : [0, 0, 0], du = dot(drift, axes.x), dv = dot(drift, axes.y), far = Math.max(Math.abs(du), Math.abs(dv));
  const stays = same && far <= room * (redraw ? 0.5 : 1) && Math.abs(dot(drift, dir)) < DEEP;
  let mid = last?.at;
  if (!stays) { // a jump lands in its middle; what follows a way goes ahead on it
    const lead = same && far <= 2 * room ? LEAD : 0, u = lead * within(du, room), v = lead * within(dv, room);
    mid = at.map((c, k) => c + u * axes.x[k] + v * axes.y[k]);
  }
  if (!stays || turned) {
    const u = dot(mid, axes.x), v = dot(mid, axes.y), su = Math.round(u / texel) * texel - u, sv = Math.round(v / texel) * texel - v;
    mid = mid.map((c, k) => c + su * axes.x[k] + sv * axes.y[k]);
  }
  const off = at.map((v, k) => v - mid[k]);
  return {
    at: mid, box, reach, px, dir: [...dir], moved: !stays || turned,
    fade: [0.5 + dot(off, axes.x) / (2 * reach), 0.5 + dot(off, axes.y) / (2 * reach), reach / half],
  };
}

// ---- when ----
/**
 * Whether the view stands still between two pictures: the eye went `step` metres and turned `angle` rad, `far` metres from what it looks at. Under a third of a pixel nobody sees it, and the
 * loop (app.js) takes it for a stop: the picture that it draws then is the last one, so what waited for the view to rest must be in it.
 */
export const atRest = (step, angle, far) => step <= 2e-4 * Math.max(1, far) && angle <= 3e-4;
/** Whether `o` stands in `scene` and draws there: on the layer of the picture, in no hidden group. Its own `visible` says only whether it is large enough to show (look.js `cull`). */
export function stands(o, scene) {
  if (!(o.layers.mask & 1)) return false;
  let p = o.parent; while (p && p !== scene && p.visible) p = p.parent;
  return p === scene;
}
