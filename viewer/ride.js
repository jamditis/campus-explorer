// Hidden NJ Transit ride from a station in Montclair (`STOPS`, ride-math.js) to Bloomfield (bloomfield.js), and from its two
// stations back to the stop where the visitor got on. Loaded after the trains (app.js). A film of the train
// (ride-film.js) stands for the way, and the other place loads while it plays (bloomfield.js).
import { boardingTrain, watchedTrain, watchedStop, berths, STOPS } from './ride-math.js';
import { SCENES } from './ride-scenes.js';
import { carPose, consist } from './trains-math.js';

export function createRide(app) {
  const { cars } = consist();
  let riding = false, from = 'msu'; // from: the stop of STOPS where the visitor got on, where the way back ends

  const prompt = el('button', { type: 'button', id: 'ride-board', className: 'ride-board', hidden: true, 'aria-keyshortcuts': 'B' });
  prompt.innerHTML = '<kbd>B</kbd>'; const words = el('span'); prompt.append(words); prompt.addEventListener('click', () => board()); // the key shows where there is a keyboard (style.css)
  const next = el('p', { id: 'ride-next', className: 'ride-board', hidden: true }); // on a platform with no train at it: when the next one comes
  document.body.append(prompt, next);
  document.addEventListener('keydown', e => {
    if (e.code !== 'KeyB' || prompt.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    e.preventDefault(); board();
  });

  function carsOf(t) {
    const route = app.trains.tracks.routes[t.route];
    return cars.map(car => {
      const p = carPose(route, t.s, car, {});
      return { x: p.x, z: p.z };
    });
  }
  /** The first of `trains` (a train, or a berth: where one would stand) that the walker is beside, or null. */
  function beside(trains, cars) {
    if (!app.trains || riding) return null;
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) return null;
    const p = app.player.position;
    return boardingTrain(trains(), p.x, p.z, cars);
  }
  /** The train that a visitor can board: beside the walker on the platform, or the one that stands at the station the wide view looks at (Watch). */
  function standing() {
    if (app.state.mode !== 'orbit') return beside(() => app.trains.now, carsOf);
    return !app.trains || riding || app.view.owner ? null : watchedTrain(app.trains.now, app.controls.target, app.camera.position, app.trains.stations);
  }
  let places = null, of = null, told = { stop: null, at: 0 };
  /** The walker stands on a platform, or the wide view looks at a station (Watch), and no train stands there: say when the next one comes, looked up again after 5 s. */
  function showNext(wanted) {
    if (of !== app.away) { of = app.away; places = null; } // Bloomfield has stations of its own
    const stop = (wanted && (app.state.mode === 'orbit' ? app.trains && !app.view.owner && !app.gliding && watchedStop(app.controls.target, app.camera.position, app.trains.stations) : beside(() => places ??= berths(app.trains.tracks.routes, carsOf), b => b.cars)?.at)) || null, now = performance.now();
    if (stop === told.stop && now - told.at < 4900) return;
    told = { stop, at: now };
    const text = stop ? app.trains.next(stop) : '';
    if (text !== next.textContent) next.textContent = text;
    next.hidden = !text;
  }
  function check() {
    if (riding) return;
    const here = standing();
    if (here && !app.away && prompt.hidden) app.expectBloomfield?.();
    if (here && prompt.hidden) words.textContent = `Board to ${app.away ? 'Montclair' : 'Bloomfield'}`;
    prompt.hidden = !here; showNext(!here);
  }

  /** One trip: `go` ends in the place that it leads to, and what can be boarded there shows when it is over, however it ends. */
  async function trip(go) {
    riding = true; prompt.hidden = true; showNext(false);
    try { await go(); } finally { riding = false; check(); }
  }

  async function board() {
    const t = riding ? null : standing();
    if (!t) return;
    if (app.away) { await rideBack(); return; }
    from = t.at;
    await trip(() => app.toBloomfield({ shots: SCENES[t.at] })); // the visitor is back here if the town does not load
  }

  /** From Bloomfield to a stop of STOPS. */
  async function rideBack(stop = from) {
    if (riding || !app.away) return;
    await trip(() => app.toMontclair(STOPS[stop]));
  }

  app.on('away', ({ place }) => { if (!place) from = 'msu'; }); // the stop is that of one visit to the town
  app.on('camera', check);
  app.on('mode', check);
  app.on('frame', check);
  app.on('trains', check); // with no train on the line nothing moves, so no frame comes
  check();

  return { board, rideBack };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
