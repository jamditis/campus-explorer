// The film's plan: which shots play, in which order, light and weather. No two films are alike: each is drawn anew from the
// library of the place shown (film-shots.js MONTCLAIR, film-bloomfield.js), by what fits the hour and the weather, what this visitor has not seen yet, and what is unlike
// the shot before it. It begins near the place where the visitor is and goes over the whole place from there. Some shots are
// made from the map's data instead (cinema-math.js). A new shot needs one entry in SHOTS and nothing here. Pure.
import { MONTCLAIR } from './film-shots.js';
import { shotPose } from './shot-math.js';
import { inRing } from './rooms-math.js';
import { subjects, moveFor, walksFor, insideFor } from './cinema-math.js';

/** The hours of a film and the light of each for a shot that brings none of its own: minutes from sunrise or sunset. */
export const HOURS = { dawn: ['rise', 14], morning: ['rise', 130], day: ['set', -200], gold: ['set', -62], dusk: ['set', 18], night: ['set', 54] };
/** The hour that a light belongs to. */
export function hourOf([from, m]) {
  if (from === 'rise') return m < 60 ? 'dawn' : 'morning';
  return m < -100 ? 'day' : m < 4 ? 'gold' : m < 40 ? 'dusk' : 'night';
}
/** The hours a shot plays in: that of its own light, and those it names. */
export const hoursOf = s => [...new Set([...(s.light === 'train' ? ['gold'] : [hourOf(s.light)]), ...(s.hours?.split(' ') ?? [])])];
/** The light of a shot in an hour: its own where it is of that hour. */
export const lightIn = (s, hour) => (s.light !== 'train' && hourOf(s.light) === hour ? s.light : HOURS[hour]);

const CLEAR = ['clear', 'cloudy'];
/** Whether a shot shows what it is for in this weather: a view of the skyline needs clear air; `air` names the weathers of any other that is particular. */
export const showsIn = (s, weather) => (s.air ?? (s.theme === 'skyline' ? CLEAR : null))?.includes(weather) ?? true;

/** Metres round the visitor from which the first shot of a film comes. */
export const NEAR_YOU = 300;
/** Two shots one after the other look at places at least so far apart, where there is a choice. */
export const APART = 200;
const FEW = { inside: 1, skyline: 3 }, MOST = 4; // shots of one theme in a film
const NARROW = 20; // degrees: a phone keeps the detail near the camera only, so it leaves out what such a lens brings near from afar

/** The place a shot is about, { x, z }: what the camera looks at halfway. */
export function placeOf(s) { const [x, , z] = shotPose(s, s.seconds / 2).target; return { x, z }; }
const gap = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/** One of `list` at random, each as likely as its weight. */
function draw(list, weight, rng) {
  const w = list.map(weight), all = w.reduce((a, b) => a + b, 0); let at = rng() * all;
  for (const [i, v] of w.entries()) { at -= v; if (at < 0) return list[i]; }
  return list.at(-1) ?? null;
}

/**
 * The next programme: one that suits the weather that is on (`now`) when the film starts (`lead`), else any that the viewer has the weather for, never
 * the last one again, those shown longest ago more often. `played`: the programmes this visitor has seen, the last one last. `preset` false: the user
 * chose a day, in `month`, so a season's programme keeps to its months. `programmes`: those of the place.
 */
export function nextProgramme(played, { programmes = MONTCLAIR.programmes, weathers = [], now = null, month = 9, preset = true, lead = false } = {}, rng = Math.random) {
  const all = Object.entries(programmes).filter(([, p]) => p.needs.every(w => weathers.includes(w))), inSeason = p => !p.months || p.months.includes(month);
  let fits = all.filter(([, p]) => preset && !lead || inSeason(p)); if (!fits.length) fits = all;
  const own = lead ? fits.filter(([, p]) => p.needs.includes(now)) : []; if (own.length) fits = own;
  if (fits.length > 1) fits = fits.filter(([id]) => id !== played.at(-1));
  return draw(fits.map(([id]) => id), id => { const i = played.lastIndexOf(id); return i < 0 ? 12 : Math.min(12, played.length - i); }, rng) ?? 'evening';
}

