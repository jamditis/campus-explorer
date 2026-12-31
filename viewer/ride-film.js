// The film of a trip between Montclair and Bloomfield: a train of the timetable with its sound, in the light and weather of
// the moment (the shots: ride-scenes.js), between two black bars. The other place loads while it plays, and the train goes
// on until that place is ready. Where one view gives way to another the last picture stays on top and fades (as in
// cinema.js), so the page is never black.
import { sceneAt, scenePose, sceneRun } from './ride-scenes.js';
import { lensFor } from './shot-math.js';
import { pointAt, trainsOn } from './trains-math.js';

const FADE = 450; // ms; style.css .ride-film has the same
const STILL_PX = 1600; // the picture on top is at most so wide

export function createRideFilm(app) {
  const { camera, controls } = app, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const make = (tag, className, text = '') => { const e = document.createElement(tag); e.className = className; e.textContent = text; return e; };
  const root = make('div', 'ride-film'), still = make('canvas', 'ride-still'), line = make('div', 'ride-wait'), word = make('span', ''), share = make('span', ''), stay = make('button', 'ride-button', 'Cancel'), skipBtn = make('button', 'ride-button ride-skip', 'Skip');
  root.id = 'ride-film'; root.hidden = line.hidden = skipBtn.hidden = true; stay.type = skipBtn.type = 'button';
  word.setAttribute('role', 'status'); share.setAttribute('aria-hidden', 'true'); still.setAttribute('aria-hidden', 'true');
  line.append(word, share, stay); root.append(still, line, skipBtn); document.body.append(root);

  let shot = null, t0 = 0, plan = null; // shot: the one that plays, since t0; plan: its day's trains
  let skip = null, cancel = null, held = false; // held: the still is on top, and nothing is drawn under it
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  skipBtn.addEventListener('click', () => skip?.()); stay.addEventListener('click', () => cancel?.());
  // while the film is up the page's keys do nothing, but for Escape, which does what the button that shows does
  document.addEventListener('keydown', e => {
    if (root.hidden) return;
    if (e.key === 'Escape' && !e.repeat) if (!skipBtn.hidden) skip?.(); else if (!line.hidden) cancel?.();
    if (!['Tab', 'Enter', ' '].includes(e.key) && !e.ctrlKey && !e.metaKey) e.stopPropagation();
  }, { capture: true });
  app.view.define('ride', { stop: () => cancel?.(), mode: 'orbit' });

  function open() { if (root.hidden) { root.hidden = false; void root.offsetWidth; document.body.classList.add('riding'); } }
  /** Keep the picture on the screen while the view under it changes. Not under the loading cover (ui.js), which shows a picture of its own. */
  function hold() {
    line.hidden = skipBtn.hidden = true; if (held || app.covered) return;
    open(); app.look.update(controls.target, false); app.look.render(false); // drawn and copied in one task, while the canvas still has it
    const from = app.renderer.domElement, k = Math.min(1, STILL_PX / from.width);
    still.width = Math.max(1, Math.round(from.width * k)); still.height = Math.max(1, Math.round(from.height * k)); still.getContext('2d').drawImage(from, 0, 0, still.width, still.height);
    still.classList.add('on'); app.covered = held = true;
  }
  /** Fade to what is under the still, once that has been drawn. */
  async function thaw() {
    if (!held) return;
    app.covered = held = false; await drawn(2); still.classList.remove('on'); await sleep(FADE);
  }
  /** The end of a trip: the page is the visitor's again. */
  async function end() { root.classList.remove('play'); await thaw(); root.hidden = true; document.body.classList.remove('riding'); }
  /** After `n` drawn pictures, or 1.5 s. */
  const drawn = n => new Promise(done => {
    const stop = () => { app.off('drawn', on); clearTimeout(timer); done(); }, on = () => { if (--n > 0) app.invalidate(); else stop(); };
    const timer = setTimeout(stop, 1500); app.on('drawn', on); app.invalidate();
  });

  /** The camera `t` seconds into shot `s`. */
  function pose(s, t) {
    const [train] = trainsOn([sceneRun(plan, s)], sceneAt(plan, s) + t), route = app.trains.tracks.routes[s.route];
    const p = scenePose(s, t, m => pointAt(route, (train?.s ?? 0) + m, []));
    return { ...p, fov: lensFor(p.fov, camera.aspect) };
  }
  function apply(p) {
    app.setLens(p.fov, { near: p.near });
    camera.position.set(...p.position); controls.target.set(...p.target); camera.lookAt(controls.target);
  }
  /** Nothing moves for a visitor who asked for less motion. */
  function cut(s) {
    app.trains.film(sceneAt(plan, s), { held: calm, plan }); apply(pose(s, 0)); shot = s; t0 = performance.now();
    app.refreshView(); app.look.invalidateShadows(); app.invalidate();
  }
  app.on('frame', ({ time }) => { if (shot && !calm) apply(pose(shot, Math.min(shot.seconds, Math.max(0, time - t0) / 1000))); }); // the page draws because the camera moves

  /**
   * Show the train until `ready` (a promise) settles: `shots` once, then `more` again and again. `whole`: the shots play to their end
   * also when all is ready, unless the visitor skips them. The view stays as it is until the train can be shown; when that place is ready before, no train
   * comes. `day()`: the trains of the shots; `name`: the place that loads, `part()`: how much of it is here, 0 to 1. The last picture stays on top (hold).
   * A load that fails ends it at once. Resolves to false when the visitor cancelled the trip.
   */
  async function play({ shots = [], more, day = () => app.trains.plan, ready, name, part = null, whole = false }) {
    let done = false, went = true, nudge = null, now = -1, own = shots.length, short = false; whole &&= !calm; // now: the shot that plays; own: so many of `shots` play; short: this one ends here
    const wait = ms => new Promise(r => { const timer = setTimeout(r, ms); nudge = () => { clearTimeout(timer); r(); }; }), goes = () => went && (whole || !done);
    const tell = () => { share.textContent = part && !whole ? ` ${Math.floor(part() * 100)}%` : ''; };
    const show = () => { skipBtn.hidden = !whole; line.hidden = whole; word.textContent = whole ? '' : `Loading ${name}…`; tell(); };
    ready.catch(() => { whole = false; }).then(() => { done = true; nudge?.(); }); await wait(0); // it can be ready already
    skip = () => { whole = false; own = Math.min(own, now + 1); short = true; show(); nudge?.(); }; cancel = () => { went = false; nudge?.(); };
    if (!goes()) { skip = cancel = null; return went; }
    app.view.take('ride'); // the idle film ends here: its cover goes, and the controls are the visitor's again
    const { enabled, maxPolarAngle } = controls, telling = setInterval(tell, 250), raise = () => { open(); root.classList.add('play'); show(); };
    controls.enabled = false;
    if (!app.covered) raise(); // else the page's own loading cover (ui.js) stays until the train can be shown
    try {
      while (goes() && !app.trains) await wait(100);
      if (goes()) plan = day();
      const at = i => (i < own ? shots[i] : more[(i - own) % more.length]);
      const seen = i => [0, 1].map(k => app.world.groundFor(pose(at(i), k * at(i).seconds))), stands = list => list.map(f => f()).every(Boolean); // asks for all of them
      while (goes() && !stands(seen(0))) await wait(100);
      for (let i = 0; goes(); i++) {
        now = i; if (i >= own && whole) skip(); short = false; const s = at(i);
        if (!goes()) break;
        if (i === 0) {
          hold(); if (app.state.mode !== 'orbit') await app.setMode('orbit');
          controls.enabled = false; controls.maxPolarAngle = Math.PI - 0.01; // it may look up from the platform
          app.look.setFilm(true); raise(); cut(s); app.emit('film'); await thaw();
        } else cut(s);
        stands(seen(i + 1)); for (let left; goes() && !short && (left = calm ? 1e9 : s.seconds * 1000 - (performance.now() - t0)) > 0;) await wait(left);
      }
    } finally {
      hold(); clearInterval(telling); skip = cancel = nudge = null;
      if (shot) { shot = null; app.setLens(null); app.look.setFilm(false); app.trains.film(null); }
      app.view.release('ride'); controls.enabled = enabled; controls.maxPolarAngle = maxPolarAngle;
    }
    return went;
  }
  return { play, hold, end };
}
