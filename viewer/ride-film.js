// The cutscenes of the hidden ride (ride.js): a black cover over the page that comes and goes, and between two covers the
// shots of ride-scenes.js, played live: a train of the timetable with its sound, in the light and weather of the moment.
// Under the cover the other place loads, with its name on the black.
import { sceneAt, scenePose, sceneRun } from './ride-scenes.js';
import { newarkTrain } from './ride-math.js';
import { lensFor } from './shot-math.js';
import { pointAt, trainsOn } from './trains-math.js';

const FADE = 450; // ms; style.css .ride-film has the same
const NAME_MS = 1100; // a name on the black stays readable for this long
const READY_MS = 9000; // so long a scene waits for its station; one that a visitor has walked to is there

let made = null;
/** The one cover of the page: the ride and Bloomfield (bloomfield.js) share it. */
export const rideFilm = app => (made ??= createRideFilm(app));

export function createRideFilm(app) {
  const { camera, controls } = app, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const make = (tag, className) => { const e = document.createElement(tag); e.className = className; return e; };
  const root = make('div', 'ride-film'), black = make('div', 'ride-black'), name = make('p', 'ride-name'), skipBtn = make('button', 'ride-skip');
  root.id = 'ride-film'; root.hidden = true; skipBtn.type = 'button'; skipBtn.textContent = 'Skip'; skipBtn.hidden = true;
  name.setAttribute('role', 'status'); black.append(name); root.append(black, skipBtn); document.body.append(root);

  let shot = null, t0 = 0, skip = null, namedAt = 0; // shot: the one that plays, since t0; skip: ends the wait for its end
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  skipBtn.addEventListener('click', () => skip?.());
  // while the cover or a scene is up the page's keys do nothing, but for Escape, which ends the scene
  document.addEventListener('keydown', e => {
    if (root.hidden) return;
    if (e.key === 'Escape') skip?.();
    if (!['Tab', 'Enter', ' '].includes(e.key) && !e.ctrlKey && !e.metaKey) e.stopPropagation();
  }, { capture: true });
  app.view.define('ride', { stop: () => skip?.(), mode: 'orbit' });

  /** Fade to black, with the name of the place that comes. Resolves when nothing else shows. */
  async function cover(text = '') {
    skipBtn.hidden = true; name.textContent = text; namedAt = performance.now();
    if (root.hidden) { root.hidden = false; void root.offsetWidth; document.body.classList.add('riding'); }
    root.classList.add('dark'); await sleep(FADE);
  }
  /** Show what is under the black, once it has been drawn. */
  async function uncover() {
    const left = name.textContent ? NAME_MS - (performance.now() - namedAt) : 0; if (left > 0) await sleep(left);
    await drawn(2); root.classList.remove('dark'); await sleep(FADE);
  }
  /** The end of a trip: the page is the visitor's again. */
  async function end() { await uncover(); root.hidden = true; document.body.classList.remove('riding'); }
  /** After `n` drawn pictures, or 1.5 s. */
  const drawn = n => new Promise(done => {
    const stop = () => { app.off('drawn', on); clearTimeout(timer); done(); }, on = () => { if (--n > 0) app.invalidate(); else stop(); };
    const timer = setTimeout(stop, 1500); app.on('drawn', on); app.invalidate();
  });

  /** The second at which shot `s` begins: of the timetable, or since the train left Newark. */
  const starts = s => (s.stop === 'newark' ? s.t : sceneAt(app.trains.plan, s));
  /** The camera `t` seconds into shot `s`. */
  function pose(s, t) {
    const { plan, tracks } = app.trains, at = starts(s) + t;
    const train = s.stop === 'newark' ? newarkTrain(app.ride.stand, at) : trainsOn([sceneRun(plan, s)], at)[0];
    const p = scenePose(s, t, m => pointAt(tracks.routes[s.route], (train?.s ?? 0) + m, []));
    return { ...p, fov: lensFor(p.fov, camera.aspect) };
  }
  function apply(p) {
    app.setLens(p.fov, { near: p.near });
    camera.position.set(...p.position); controls.target.set(...p.target); camera.lookAt(controls.target);
  }
  function cut(s, held) {
    app.trains.film(starts(s), { held }); apply(pose(s, 0));
    app.refreshView(); app.look.invalidateShadows(); app.invalidate();
  }
  app.on('frame', ({ time }) => { if (shot) apply(pose(shot, Math.min(shot.seconds, Math.max(0, time - t0) / 1000))); }); // the page draws because the camera moves

  /** Play `shots` from black to black, then with the name `text` on it. Nothing moves for a visitor who asked for less motion. */
  async function play(shots, text = '') {
    if (calm || !app.trains) { await cover(text); return; }
    let over = false; const ends = new Promise(r => { skip = () => { over = true; r(); }; });
    app.view.take('ride'); if (app.state.mode !== 'orbit') await app.setMode('orbit');
    const { enabled, maxPolarAngle } = controls; controls.enabled = false; controls.maxPolarAngle = Math.PI - 0.01; // it may look up from the platform
    try {
      root.classList.add('play'); app.look.setFilm(true); cut(shots[0], true);
      const eye = (s, t) => { const { position, target, fov } = pose(s, t); return { position, target, fov }; };
      if (!app.away) app.world.foresee(shots.flatMap(s => [eye(s, 0), eye(s, s.seconds)]), { only: true }); // Newark is one file, and it is there
      const until = performance.now() + READY_MS, slow = setTimeout(() => { name.textContent ||= 'Loading…'; }, 1200);
      while (!over && !app.away && performance.now() < until && !(app.world.foreseen() && app.world.viewState().ready)) await sleep(100);
      clearTimeout(slow); app.refreshView(); await uncover();
      for (const [i, s] of shots.entries()) {
        if (over) break;
        cut(s, false); shot = s; t0 = performance.now(); skipBtn.hidden = false;
        await Promise.race([ends, sleep(s.seconds * 1000 - (i === shots.length - 1 ? FADE : 0))]);
      }
      await cover(text);
    } finally {
      root.classList.remove('play'); shot = skip = null; skipBtn.hidden = true; app.setLens(null); app.look.setFilm(false); app.trains.film(null); app.world.foresee();
      app.view.release('ride'); controls.enabled = enabled; controls.maxPolarAngle = maxPolarAngle;
    }
  }
  return { cover, play, end };
}
