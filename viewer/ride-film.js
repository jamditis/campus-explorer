// The film of a trip between Montclair and Bloomfield: the train of the start (ride-host.js), which a worker draws, so that no work
// of the page stops a picture of it. It is the loading screen: the other place loads under it, and nothing of the page is drawn
// meanwhile. When the place stands, the train's doors open on it. Where the train cannot play, the last picture of the view stays.
import * as host from './ride-host.js';
import { outOfTrain } from './ride-math.js';
import { createStory } from './ride-story.js';

const FADE = 450; // ms; style.css .ride-film and canvas.ride have the same
const STILL_PX = 1600; // the picture on top is at most so wide
const READY_MS = 3000; // ms: how long the view stays for a train that gets ready; then its last picture, until the train comes or the place stands
const TURN_MS = 900; // ms of a turn between the doors and the way along a platform
const LIGHT_MS = 1100; // ms: from the brakes until the train stands, with plain light in its windows (ride-loop.js)
const RIDE_MS = 4200, BACK_MS = 8000, STORY_MS = 24000; // ms of the ride: the shortest one, which is the way out of the place (ride-loop.js departure); from when a visitor who still waits can go back; from when pictures and lines come over it

export function createRideFilm(app, { createRide } = host) {
  const { camera, controls } = app, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const make = (tag, className, text = '') => { const e = document.createElement(tag); e.className = className; e.textContent = text; return e; };
  const root = make('div', 'ride-film'), still = make('canvas', 'ride-still'), track = make('div', 'ride-track'), backBtn = make('button', 'ride-button ride-end ride-back', 'Go back'), skipBtn = make('button', 'ride-button ride-end ride-skip', 'Skip');
  root.id = 'ride-film'; root.hidden = backBtn.hidden = skipBtn.hidden = true; backBtn.type = skipBtn.type = 'button';
  still.setAttribute('aria-hidden', 'true');
  const story = createStory(); // in a long trip: pictures and lines over the train
  root.append(still, track, story.box, backBtn, skipBtn); document.body.append(root);

  let ride = null, from = 0, open = false; // ride: the train of this trip; from: when it came into view, 0 before; open: its doors open on the view at the end
  let skip = null, cancel = null, hurry = false, held = false; // hurry: the visitor has pressed "Skip", which counts also before the place is ready; held: the still is on top, and nothing is drawn under it
  const sleep = ms => new Promise(r => setTimeout(r, ms)), show = (button, on) => { button.hidden = !on; };
  const press = on => { hurry = on; skipBtn.setAttribute('aria-pressed', on); };
  skipBtn.addEventListener('click', () => { press(true); skip?.(); }); backBtn.addEventListener('click', () => cancel?.());
  // while the film is up the page's keys do nothing, but for Escape, which does what the button that shows does
  document.addEventListener('keydown', e => {
    if (root.hidden) return;
    if (e.key === 'Escape' && !e.repeat) if (!backBtn.hidden) cancel?.(); else if (!skipBtn.hidden) skipBtn.click();
    if (!['Tab', 'Enter', ' '].includes(e.key) && !e.ctrlKey && !e.metaKey) e.stopPropagation();
  }, { capture: true });
  app.view.define('ride', { stop: () => cancel?.(), mode: 'orbit' });

  function raise() { if (root.hidden) { root.hidden = false; document.body.classList.add('riding'); } }
  function train() { if (ride) return; const t0 = performance.now(); app.trainMs = null; ride = createRide(app, { box: track }); ride.ready.then(ok => { app.trainMs = [ok, Math.round(performance.now() - t0)]; }); }
  /** Before the files of a trip to `name` are asked for: the train gets ready, and the first picture of a long wait. */
  function ahead(name) { story.ahead(name); if (!app.covered) train(); }
  /** Nothing of the view is seen while it changes: the train runs over it, or its last picture stays on the screen. Not under the loading cover (ui.js), which shows a picture of its own. */
  function hold() {
    show(backBtn, false); if (from || held || app.covered) return;
    raise(); app.look.update(controls.target, false); app.look.render(false); // drawn and copied in one task, while the canvas still has it
    const canvas = app.renderer.domElement, k = Math.min(1, STILL_PX / canvas.width);
    still.width = Math.max(1, Math.round(canvas.width * k)); still.height = Math.max(1, Math.round(canvas.height * k)); still.getContext('2d').drawImage(canvas, 0, 0, still.width, still.height);
    still.classList.add('on'); app.covered = held = true;
  }
  /** After `n` drawn pictures, or 1.5 s. */
  const drawn = n => new Promise(done => {
    const stop = () => { app.off('drawn', on); clearTimeout(timer); done(); }, on = () => { if (--n > 0) app.invalidate(); else stop(); };
    const timer = setTimeout(stop, 1500); app.on('drawn', on); app.invalidate();
  });
  /** The end of a trip: the doors open on the view, or what is on top fades, and the page is the visitor's again. */
  async function end() {
    const doors = from && open && !calm && !hurry && app.state.mode === 'walk'; let fades = !!from || held; story.end();
    if (doors) { ride.brake(); app.ownTrain.brakes = true; await sleep(LIGHT_MS); } // the first picture of a place can hold the graphics chip for a second: the train stands in plain light then, so nobody sees it
    if (fades) { app.covered = false; await drawn(2); }
    let turned = null; // where the visitor looks in the end
    if (doors && !hurry) {
      turned = sideways(); if (turned !== null) await drawn(1);
      const skipped = new Promise(r => { skip = r; }); if (hurry) skip();
      await Promise.race([ride.arrive().then(() => { fades = false; }), skipped]); // after the doors nothing is left on top
      skip = null; if (fades && turned !== null) { face(turned); turned = null; }
    }
    show(skipBtn, false);
    app.ownTrain = null; if (from) app.tripRide = await Promise.race([ride.stats(), sleep(500)]); // a worker that stopped gives none
    track.classList.remove('on'); still.classList.remove('on', 'drift'); if (fades) await sleep(FADE);
    ride?.keep(); ride = null; from = 0; held = open = false; story.clear(); root.hidden = true; document.body.classList.remove('riding'); press(false);
    if (turned !== null) turn(turned);
  }
  const face = yaw => { const { x, z } = app.player.position; app.player.faceToward(x - Math.sin(yaw), z - Math.cos(yaw)); };
  const across = () => { const { x, z } = app.player.position, out = outOfTrain(app.trains?.tracks.routes ?? {}, x, z); return out && Math.atan2(-out[0], -out[1]); };
  /** The cars lie along the rails, so who stands at a track looks square to it at the doors. Gives the heading from before, or null where no track is near. */
  function sideways() {
    const { yaw } = app.player, out = across(); if (out === null) return null; face(out); return yaw;
  }
  /** The visitor on foot turns to the heading `to`, unless they look round themselves. */
  function turn(to) {
    const { player } = app, a = player.yaw, by = Math.atan2(Math.sin(to - a), Math.cos(to - a)), t0 = performance.now(); let set = a;
    return new Promise(done => {
      const step = () => {
        if (app.state.mode !== 'walk' || Math.abs(player.yaw - set) > 1e-3) { done(); return; } // theirs now
        const t = Math.min(1, (performance.now() - t0) / TURN_MS), y = a + by * t * t * (3 - 2 * t); face(y); set = player.yaw;
        if (t < 1) requestAnimationFrame(step); else done();
      };
      step();
    });
  }

  /**
   * The film of a trip: the train runs until `ready` (a promise) has settled, and RIDE_MS at least. "Skip" ends it at once when all
   * is ready; "Go back" shows after BACK_MS, pictures of the model (ride-story.js) come over it after STORY_MS. `name`: the place that
   * loads, said once. What is on the screen stays there until end(). A load that fails ends it at once. Resolves to false when the
   * visitor went back.
   */
  async function play({ ready, name }) {
    const leave = app.state.mode === 'walk'; // on foot the doors close on the view; a view from the air has no train at it
    let done = false, went = true, over = false, ended = false, nudge = null; // over: skipped, or the load failed
    const woken = ms => new Promise(r => { const timer = ms === undefined ? 0 : setTimeout(r, ms); nudge = () => { clearTimeout(timer); r(); }; });
    ready.then(() => { done = true; }, () => { done = over = true; }).then(() => { if (!ended) { show(backBtn, false); if (over) show(skipBtn, false); else if (hurry) over = true; } nudge?.(); });
    await sleep(0); if (over || done && calm) { ended = true; return went; } // it can be ready already
    if (app.covered) { while (!done) await woken(); ended = true; return went; } // the page's own cover, with a train of its own
    press(false); skip = () => { if (done) { over = true; nudge?.(); } }; cancel = () => { went = false; nudge?.(); };
    app.view.take('ride'); // the idle film ends here: its cover goes, and the controls are the visitor's again
    app.say(`Going to ${name}.`);
    const timers = []; controls.enabled = false; raise(); show(skipBtn, true);
    const later = (ms, f) => timers.push(setTimeout(() => { if (!done && !ended) f(); }, ms));
    try {
      later(BACK_MS, () => show(backBtn, true));
      let aboard; train(); ride.ready.then(ok => { aboard = ok; nudge?.(); });
      const board = async () => { ride.play({ leave }); track.classList.add('on'); from = performance.now(); app.ownTrain = { brakes: false }; later(STORY_MS, story.run); await sleep(FADE); app.covered = true; still.classList.remove('on', 'drift'); held = false; }; // the train hides the view from here on, and the doors open on what comes
      for (let left = READY_MS, t0 = performance.now(); went && !over && aboard === undefined && left > 0; left = t0 + READY_MS - performance.now()) await woken(left);
      if (went && !over && aboard) { if (leave && !calm) { const out = across(); if (out !== null) await turn(out); } if (went && !over) await board(); }
      else if (went && !over) { hold(); later(STORY_MS, story.run); show(backBtn, !done); if (!calm) still.classList.add('drift'); }
      if (went && app.state.mode !== 'orbit') await app.setMode('orbit'); // nobody walks meanwhile
      controls.enabled = false;
      for (let left; went && !over && (!done || (left = from ? from + RIDE_MS - performance.now() : 0) > 0);) {
        if (aboard && !from) { story.end(); await board(); } else { if (aboard === false) { aboard = null; later(0, story.run); } await woken(done ? left : undefined); } // a slow phone has its train late
      }
      open = went && done && !over;
    } finally {
      ended = true; timers.forEach(clearTimeout); hold(); skip = cancel = nudge = null;
      app.view.release('ride'); controls.enabled = app.state.mode === 'orbit';
    }
    return went;
  }
  return { play, hold, end, ahead };
}
