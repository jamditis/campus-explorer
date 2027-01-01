// Heads-up display over the 3D view: compass, scale bar and the small round map, and the position readout in the
// info panel (#info-position). DOM only, but for the map: map-draw.js draws it from lines, and comes with the lines of
// the place when the map first shows.
import * as THREE from 'three';
import { CAMPUS, compassPoint, convergenceDeg, formatLatLon, localToLatLon } from './geo.js';
import { metresPerPixel, niceScale, formatScale, formatElevation, northOffset, northYaw, horizontalFov, headingLabel } from './hud-math.js';
import { standY, outsideRoof, isDeck } from './rooms-math.js';

const DRAW_MS = 30;            // the map redraws at most 33 times a second while the view moves
const READOUT_MS = 200;        // position and scale update at most 5 times a second
const KEY_STEP = 20;           // metres a press of an arrow key on the map moves
const STORE = 'campus-map';
const AT_M = 2;                // metres to walk before the map asks again which street and building the walker is at
const AGAIN_MS = 10000;        // from a file of the map that did not come to the next try
const CONV = convergenceDeg(CAMPUS.lat, CAMPUS.lon);
const SVG = 'http://www.w3.org/2000/svg';

function el(tag, cls, attrs = {}) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
function svg(tag, attrs = {}) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
function load() {
  try { return localStorage.getItem(STORE); } catch { return null; }
}
function save(on) {
  try { localStorage.setItem(STORE, on ? '1' : '0'); } catch { /* private mode */ }
}

/**
 * Build the HUD inside #overlay. Returns { setMap(on), map, setVisible(on), dispose() }.
 * Emits `hud:map` { on } whenever the small map is shown or hidden.
 */
