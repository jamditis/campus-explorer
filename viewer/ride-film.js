// The film of a trip between Montclair and Bloomfield: a train of the timetable with its sound, in the light and weather of
// the moment (the shots: ride-scenes.js), between two black bars. It is the loading screen: the other place loads while it
// plays. Each shot ends in a cut, and the place is shown at a cut only; past the last shot a blurred picture drifts until it
// is ready. Where one view gives way to another the last picture stays on top and fades (as in cinema.js), so the page is
// never black.
import { sceneAt, scenePose, sceneRun } from './ride-scenes.js';
import { STOPS } from './ride-math.js';
import { lensFor } from './shot-math.js';
import { pointAt, trainsOn } from './trains-math.js';
import { createStory } from './ride-story.js';

const FADE = 450; // ms; style.css .ride-film has the same
const STALL_MS = 15000; // the same stall threshold as the loading screen in ui.js
const STILL_PX = 1600; // the picture on top is at most so wide

export function createRideFilm(app) {
  const { camera, controls } = app, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const make = (tag, className, text = '') => { const e = document.createElement(tag); e.className = className; e.textContent = text; return e; };
  const root = make('div', 'ride-film'), still = make('canvas', 'ride-still'), backBtn = make('button', 'ride-button ride-end ride-back', 'Go back'), skipBtn = make('button', 'ride-button ride-end ride-skip', 'Skip');
  const veil = make('div', 'ride-veil');
  root.id = 'ride-film'; root.hidden = backBtn.hidden = skipBtn.hidden = true; backBtn.type = skipBtn.type = 'button';
  still.setAttribute('aria-hidden', 'true');
  const story = createStory(); // past the last shot: pictures and lines over the still
  root.append(still, veil, story.box, backBtn, skipBtn); document.body.append(root);

  let shot = null, t0 = 0, plan = null; // shot: the one that plays, since t0; plan: its day's trains
  let skipped = false; // Skip applies to the whole trip, including the destination station.
  let skip = null, cancel = null, held = false; // held: the still is on top, and nothing is drawn under it
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  skipBtn.addEventListener('click', () => skip?.()); backBtn.addEventListener('click', () => cancel?.());
  // while the film is up the page's keys do nothing, but for Escape, which does what the button that shows does
  document.addEventListener('keydown', e => {
    if (root.hidden) return;
    if (e.key === 'Escape' && !e.repeat) if (!skipBtn.hidden) skip?.(); else if (!backBtn.hidden) cancel?.();
    if (!['Tab', 'Enter', ' '].includes(e.key) && !e.ctrlKey && !e.metaKey) e.stopPropagation();
  }, { capture: true });
  app.view.define('ride', { stop: () => cancel?.(), mode: 'orbit' });

  function open() { if (root.hidden) { root.hidden = false; void root.offsetWidth; document.body.classList.add('riding'); } }
  /** Keep the picture on the screen while the view under it changes. Not under the loading cover (ui.js), which shows a picture of its own. */
  function hold() {
    if (held || app.covered) return;
    open(); app.look.update(controls.target, false); app.look.render(false); // drawn and copied in one task, while the canvas still has it
    const from = app.renderer.domElement, k = Math.min(1, STILL_PX / from.width);
    still.width = Math.max(1, Math.round(from.width * k)); still.height = Math.max(1, Math.round(from.height * k)); still.getContext('2d').drawImage(from, 0, 0, still.width, still.height);
    still.classList.add('on'); app.covered = held = true;
  }
  /** Fade to what is under the still, once that has been drawn; `show` runs as the fade begins. */
  async function thaw(show) {
    if (!held) return show?.();
    app.covered = held = false; await drawn(2); still.classList.remove('on'); show?.(); await sleep(FADE);
  }
  /** The end of a trip: the page is the visitor's again. */
  async function end() { skipped = false; root.classList.remove('play'); veil.classList.remove('on'); await thaw(story.end); still.classList.remove('drift'); story.clear(); root.hidden = true; document.body.classList.remove('riding'); }
  /** The next picture's turn, so that two long jobs do not fall into one; a hidden tab has none, and goes on by the clock. */
  const next = () => new Promise(done => { requestAnimationFrame(done); setTimeout(done, 100); });
  /** After `n` drawn pictures, or 1.5 s. */
  const drawn = n => new Promise(done => {
    const stop = () => { app.off('drawn', on); clearTimeout(timer); done(); }, on = () => { if (--n > 0) app.invalidate(); else stop(); };
    const timer = setTimeout(stop, 1500); app.on('drawn', on); app.invalidate();
  });

  /** The camera `t` seconds into shot `s`. */
  function pose(s, t) {
    const [train] = trainsOn([sceneRun(plan, s)], sceneAt(plan, s) + t), route = app.trains.tracks.routes[s.route];
    const p = scenePose(s.tall && camera.aspect < 1 ? { ...s, ...s.tall } : s, t, m => pointAt(route, (train?.s ?? 0) + m, []));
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

  /** The shot's lens, sway and train go back. */
  function unset() {
    if (!shot) return;
    shot = null; app.setLens(null); app.look.setFilm(false); app.trains.film(null);
  }

  /**
   * The film of a trip: the shots of `shots`, or of `more` when there are none, each one whole. At each cut the film ends
   * when `ready` (a promise) has settled, so a place that is ready at once gets one shot. Past the last shot a picture (ride-story.js), or a blur, comes over it while it still moves. "Skip" ends the film at once even while
   * the destination loads; "Go back" shows past the last shot. The view stays as it is until the train can be shown. `day()`: the
   * trains of the shots; `name`: the place that loads, said once. The last picture stays on top (hold). A load that fails
   * ends it at once. Resolves to false when the visitor went back.
   */
  async function play({ shots = [], more, day = () => app.trains.plan, ready, name }) {
    const list = shots.length ? shots : more, must = !calm; // must: the first shot plays also when all is ready
    let done = false, went = true, over = false, past = false, ended = false, pictured = false, nudge = null; // over: skipped, or the load failed; past: no shot is left to play
    const wait = ms => new Promise(r => { const timer = setTimeout(r, ms); nudge = () => { clearTimeout(timer); r(); }; }), woken = () => new Promise(r => { nudge = r; });
    const opens = i => went && !over && (!done || must && i === 0); // the cut before shot `i`: whether it plays
    const tell = () => { if (ended) return; skipBtn.hidden = over || past; backBtn.hidden = done || !(past || over); }; // `ready` can settle after this film, under the next one's buttons
    if (app.covered && !held) { await ready.catch(() => {}); return true; }
    ready.then(() => { done = true; }, () => { done = over = true; }).then(() => { tell(); nudge?.(); }); await wait(0); // it can be ready already
    skip = () => { skipped = over = true; tell(); nudge?.(); }; cancel = () => { went = false; nudge?.(); };
    if (!opens(0)) { ended = true; backBtn.hidden = skipBtn.hidden = true; skip = cancel = null; return went; }
    app.view.take('ride'); // the idle film ends here: its cover goes, and the controls are the visitor's again
    if (!list[0].arriving) app.say(`Going to ${name}.`);
    const { maxPolarAngle } = controls, raise = () => { open(); root.classList.add('play'); tell(); };
    controls.enabled = false;
    try {
      raise();
      // A failed station or a stalled shader must never hold a loaded destination indefinitely.
      const deadline = performance.now() + STALL_MS;
      const waiting = () => {
        if (performance.now() >= deadline) over = true;
        return opens(0);
      };
      while (waiting() && !app.trains && !app.trainsLost && !done) await wait(100);
      if (opens(0) && app.trains?.plan) {
        plan = day();
        const seen = i => [0, 1].map(k => app.world.groundFor(pose(list[i], k * list[i].seconds))), stands = fs => fs.map(f => f()).every(Boolean); // asks for all of them
        const first = seen(0), platform = STOPS[list[0].stop];
        if (platform) {
          const { x, z } = platform;
          app.world.prioritize(x, z); // a phone may have only the distant ground here
          first.push(() => app.world.isLoaded(x, z));
        }
        let warm = false;
        app.trains.warm().then(() => { warm = true; nudge?.(); }, () => { if (!ended) skip?.(); });
        while (waiting() && !(stands(first) && warm)) await wait(100);
        for (let i = 0; i < list.length && opens(i); i++) {
          const s = list[i];
          if (i === 0) {
            hold(); await next(); if (over || !went) break;
            if (app.state.mode !== 'orbit') await app.setMode('orbit');
            if (over || !went) break;
            controls.enabled = false; controls.maxPolarAngle = Math.PI - 0.01; // it may look up from the platform
            app.look.setFilm(true); cut(s); app.emit('film');
            await thaw(() => { raise(); if (!over && went) cut(s); }); // the bars and the shot's clock start with the first picture that is seen
          } else cut(s);
          if (calm) break; // one still picture
          if (list[i + 1]) stands(seen(i + 1));
          for (let left; went && !over && (left = s.seconds * 1000 - (performance.now() - t0)) > 0;) await wait(left);
        }
      }
      if (went && !done) {
        past = true; tell();
        if (shot && !calm && !over) { // a picture comes over the train while it still runs; with none to hand, a blur
          const blur = () => new Promise(r => { veil.addEventListener('transitionend', r, { once: true }); veil.classList.add('on'); });
          (story.show() ?? blur()).then(() => { pictured = true; nudge?.(); });
          while (went && !done && !pictured && !over) await woken();
        }
      }
      if (went && !done) { // nothing is drawn under the picture, so that the load has the machine
        hold(); unset(); if (!calm && !over) { veil.classList.add('on'); still.classList.add('drift'); story.run(); } raise();
        while (went && !done) await woken();
      }
    } finally {
      ended = true; backBtn.hidden = skipBtn.hidden = true; hold(); skip = cancel = nudge = null; unset();
      app.view.release('ride'); controls.enabled = app.state.mode === 'orbit'; controls.maxPolarAngle = maxPolarAngle;
    }
    return went;
  }
  async function arrive(scene, name, day = () => app.trains.plan) {
    if (!held || skipped || calm || !app.trains?.plan) return;
    story.end(); veil.classList.remove('on'); still.classList.remove('drift');
    await play({ shots: [scene], day, ready: Promise.resolve(), name });
  }
  return { play, arrive, hold, end, ahead: story.ahead };
}
