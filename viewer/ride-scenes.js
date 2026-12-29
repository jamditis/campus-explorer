// Pure. The cutscenes of the hidden ride (viewer/ride-film.js plays them): at each stop of ride-math.js STOPS the train
// that leaves for Newark, and the one that comes in from there. The train is a real one of the ordinary weekday
// (trains.js film), alone on the line, so the scene is the same at any hour; light and weather are those of the moment.
// The places of the camera are chosen from pictures of the model (UNVERIFIED as views a person could have there).
import { shotPose, travel, lerp } from './shot-math.js';

// A shot: `stop`, `dir` and `route` of its train; it begins `t` seconds after that train leaves (`from: 'dep'`) or
// arrives ('arr'); `pos` and `look` in metres as in film-shots.js, or `follow`: [metres ahead of the train's middle,
// metres over the rails], at the start and at the end, in place of `look`; `fov` at the start and at the end.
const at = (stop, way, shots) => shots.map(s => ({ stop, ...(way === 'leave' ? { dir: 'east', route: 'inMain', from: 'dep' } : { dir: 'west', route: 'outMain', from: 'arr' }), near: 0.3, ...s }));
export const SCENES = {
  msu: {
    leave: at('msu', 'leave', [
      { t: -1, seconds: 5, fov: [42, 40], pos: [[-22.4, 109.5, -1027], [-22.4, 109.5, -1025.6]], look: [[-19, 109.5, -1090], [-20, 109.5, -1085]] },
      { t: 14.5, seconds: 9.5, fov: [38, 25], near: 1, pos: [[-5, 129, -1152], [-4, 133, -1156]], follow: [[-20, 2], [20, 2]] },
    ]),
    come: at('msu', 'come', [{ t: -23, seconds: 9, fov: [30, 40], near: 1, pos: [[-5, 129, -1150], [-5, 125, -1147]], look: [[-46, 110, -975], [-28, 110, -1060]] }]),
  },
  heights: {
    leave: at('heights', 'leave', [
      { t: -1, seconds: 5, fov: [42, 40], pos: [[-444.6, 116.9, 384], [-444.7, 116.9, 385.4]], look: [[-452, 116.6, 320], [-453, 116.6, 326]] },
      { t: 17, seconds: 9, fov: [40, 22], near: 1, pos: [[-425, 128, 212], [-425, 132, 208]], follow: [[-50, 2], [-40, 2]] },
    ]),
    come: at('heights', 'come', [{ t: -19, seconds: 9, fov: [28, 38], pos: [[-442.5, 118, 220], [-442.5, 118.4, 222]], look: [[-455, 116, 365], [-449, 116, 290]] }]),
  },
};

/** The train of a shot: the first of the day's plan (trains-math.js planDay) that stops there on its track with no other train near its time. */
export function sceneRun(plan, { stop, dir, route }) {
  const fits = plan.filter(r => r.dir === dir && r.route === route && r.stops.some(s => s.name === stop));
  const alone = r => { const s = r.stops.find(s => s.name === stop); return !plan.some(o => o !== r && o.t0 < s.to + 60 && o.t1 > s.from - 60); };
  return fits.find(alone) ?? fits[0] ?? null;
}
/** The second of the service day at which a shot begins. */
export function sceneAt(plan, shot) {
  const s = sceneRun(plan, shot).stops.find(s => s.name === shot.stop);
  return (shot.from === 'dep' ? s.to : s.from) + shot.t;
}
/** The camera `t` seconds into a shot: { position, target, fov, near }. `rail(m)`: the point of the rails m metres ahead of the train's middle. */
export function scenePose(shot, t, rail) {
  const k = travel(t / shot.seconds, 0.6, 0.6), pose = shotPose({ ...shot, look: shot.look ?? shot.pos, fov: lerp(...shot.fov, k), ends: [0.6, 0.6] }, t);
  if (shot.follow) { const [[a, h], [b, i]] = shot.follow, [x, y, z] = rail(lerp(a, b, k)); pose.target = [x, y + lerp(h, i, k), z]; }
  return pose;
}