/** The train's shots of one film: two or three of them, each beginning after the one before it has ended, one that shows it on the move first. */
export function trainShots(seen = [], rng = Math.random, fits = () => true, { shots } = MONTCLAIR) {
  const ids = Object.keys(shots).filter(id => shots[id].light === 'train' && fits(id)).sort((a, b) => shots[a].train - shots[b].train), chains = [];
  const grow = (chain, from) => {
    if (chain.length > 1) chains.push(chain);
    if (chain.length < 3) for (let i = from; i < ids.length; i++) { const last = shots[chain.at(-1)]; if (!last || shots[ids[i]].train >= last.train + last.seconds) grow([...chain, ids[i]], i + 1); }
  };
  grow([], 0);
  // the chain with the most that is new; its shots seen long ago count as nearly new
  return draw(chains, c => c.reduce((n, id) => n * newness(seen, id), c.length === 3 ? 3 : 1), rng) ?? ids.slice(0, 1);
}

/** How new a shot is to this visitor, 0 to 1: 1 for one never seen, little for one seen a moment ago. `seen`: ids in the order they played. */
export function newness(seen, id) {
  const i = seen.lastIndexOf(id); if (i < 0) return 1;
  return Math.min(0.5, 0.004 * (seen.length - i));
}

/**
 * One film: its rows, [{ shot, light, train, weather, after, turn, join }]. `light` as in film-shots.js; `train`: seconds after midnight of the train's day at
 * the shot's start, or null; `weather`: one or two names. `place`: what the film is made of there (film-shots.js MONTCLAIR). `focus`: [x, z] where the visitor is: the first shot is one of the places near it, made from the
 * campus data where the library has none. `seen`: the library's shots this visitor has seen, in order. `rail`: railFor's answer with a `caption`; without it
 * no train comes. `lite`: a phone. `wings`: the visitor is on open wings, and the first shot shows them so, where the place has one (`fly`) that suits the hour and the weather. `graph`, `rooms`, `volumes`, `places`: what the made shots come from.
 */
