// Pure. The shots of a trip between Montclair and Bloomfield (viewer/ride-film.js plays them): the train that leaves for Bloomfield
// at each stop of ride-math.js STOPS, the one that leaves Bloomfield, and both on their way, for as long as the other place loads. It is a real one of the ordinary weekday (trains.js film), alone on the line, so the scene is the same at any hour; light and weather are those of the moment. The places of the
// camera are chosen from pictures of the model (UNVERIFIED as views a person could have there).
import { shotPose, travel, lerp } from './shot-math.js';

// A shot: it begins `t` seconds after the train of `route` leaves `stop`; `pos` and `look` in metres as in film-shots.js,
// or `follow`: [metres ahead of the train's middle, metres over the rails], at the start and at the end, in place of
// `look`; or `ride` too, in place of `pos`: [metres ahead of the train's middle, metres over the rails, metres to their right],
// a camera that goes with the train; `fov` at the start and at the end. `tall`: what a picture higher than it is wide changes.
// The first shot of a station begins with the train already rolling and ends just after it has left the picture.
const leaves = (stop, shots) => shots.map(s => ({ stop, route: 'inMain', near: 0.3, ...s }));
export const SCENES = {
  msu: leaves('msu', [
    { t: 16.5, seconds: 7, fov: [48, 47], pos: [[-24.6, 109.5, -1027], [-24.6, 109.5, -1025.6]], look: [[-28, 112.5, -1052], [-28, 112.5, -1050]], tall: { fov: [32, 31] } },
    { t: 23.5, seconds: 9.5, fov: [38, 25], near: 1, pos: [[-5, 129, -1152], [-4, 133, -1156]], follow: [[-20, 2], [20, 2]] },
  ]),
  heights: leaves('heights', [
    { t: 18, seconds: 7, fov: [42, 40], pos: [[-444.6, 116.9, 384], [-444.7, 116.9, 385.4]], look: [[-452, 116.6, 320], [-453, 116.6, 326]] },
    { t: 25.5, seconds: 9, fov: [40, 22], near: 1, pos: [[-425, 128, 212], [-425, 132, 208]], follow: [[-50, 2], [-40, 2]] },
  ]),
};

/** The train on its way, for a visitor who still waits: seen from over the rails, behind it and before it, as trees stand close on both sides. */
const goes = (stop, route, shots) => shots.map(s => ({ stop, route, near: 1, ...s }));
const BEHIND = { fov: [42, 42], ride: [[-130, 26, 4], [-112, 20, 4]], follow: [[20, 2], [40, 2]] }, BEFORE = { fov: [40, 40], ride: [[150, 24, 3], [124, 17, 3]], follow: [[20, 2], [0, 2]] };
const HIGH = { fov: [40, 40], ride: [[-105, 20, 3], [-150, 40, 3]], follow: [[40, 2], [20, 2]] };
export const ALONG = {
  campus: goes('msu', 'inMain', [{ t: 30, seconds: 14, ...BEHIND }, { t: 45, seconds: 14, ...BEFORE }, { t: 62, seconds: 14, ...HIGH }]),
  town: goes('bloomfield', 'outBloomfield', [{ t: 24, seconds: 13, ...BEHIND }, { t: 38, seconds: 13, ...BEFORE }, { t: 18, seconds: 13, ...HIGH }]),
};
/** The way home: the train that leaves Bloomfield station. */
export const HOME = goes('bloomfield', 'outBloomfield', [
  { t: 8, seconds: 7, fov: [40, 38], ride: [[120, 13, 3], [116, 12, 3]], follow: [[40, 2], [40, 2]], tall: { ride: [[108, 17, 3], [104, 16, 3]], follow: [[64, -2], [64, -2]] } },
  { t: 17, seconds: 9, fov: [42, 42], ride: [[-130, 22, 4], [-112, 18, 4]], follow: [[20, 2], [40, 2]] },
]);

// The last seconds before a scheduled stop, then a moment at rest. The camera stays outside the train.
const arrival = (stop, route, pos, look) => ({ stop, route, arriving: true, t: -8, seconds: 9, near: 0.3, fov: [44, 40], pos: [pos, pos], look: [look, look] });
export const ARRIVAL = {
  bloomfield: arrival('bloomfield', 'inBloomfield', [-196, 51, 7571], [-212, 44, 7514]),
  heights: { ...arrival('heights', 'outMain', [-431, 123, 191], [-441, 117, 232]), t: -11, seconds: 11.5 },
  msu: arrival('msu', 'outMain', [-5, 132, -1154], [-20, 110, -1090]),
};

/** The train of a shot: the first of the day's plan (trains-math.js planDay) that stops there on its track with no other train near its time. */
export function sceneRun(plan, { stop, route }) {
  const fits = plan.filter(r => r.route === route && r.stops.some(s => s.name === stop));
  const alone = r => { const s = r.stops.find(s => s.name === stop); return !plan.some(o => o !== r && o.t0 < s.to + 60 && o.t1 > s.from - 60); };
  return fits.find(alone) ?? fits[0] ?? null;
}
/** The second of the service day at which a shot begins. */
export function sceneAt(plan, shot) {
  const stop = sceneRun(plan, shot).stops.find(s => s.name === shot.stop);
  return (shot.arriving ? stop.from : stop.to) + shot.t;
}
/** The camera `t` seconds into a shot: { position, target, fov, near }. `rail(m)`: the point of the rails m metres ahead of the train's middle. */
export function scenePose(shot, t, rail) {
  const k = travel(t / shot.seconds, 0.6, 0.6), fov = lerp(...shot.fov, k);
  const pose = shot.ride ? { position: beside(shot.ride[0].map((v, i) => lerp(v, shot.ride[1][i], k)), rail), fov, near: shot.near } : shotPose({ ...shot, look: shot.look ?? shot.pos, fov, ends: [0.6, 0.6] }, t);
  if (shot.follow) { const [[a, h], [b, i]] = shot.follow, [x, y, z] = rail(lerp(a, b, k)); pose.target = [x, y + lerp(h, i, k), z]; }
  return pose;
}
/** The point of a camera that goes with the train. The rails are a chain of straight pieces: their middle over 40 m has no corners that the camera would show. */
function beside([ahead, up, right], rail) {
  const at = [-20, -10, 0, 10, 20].map(m => [...rail(ahead + m)]), mean = i => at.reduce((n, p) => n + p[i], 0) / at.length;
  const x = at[4][0] - at[0][0], z = at[4][2] - at[0][2], d = Math.hypot(x, z) || 1;
  return [mean(0) - z / d * right, mean(1) + up, mean(2) + x / d * right];
}