export function createHud(app) {
  const { camera, controls } = app;
  const overlay = document.getElementById('overlay');

  // ---- DOM ----
  const root = el('div', 'hud');
  const left = el('div', 'hud-left');
  const compass = el('button', 'hud-compass', { type: 'button', 'aria-label': 'Face north', title: 'Face north' });
  const dial = el('span', 'hud-dial', { 'aria-hidden': 'true' });
  dial.innerHTML = '<svg viewBox="-20 -20 40 40" focusable="false"><circle r="18.5" class="hud-dial-ring"/>'
    + '<path d="M0 -18 L4 -11 L-4 -11 Z" class="hud-dial-n"/><path d="M0 17.5 L2.5 13 L-2.5 13 Z" class="hud-dial-s"/>'
    + '<path d="M17.5 0 L13 0 M-17.5 0 L-13 0" class="hud-dial-tick"/>'
    + '<text y="1" class="hud-dial-label">N</text></svg>';
  const bearing = el('span', 'hud-bearing', { 'aria-hidden': 'true' });
  compass.append(dial, bearing);

  const map = el('div', 'hud-map');
  const view = el('div', 'hud-map-view', { role: 'application', tabindex: '0', 'aria-label': 'Map. Click, or press an arrow key, to move the view.' });
  const screen = el('canvas', 'hud-map-pic', { 'aria-hidden': 'true' });
  // you stand below the middle, where the map turns, or in it: an arrow for your heading and a faint wedge for what the view shows
  const marks = svg('svg', { class: 'hud-map-marks', viewBox: '-50 -50 100 100', 'aria-hidden': 'true' });
  const turn = svg('g');
  const wedge = svg('path', { class: 'hud-wedge' });
  const arrow = svg('path', { class: 'hud-arrow', d: 'M0 -7.5 L5.6 6 L0 3.2 L-5.6 6 Z' });
  turn.append(wedge, arrow); marks.append(turn);
  view.append(screen, marks);
  const close = el('button', 'hud-map-close', { type: 'button', 'aria-label': 'Hide map', title: 'Hide map' });
  close.textContent = '×';
  map.append(view, close);
  left.append(compass, map);

  const info = el('div', 'hud-info');
  const scale = el('div', 'hud-scale', { 'aria-hidden': 'true' });
  const bar = el('span', 'hud-scale-bar');
  const scaleText = el('span', 'hud-scale-label');
  scale.append(bar, scaleText);
  const readout = el('div', 'hud-readout');
  const where = el('span', 'hud-where');
  const latlon = el('span', 'hud-latlon');
  const elev = el('span', 'hud-elev');
  readout.append(where, latlon, elev);
  info.append(scale);
  document.getElementById('info-position').append(readout);
  root.append(left, info);
  overlay.append(root);

  // ---- state ----
  const stored = load();
  let mapOn = stored === '1' ? true : stored === '0' ? false : innerWidth >= 900;
  map.hidden = !mapOn;
  let canvasH = app.canvas.clientHeight || innerHeight, aspect = camera.aspect;
  let pending = true, lastReadout = -Infinity;
  const shown = { dial: NaN, bearing: '', where: null, latlon: '', elev: '', scaleOn: null, metres: -1, px: -1, u: NaN, v: NaN, g: NaN, fov: NaN };
  const _f = new THREE.Vector3(), _d = new THREE.Vector3();

  /** Metres from the eye to what it looks at, or in the air twice its height over the ground. */
  function eyeAway() {
    if (app.state.mode === 'orbit') return camera.position.distanceTo(controls.target);
    const { x, y, z } = camera.position;
    return 2 * Math.max(0, y - (app.world.groundAt(x, z, null, { builtOnly: true }) ?? app.world.roughGroundAt(x, z) ?? 100));
  }

  // ---- compass ----
  function updateCompass() {
    const h = app.heading();
    const r = Math.round(h * 2) / 2;
    if (r !== shown.dial) { shown.dial = r; dial.style.transform = `rotate(${-r}deg)`; }
    const text = headingLabel(h, compassPoint(h));
    if (text !== shown.bearing) { shown.bearing = text; bearing.textContent = text; }
    return h;
  }
  function faceNorth() {
    if (app.state.mode === 'orbit') {
      const t = controls.target, off = _d.copy(camera.position).sub(t);
      const { dx, dz } = northOffset(Math.max(Math.hypot(off.x, off.z), 0.01), CONV);
      app.flyTo({ position: new THREE.Vector3(t.x + dx, t.y + off.y, t.z + dz), target: t.clone() }, { duration: 0.8, lift: 0 });
    } else {
      app.player.yaw = northYaw(CONV);
      app.player.refresh(); app.invalidate();
    }
  }
  // walk mode on a phone (style.css, "Walk mode on a phone"): the compass alone stays up, and while the small map is on
  // a tap on the compass shows or hides it instead of turning north (follow me turns the view with the phone)
  const phone = matchMedia('(max-width:700px)');
  const folded = () => phone.matches && app.state.mode === 'walk' && mapOn;
  function syncCompass() {
    const f = folded();
    if (!f) root.classList.remove('open'); // out of walk mode on a phone the small map is always up: a later walk starts folded
    const open = root.classList.contains('open');
    const label = f ? (open ? 'Hide map' : 'Show map') : 'Face north';
    compass.setAttribute('aria-label', label); compass.title = label;
    if (f) compass.setAttribute('aria-expanded', String(open)); else compass.removeAttribute('aria-expanded');
  }
  compass.addEventListener('click', () => { if (folded()) { root.classList.toggle('open'); syncCompass(); fitScreen(); } else faceNorth(); });
  phone.addEventListener('change', syncCompass);
  app.on('mode', syncCompass);
  syncCompass();

  // ---- scale bar and position readout ----
  function setText(node, key, text) {
    if (shown[key] !== text) { shown[key] = text; node.textContent = text; }
  }
  function updateScale() {
    const on = app.state.mode === 'orbit';
    if (on !== shown.scaleOn) { shown.scaleOn = on; scale.hidden = !on; }
    if (!on) return;
    const mpp = metresPerPixel(camera.position.distanceTo(controls.target), camera.fov, canvasH);
    const { metres, px } = niceScale(mpp);
    const w = Math.round(px);
    if (w !== shown.px) { shown.px = w; bar.style.width = `${w}px`; }
    if (metres !== shown.metres) { shown.metres = metres; scaleText.textContent = formatScale(metres); }
  }
  function updateReadout() {
    const mode = app.state.mode;
    let y = null, rough = false;
    if (mode === 'orbit') {
      _f.copy(controls.target);
      y = app.world.groundAt(_f.x, _f.z, null, { builtOnly: true }); // builtOnly: never stall a frame
      if (y === null) { y = app.world.roughGroundAt(_f.x, _f.z); rough = true; } // the eye is far from it
    } else {
      _f.copy(mode === 'walk' && app.player.placed ? app.player.position : camera.position);
      y = _f.y;
    }
    const { lat, lon } = localToLatLon(_f.x, _f.z);
    setText(where, 'where', mode === 'fly' ? 'Camera' : '');
    setText(latlon, 'latlon', formatLatLon(lat, lon));
    setText(elev, 'elev', y === null ? '' : formatElevation(y, rough));
  }

  // ---- the small map: round, its top is where the view looks ----
  const sctx = screen.getContext('2d'), maps = {}; // of each place: its map (map-draw.js), a promise of it, or when it failed
  let shownMap = null, drawDue = true, lastDraw = -Infinity, gone = false, stand = null, at = null; // at: where the walker was last asked about, and the street and building there
  const calm = matchMedia('(prefers-reduced-motion:reduce)'); // then north stays up and the arrow turns: a map that turns is motion over the whole circle
  const night = () => app.sun?.elevation < -3;
  /** The map of `place`, or null while it is on its way. */
  function mapOf(place) {
    const have = maps[place];
    if (have?.draw) return have;
    if (!have || (have.failed && performance.now() - have.failed > AGAIN_MS)) {
      const file = name => fetch(`./viewer/${name}.json`).then(r => { if (!r.ok) throw new Error(`${name}: ${r.status}`); return r.json(); });
      maps[place] = Promise.all([import('./map-draw.js'), file(`map-${place}`), file('smallrooms').catch(() => null)]) // without the rooms the map lacks only their marks
        .then(([m, lines, rooms]) => { maps[place] = m.createSmallMap(lines, place, rooms); stand = m.STAND; if (!gone) { shown.g = NaN; updateMarks(); drawMap(); } }, e => { maps[place] = { failed: performance.now() }; console.warn('the map did not load', e); });
    }
    return null;
  }
  function fitScreen() {
    const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(view.clientWidth * dpr), h = Math.round(view.clientHeight * dpr);
    if (w && (screen.width !== w || screen.height !== h)) { screen.width = w; screen.height = h; }
    drawMap(); // now: the view may be still, with no frame to come
  }
  const fits = new ResizeObserver(fitScreen); fits.observe(view); // the map shows, or has another size

  function drawMap() {
    // hidden (folded behind the compass on a phone, or under the welcome card): keep the request for when it shows
    if (!mapOn || !screen.width || !view.clientWidth) { drawDue = true; return; }
    drawDue = false; lastDraw = performance.now();
    const place = app.away ?? 'campus', map = mapOf(place), dark = night();
    root.dataset.light = dark ? 'night' : 'day';
    if (!map) { shownMap = null; sctx.setTransform(1, 0, 0, 1, 0, 0); sctx.clearRect(0, 0, screen.width, screen.height); return; }
    app.focus(_f); const { x, z } = _f, mode = app.state.mode, places = app.places ?? [];
    if (mode !== 'walk') at = null;
    else if (!at || at.map !== map || at.places !== places || Math.hypot(at.x - x, at.z - z) > AT_M) at = { map, places, x, z, street: map.streetAt(x, z), hall: map.hallAt(places, x, z) };
    shownMap = map.draw(sctx, {
      night: dark, mode, at: [x, z], away: eyeAway(), heading: (app.heading() - CONV) * Math.PI / 180, still: calm.matches, px: screen.width / view.clientWidth,
      places, way: app.nav?.ahead, street: at?.street, hall: at?.hall,
    });
  }
  function updateMarks(h = app.heading()) {
    if (!mapOn) return;
    drawDue = true;
    const turns = !calm.matches, g = turns ? 0 : Math.round((h - CONV) * 2) / 2; // where the arrow points: up, or on a map with north up the grid bearing
    const fov = Math.min(150, Math.round(horizontalFov(camera.fov, aspect)));
    if (g === shown.g && fov === shown.fov) return;
    shown.g = g; shown.fov = fov;
    turn.setAttribute('transform', turns ? `translate(0 ${((stand?.turning ?? 0.5) - 0.5) * 100})` : `rotate(${g})`);
    const r = 30, a0 = (-fov / 2) * Math.PI / 180, a1 = (fov / 2) * Math.PI / 180;
    const p = (a) => `${(Math.sin(a) * r).toFixed(1)} ${(-Math.cos(a) * r).toFixed(1)}`;
    wedge.setAttribute('d', `M0 0 L${p(a0)} A${r} ${r} 0 0 1 ${p(a1)} Z`);
  }

  // ---- moving the view from the map ----
  function moveTo(x, z, duration) {
    const mode = app.state.mode;
    if (mode === 'orbit') {
      const t = controls.target, off = _d.copy(camera.position).sub(t);
      const y = app.world.groundAt(x, z, null, { builtOnly: true }) ?? app.world.roughGroundAt(x, z) ?? t.y;
      const next = new THREE.Vector3(x, y, z);
      app.world.prioritize?.(x, z);
      app.flyTo({ position: next.clone().add(off), target: next }, { duration, land: true }); // land: keeps the camera above the ground there
    } else if (mode === 'walk') {
      // the same floor inside a building; a building with no inside to stand in: the open ground nearest outside it,
      // facing it, never its roof (#584); a parking deck's top level stands
      const y = standY(app.rooms.volumes, x, z, app.player.position), at = app.player.position;
      const outside = () => outsideRoof(app.rooms.volumes, x, z, y, (px, pz) => app.world.groundsAt(px, pz), { deck: isDeck(app.world.topAt(x, z)) });
      app.player.teleport(x, z, y, { outside }).then(ok => { if (ok && (at.x !== x || at.z !== z)) app.player.faceToward(x, z); });
    } else {
      camera.position.x = x; camera.position.z = z; app.invalidate();
    }
  }
  function onMapClick(e) {
    if (!shownMap) return;
    const r = view.getBoundingClientRect(); // a click, not a frame: one layout read is fine
    const { x, z } = shownMap.from((e.clientX - r.left) / r.width * shownMap.w, (e.clientY - r.top) / r.height * shownMap.h);
    moveTo(x, z, 0.9);
  }
  const KEYS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  function onMapKey(e) {
    const step = KEYS[e.key];
    if (!step || !shownMap || e.ctrlKey || e.altKey || e.metaKey) return;
    e.preventDefault(); e.stopPropagation(); // keep the walk and fly keys from moving the player too
    app.focus(_f);
    const { ox, oy, k } = shownMap, to = shownMap.from(ox + step[0] * KEY_STEP * k, oy + step[1] * KEY_STEP * k); // up, down, left and right on the map as it is turned
    moveTo(_f.x + to.x - shownMap.x, _f.z + to.z - shownMap.z, 0);
  }
  view.addEventListener('click', onMapClick);
  view.addEventListener('keydown', onMapKey);

  // ---- map on and off ----
  function setMap(on) {
    on = !!on;
    if (on === mapOn) return;
    mapOn = on; map.hidden = !on; save(on);
    if (on) { shown.g = NaN; updateMarks(); fitScreen(); }
    syncCompass();
    app.emit('hud:map', { on });
  }
  close.addEventListener('click', () => {
    const had = document.activeElement === close;
    setMap(false);
    if (had) compass.focus(); // focus was on the button that just disappeared
  });

  // ---- events ----
  let late = 0;
  const offs = [
    app.on('camera', () => { pending = true; updateMarks(updateCompass()); }),
    app.on('frame', ({ time }) => {
      if (!drawDue || !mapOn) return;
      clearTimeout(late);
      if (time - lastDraw >= DRAW_MS) drawMap(); else late = setTimeout(drawMap, DRAW_MS); // the view may have come to rest with this frame
    }),
    app.on('frame', ({ time }) => {
      if (!pending || time - lastReadout < READOUT_MS) return;
      pending = false; lastReadout = time;
      updateScale(); updateReadout();
    }),
    app.on('mode', () => { pending = true; lastReadout = -Infinity; drawDue = true; }),
    app.on('resize', ({ height }) => { canvasH = app.canvas.clientHeight || height; aspect = camera.aspect; pending = true; shown.fov = NaN; }),
    app.on('sun', () => { drawDue = true; }), app.on('places', () => { drawDue = true; }), app.on('ground', () => { drawDue = true; app.invalidate(); }),
    app.on('route', () => { drawDue = true; app.invalidate(); }),
  ];
  const onCalm = () => { shown.g = NaN; updateMarks(); drawMap(); };
  calm.addEventListener('change', onCalm);
  updateMarks(updateCompass());

  return {
    setMap,
    get map() { return mapOn; },
    setVisible(on) { root.hidden = !on; },
    dispose() {
      for (const off of offs) off();
      gone = true; clearTimeout(late); fits.disconnect(); calm.removeEventListener('change', onCalm);
      root.remove(); readout.remove();
    },
  };
}