export function planPlay({ place = MONTCLAIR, id = 'evening', places = [], volumes = [], rooms: roomList = [], graph = null, rng = Math.random, lite = false, focus = null, rail = null, seen = [], wings = false } = {}) {
  const { shots: SHOTS, middle: MIDDLE } = place, inMiddle = p => gap(p, MIDDLE) < MIDDLE.r;
  const rows = [], used = new Set(), themes = new Map(), names = new Set(), pool = subjects(places).filter(place.about ?? (() => true)), you = focus && { x: focus[0], z: focus[1] };
  let last = null, lastTheme = null, middle = 0;
  const add = (shot, light, act, more = {}) => {
    const at = shot.kind === 'keys' ? placeOf(shot) : { x: shot.cx ?? shot.subject.x, z: shot.cz ?? shot.subject.z };
    if (inMiddle(at)) middle++;
    themes.set(shot.theme, (themes.get(shot.theme) ?? 0) + 1); names.add(shot.caption); last = at; lastTheme = shot.theme;
    // an act whose weather turns: its first shot sees the change, the others what came
    const turns = Array.isArray(act.weather) && !act.turned && shot.seconds > 14 && !(light.length > 2); if (turns) act.turned = true;
    const weather = turns ? act.weather : [[].concat(act.weather ?? 'clear').at(act.turned ? -1 : 0)];
    rows.push({ shot, light, train: null, weather, after: act.after ?? null, turn: [2, 12], join: 'dissolve', floods: !!shot.floods, ...more });
  };
  const keys = name => ({ kind: 'keys', id: name, ...SHOTS[name] });
  const fits = (name, act) => {
    const s = SHOTS[name], w = [].concat(act.weather ?? 'clear');
    return !used.has(name) && s.light !== 'train' && hoursOf(s).includes(act.hour) && !(s.dry && act.after) && w.every(v => showsIn(s, v)) && (!lite || s.fov >= NARROW || s.hold || s.phone)
      && (themes.get(s.theme) ?? 0) < (FEW[s.theme] ?? MOST);
  };
  const library = act => {
    const list = Object.keys(SHOTS).filter(n => fits(n, act)); if (!list.length) return false;
    const weight = n => {
      const s = SHOTS[n], at = placeOf(s); let w = newness(seen, n) ** 2 * 0.6 ** (themes.get(s.theme) ?? 0);
      if (s.theme === lastTheme) w *= 0.1;
      if (last && gap(at, last) < APART) w *= 0.1;
      if (names.has(s.caption)) w *= 0.2;
      if (inMiddle(at) && middle + 1 > Math.max(1, MIDDLE.share * (rows.length + 1))) w *= 0.05;
      return w;
    };
    const name = draw(list, weight, rng); used.add(name); const s = keys(name);
    add(s, lightIn(s, act.hour), act);
    // a pair whose frames match: the second plays right after the first
    if (s.then && fits(s.then, act)) { used.add(s.then); const t = keys(s.then); add(t, lightIn(t, act.hour), act, { join: 'match' }); }
    return true;
  };
  /** A shot made for a place that the film has not shown: anywhere on the map, or the nearest to `at`. */
  const made = (act, at = null) => {
    if (!['morning', 'day', 'gold'].includes(act.hour) && !at) return false;
    const free = pool.filter(p => !names.has(p.name) && (at || !last || gap(p, last) >= APART) && (at || middle < MIDDLE.share * (rows.length + 1) || !inMiddle(p)));
    if (!free.length) return false;
    const p = at ? free.sort((a, b) => gap(a, at) - a.r - gap(b, at) + b.r)[Math.floor(rng() * Math.min(3, free.length))] : free[Math.floor(rng() * free.length)];
    const walks = !at && p.kind === 'building' && rng() < 0.3 ? walksFor(graph, p, rng) : [];
    add(walks.length ? { ...walks[0], alternates: [...walks.slice(1), moveFor(p, rng)] } : moveFor(p, rng), HOURS[act.hour], act);
    return true;
  };
  const inside = act => {
    const main = v => volumes.find(o => o.building === v.building) === v; // a building's later volumes are its back rooms (`part_of`)
    const shown = v => rows.some(({ shot: s }) => { if (s.kind !== 'keys') return false; const [x, , z] = shotPose(s, 0).position; return inRing(v.ring, x, z); });
    const lists = volumes.filter(v => main(v) && !shown(v)).flatMap(v => v.levels.map(l => insideFor(v, l, roomList.filter(r => r.building === v.building && r.floor === l.floor))))
      .filter(c => c.length).map(c => [rng(), c]).sort((a, b) => a[0] - b[0]).map(([, c]) => c);
    if (!lists.length) return false;
    add({ ...lists[0][0], theme: 'inside', alternates: lists[0].slice(1), fallbacks: lists.slice(1) }, HOURS[act.hour], act); return true;
  };
  const train = act => {
    let named = false; // the first of them says which train it is
    for (const name of trainShots(seen, rng, n => (!lite || SHOTS[n].fov >= NARROW) && showsIn(SHOTS[n], [].concat(act.weather ?? 'clear').at(-1)), place)) {
      const s = keys(name); used.add(name);
      const says = s.caption === 'train' && !named ? rail.caption : s.caption === 'train' ? null : s.caption; named ||= s.caption === 'train';
      add({ ...s, caption: says }, rail.light, act, { train: rail.at + s.train });
    }
  };
  for (const plan of place.programmes[id].acts) {
    const act = { ...plan }, from = rows.length;
    const own = !rows.length && wings && Object.keys(SHOTS).find(n => SHOTS[n].fly && fits(n, act));
    if (own) { used.add(own); const s = keys(own); add(s, lightIn(s, act.hour), act); } else if (!rows.length && you) { // near the visitor first
      const near = Object.keys(SHOTS).filter(n => fits(n, act) && !SHOTS[n].far && gap(placeOf(SHOTS[n]), you) <= NEAR_YOU);
      const name = draw(near, n => newness(seen, n) / (60 + gap(placeOf(SHOTS[n]), you)), rng);
      if (name && rng() < 0.7) { used.add(name); const s = keys(name); add(s, lightIn(s, act.hour), act); } else made(act, you);
    }
    const trainAt = act.train && rail ? 1 + Math.floor(rng() * Math.max(1, act.shots - 1)) : -1, madeAt = act.shots > 2 ? 1 + Math.floor(rng() * (act.shots - 1)) : -1;
    for (let n = 0; n < act.shots; n++) {
      if (n === trainAt) train(act);
      if (n === madeAt && !(themes.get('inside') ?? 0) && rng() < 0.25 && inside(act)) continue;
      if (n === madeAt && made(act)) continue;
      if (!library(act)) made(act);
    }
    if (trainAt >= act.shots) train(act);
    if (rows.length === from) act.turned = true;
  }
  return rows;
}
