// Guided tour of the place on screen: the camera visits a fixed list of its stops, circles each one slowly while a
// caption card names it, then returns to the overview of the same place. Built on app.flyTo; any direct input on the view, and any
// camera move that another module asks for, stops it.
import * as THREE from 'three';
import { selectStops, tourCaption, TOURS } from './labels-math.js';
import { BASE_FOV } from './shot-math.js';
import { stopView } from './tour-view.js';

const FLY_SECONDS = 3.2;
const CIRCLE_SECONDS = 7;
const HOLD_SECONDS = 5;        // reduced motion: hold still instead of circling
const DEG_PER_SECOND = 4;
const WAIT_SECONDS = 12;       // longest that the camera goes on round a stop while the ground of the next one comes
// keys that move the camera in fly or walk; pressing one means the user wants the view back
const MOVE_CODES = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'KeyC', 'Space',
  'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown']);

/**
 * Create the guided tour.
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ start(): void, stop(): void, next(): void, previous(): void, readonly running: boolean, dispose(): void }}
 */
export function createTour(app) {
  const { camera, controls } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SWEEP = calm ? 0 : DEG_PER_SECOND * CIRCLE_SECONDS; // degrees that a stop turns the camera
  let running = false, index = 0, stops = [], token = 0, there = false; // there: the camera has arrived at the stop
  let circling = null;          // { over, resolve, spin } while holding at a stop
  const offset = new THREE.Vector3(), _y = new THREE.Vector3(0, 1, 0);

  const card = buildCard();

  function buildCard() {
    const root = document.createElement('section');
    root.className = 'tour-card';
    root.setAttribute('aria-label', 'Guided tour');
    root.innerHTML = `
      <div class="tour-text"><h2 class="tour-name" aria-live="polite"></h2><p><span class="tour-count"></span><span class="tour-details"></span></p></div>
      ${[['prev', 'Previous', 'm14.5 5.5-6.5 6.5 6.5 6.5'], ['next', 'Next', 'm9.5 5.5 6.5 6.5-6.5 6.5'], ['stop', 'Stop tour', 'M6 6l12 12M18 6 6 18']].map(([id, name, d]) =>
    `<button type="button" class="tour-${id}" aria-label="${name}" title="${name}"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`).join('')}`;
    root.querySelector('.tour-prev').addEventListener('click', previous);
    root.querySelector('.tour-next').addEventListener('click', next);
    root.querySelector('.tour-stop').addEventListener('click', () => stop());
    app.out.add('tour', root);
    return root;
  }

  function render() {
    app.out.show('tour', running);
    if (!running) return;
    const place = stops[index];
    const c = tourCaption(place, index, stops.length);
    card.querySelector('.tour-count').textContent = c.counter;
    card.classList.toggle('on-its-way', !there); // the name comes with the picture of the place, and the last one fades as the camera leaves
    if (there) {
      card.querySelector('.tour-name').textContent = c.title;
      card.querySelector('.tour-details').textContent = c.details.map(d => ` · ${d}`).join('');
    }
    card.querySelector('.tour-prev').disabled = index === 0;
    const on = card.querySelector('.tour-next'); on.title = index === stops.length - 1 ? 'Finish' : 'Next'; on.setAttribute('aria-label', on.title);
  }

  function announce() {
    render();
    app.emit('tour', { running, index, count: stops.length, place: running ? stops[index] : null });
  }

  /** The view of a stop as the tour shows it, also for pictures (tools/viewer-test/shots.mjs `stop`): a place that is no stop is seen from the south-west. */
  const viewOf = place => stopView(place.name, camera.aspect, SWEEP) ?? app.placePose(place, 'southwest');

  /** What the camera looks at while it circles a place seen in this pose, for world.foresee: from where it arrives, and from where it leaves. `later`: 1 for the next stop. */
  function viewsAt({ position, target }, later) {
    const turn = THREE.MathUtils.degToRad(SWEEP);
    return [0, turn].map(a => ({ position: position.clone().sub(target).applyAxisAngle(_y, a).add(target).toArray(), target: target.toArray(), fov: BASE_FOV, later }));
  }

  /** Wait at a stop, circling (or holding still), until its time is over and the ground of the `next` one is there, or the tour moves on. */
  function hold(next) {
    return new Promise(resolve => {
      const until = performance.now() + (calm ? HOLD_SECONDS : CIRCLE_SECONDS) * 1000;
      circling = { resolve, spin: !calm, over: now => now >= until && (!next || now >= until + WAIT_SECONDS * 1000 || app.world.isReady(next.x, next.z)) };
    });
  }

  function endHold() {
    if (!circling) return;
    const c = circling; circling = null; c.resolve();
  }

  async function run() {
    const my = ++token;
    while (running && my === token && index < stops.length) {
      const place = stops[index], next = stops[index + 1];
      there = false; announce();
      app.emit('place', { place });
      if (next) app.world.prioritize(next.x, next.z); // by name: a phone's small ring leaves it for the flight
      app.world.prioritize(place.x, place.z);
      app.world.foresee([place, next].flatMap((p, i) => (p ? viewsAt(viewOf(p), i) : []))); // the next one comes while this one is shown
      const arrived = await app.flyTo(viewOf(place), { duration: FLY_SECONDS, by: 'tour', land: false });
      if (my !== token) return;
      if (!arrived) { stop(); return; }
      there = true; render();
      await hold(next); if (my !== token) return;
      index++;
    }
    if (my !== token || !running) return;
    finish();
  }

  /** Start the tour of the place on screen from its first stop: it takes the view (stopping whatever drove it) and needs orbit. */
  function start() {
    if (app.travelling) return;
    stops = selectStops(app.places, TOURS[app.away ?? 'montclair']);
    if (!stops.length) { app.toast('The tour is still loading'); return; }
    app.view.take('tour');
    if (app.state.mode !== 'orbit') app.setMode('orbit');
    running = true; index = 0;
    run();
  }

  /** Stop the tour and leave the camera where it is: a flight in progress stops too. */
  function stop() {
    if (!running) return;
    running = false; token++;
    endHold();
    app.world.foresee();
    app.view.release('tour');
    app.cancelFly('tour');
    announce();
  }
  /** The tour has shown its last stop: the view goes back to the user at the overview. */
  function finish() { running = false; token++; app.world.foresee(); app.view.release('tour'); announce(); app.overview(); }

  function jump(to) {
    if (!running) return;
    endHold();
    if (to >= stops.length) { index = stops.length; finish(); return; }
    index = Math.max(0, to);
    run();
  }
  /** Go on to the next stop (or finish after the last). */
  function next() { jump(index + 1); }
  /** Go back one stop. */
  function previous() { jump(index - 1); }

  // ---- circling ----
  function onFrame({ dt }) {
    if (!circling) return;
    if (circling.over(performance.now())) { endHold(); return; }
    if (!circling.spin || app.state.mode !== 'orbit') return;
    // rotate the camera about the vertical through the orbit target; the loop redraws because it moved
    offset.copy(camera.position).sub(controls.target).applyAxisAngle(_y, THREE.MathUtils.degToRad(DEG_PER_SECOND) * dt);
    camera.position.copy(controls.target).add(offset);
    camera.lookAt(controls.target);
  }

  // ---- the user taking the view stops the tour: input on it (app.view.input), a move, a mode switch, Esc or a
  // movement key; so does another owner taking it ----
  function onKey(e) {
    if (!running) return;
    if (e.key === 'Escape') { stop(); return; }
    if (!MOVE_CODES.has(e.code) || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target, tag = t?.tagName;
    // typing in a field, or Space on a button (including the tour's own), is not a camera move
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || t?.isContentEditable) return;
    if (tag === 'BUTTON' && (e.code === 'Space' || e.code.startsWith('Arrow'))) return;
    stop(); // halts the flight too: unlike a pointer or wheel event, a key does not cancel a camera move by itself
  }

  addEventListener('keydown', onKey);
  // a move another module asks for (search, a label, the map, a share link) or a mode switch gives the view to the
  // user, and the film or follow me can take it: each stops the tour through its owner entry
  app.view.define('tour', { stop: () => stop(), mode: 'orbit' });
  const offs = [app.on('frame', onFrame), app.on('away', () => stop())]; // the stops are of one place

  return {
    start, stop: () => stop(), next, previous, viewOf,
    get running() { return running; },
    get index() { return index; },
    dispose() {
      stop();
      removeEventListener('keydown', onKey);
      for (const off of offs) off();
      card.remove();
    },
  };
}
